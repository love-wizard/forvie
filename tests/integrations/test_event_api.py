import sqlite3
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from backend.wildbound_ai.api import TrustedPrincipal, create_app
from backend.wildbound_ai.event_store import SQLiteEventStore


class FixedVerifier:
    def __init__(self, principals):
        self.principals = principals

    def verify(self, token):
        return self.principals.get(token)


def client(tmp_path):
    pet = uuid4()
    owner = TrustedPrincipal(uuid4(), frozenset({pet}), 1)
    stranger = TrustedPrincipal(uuid4(), frozenset({pet}), 1)
    store = SQLiteEventStore(tmp_path / "events.sqlite")
    verifier = FixedVerifier({"owner": owner, "stranger": stranger})
    app = create_app(verifier=verifier, events=store)
    return TestClient(app), store, pet, verifier


def headers(token="owner"):
    return {"Authorization": f"Bearer {token}"}


def identity(pet):
    return {"schema_version": 1, "pet_id": str(pet),
            "species": "forest_spirit", "asset_version": "forest-01-v1",
            "identity_origin": "demo", "sync_consent_version": 1}


def activity(pet):
    start = datetime(2026, 11, 30, 8, tzinfo=timezone.utc)
    return {"schema_version": 1, "event_id": str(uuid4()), "pet_id": str(pet),
            "source_type": "user_report", "activity_type": "walk",
            "started_at": start.isoformat(),
            "ended_at": (start + timedelta(minutes=30)).isoformat(),
            "dedup_key": f"manual:{uuid4()}", "consent_version": 1}


def test_versioned_identity_and_activity_are_authenticated_and_idempotent(tmp_path):
    api, store, pet, verifier = client(tmp_path)
    saved_identity = identity(pet)
    missing = api.post("/v1/identities", json=saved_identity)
    assert missing.status_code == 401
    assert missing.headers["www-authenticate"] == "Bearer"
    malformed = api.post("/v1/identities", headers={"Authorization": "Basic owner"},
                         json=saved_identity)
    assert malformed.status_code == 401
    assert api.post("/v1/identities", headers=headers("wrong"),
                    json=saved_identity).status_code == 401
    first = api.post("/v1/identities", headers=headers(), json=saved_identity)
    assert first.status_code == 200 and first.json() == {
        "created": True, "object_id": str(pet),
    }
    assert api.post("/v1/identities", headers=headers(),
                    json=saved_identity).json()["created"] is False
    assert api.post("/v1/identities", headers=headers("stranger"),
                    json=saved_identity).status_code == 403

    event = activity(pet)
    first = api.post("/v1/activities", headers=headers(), json=event)
    assert first.status_code == 200 and first.json() == {
        "created": True, "object_id": event["event_id"],
    }
    assert api.post("/v1/activities", headers=headers(),
                    json=event).json()["created"] is False
    assert api.post("/v1/activities", headers=headers("stranger"),
                    json=event).status_code == 403
    with sqlite3.connect(store.path) as db:
        rows = db.execute("SELECT event_id, source_type FROM activity_events").fetchall()
    assert rows == [(event["event_id"], "user_report")]


def test_contract_rejects_missing_fields_sensitive_payloads_and_conflicts(tmp_path):
    api, _, pet, _ = client(tmp_path)
    assert api.post("/v1/identities", headers=headers(),
                    json={**identity(pet), "schema_version": 2}).status_code == 422
    assert api.post("/v1/identities", headers=headers(),
                    json={**identity(pet), "sync_consent_version": 2}).status_code == 403
    assert api.post("/v1/identities", headers=headers(), json=identity(pet)).status_code == 200
    event = activity(pet)
    assert api.post("/v1/activities", headers=headers(),
                    json={key: value for key, value in event.items()
                          if key != "dedup_key"}).status_code == 422
    for extra in ({"heart_rate": 130}, {"route": [[1.0, 2.0]]},
                  {"raw_health_record": "private"}):
        assert api.post("/v1/activities", headers=headers(),
                        json={**event, **extra}).status_code == 422
    assert api.post("/v1/activities", headers=headers(),
                    json={**event, "source_type": "verified_activity"}).status_code == 422
    assert api.post("/v1/activities", headers=headers(),
                    json={**event, "started_at": "2026-11-30T08:00:00"}).status_code == 422
    assert api.post("/v1/activities", headers=headers(),
                    json={**event, "consent_version": 2}).status_code == 403
    assert api.post("/v1/activities", headers=headers(), json=event).status_code == 200
    assert api.post("/v1/activities", headers=headers(),
                    json={**event, "activity_type": "run"}).status_code == 409
    assert api.post("/v1/activities", headers=headers(),
                    json={**event, "event_id": str(uuid4())}).status_code == 409


def test_pet_must_be_in_verified_principal_scope(tmp_path):
    api, _, pet, _ = client(tmp_path)
    other_pet = uuid4()
    assert api.post("/v1/identities", headers=headers(),
                    json=identity(other_pet)).status_code == 403
    assert api.post("/v1/identities", headers=headers(), json=identity(pet)).status_code == 200
    assert api.post("/v1/activities", headers=headers(),
                    json=activity(other_pet)).status_code == 403


def test_cloud_sync_delete_is_idempotent_and_available_after_consent_revocation(tmp_path):
    api, store, pet, verifier = client(tmp_path)
    assert api.post("/v1/identities", headers=headers(), json=identity(pet)).status_code == 200
    assert api.post("/v1/activities", headers=headers(), json=activity(pet)).status_code == 200
    path = f"/v1/sync/pets/{pet}"
    assert api.delete(path).status_code == 401
    assert api.delete(path, headers=headers("stranger")).status_code == 403
    owner = verifier.principals["owner"]
    verifier.principals["owner"] = TrustedPrincipal(owner.account_id, owner.pet_ids, 0)
    response = api.delete(path, headers=headers())
    assert response.status_code == 200 and response.json() == {
        "deleted": True, "pet_id": str(pet),
    }
    assert api.delete(path, headers=headers()).json()["deleted"] is False
    with sqlite3.connect(store.path) as db:
        assert db.execute("SELECT COUNT(*) FROM pet_identities").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM activity_events").fetchone()[0] == 0
    assert api.post("/v1/identities", headers=headers(), json=identity(pet)).status_code == 403


def test_activity_delete_blocks_late_upload_and_preserves_other_reports(tmp_path):
    api, store, pet, verifier = client(tmp_path)
    assert api.post("/v1/identities", headers=headers(), json=identity(pet)).status_code == 200
    old = activity(pet)
    newer = activity(pet)
    assert api.post("/v1/activities", headers=headers(), json=old).status_code == 200
    assert api.post("/v1/activities", headers=headers(), json=newer).status_code == 200
    path = f"/v1/pets/{pet}/activities/{old['event_id']}"
    assert api.delete(path).status_code == 401
    assert api.delete(path, headers=headers("stranger")).status_code == 403
    first = api.delete(path, headers=headers())
    assert first.status_code == 200 and first.json()["deleted"] is True
    assert api.delete(path, headers=headers()).json()["deleted"] is False
    assert api.post("/v1/activities", headers=headers(), json=old).status_code == 409
    assert store.get_activity(verifier.principals["owner"].account_id, pet,
                              UUID(newer["event_id"])) is not None
    with sqlite3.connect(store.path) as db:
        assert db.execute("SELECT COUNT(*) FROM activity_events").fetchone()[0] == 1
