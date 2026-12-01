import sqlite3
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.wildbound_ai.api import TrustedPrincipal, create_app
from backend.wildbound_ai.event_store import SQLiteEventStore
from backend.wildbound_ai.memory_store import SQLiteMemoryStore


class Verifier:
    def __init__(self, principals):
        self.principals = principals

    def verify(self, token):
        return self.principals.get(token)


def setup(tmp_path):
    pet = uuid4()
    owner = TrustedPrincipal(uuid4(), frozenset({pet}), 1)
    other = TrustedPrincipal(uuid4(), frozenset({pet}), 1)
    events = SQLiteEventStore(tmp_path / "events.sqlite")
    memories = SQLiteMemoryStore(tmp_path / "memories.sqlite")
    api = TestClient(create_app(verifier=Verifier({"owner": owner, "other": other}),
                                events=events, memories=memories))
    headers = {"Authorization": "Bearer owner"}
    identity = {"schema_version": 1, "pet_id": str(pet), "species": "forest_spirit",
                "asset_version": "forest-01-v1", "identity_origin": "demo",
                "sync_consent_version": 1}
    assert api.post("/v1/identities", headers=headers, json=identity).status_code == 200
    start = datetime(2026, 11, 30, 8, tzinfo=timezone.utc)
    event_id = uuid4()
    activity = {"schema_version": 1, "event_id": str(event_id), "pet_id": str(pet),
                "source_type": "user_report", "activity_type": "walk",
                "started_at": start.isoformat(),
                "ended_at": (start + timedelta(minutes=30)).isoformat(),
                "dedup_key": f"manual:{event_id}", "consent_version": 1}
    assert api.post("/v1/activities", headers=headers, json=activity).status_code == 200
    return api, events, memories, pet, event_id, headers


def test_memory_http_requires_explicit_consent_and_saved_same_pet_source(tmp_path):
    api, _, _, pet, event_id, headers = setup(tmp_path)
    consent_path = f"/v1/pets/{pet}/memory-consent"
    memory_path = f"/v1/pets/{pet}/memories"
    draft = {"schema_version": 1, "memory_id": str(uuid4()), "pet_id": str(pet),
             "source_type": "user_report", "source_ref": str(event_id),
             "content": "We walked together", "consent_version": 1,
             "user_confirmed": True}
    assert api.post(memory_path, json=draft).status_code == 401
    assert api.post(memory_path, headers=headers, json=draft).status_code == 403
    assert api.post(consent_path, headers=headers,
                    json={"schema_version": 1, "consent_version": 1,
                          "confirmed": False}).status_code == 422
    assert api.post(consent_path, headers=headers,
                    json={"schema_version": 1, "consent_version": 1,
                          "confirmed": True}).json()["created"] is True
    assert api.post(memory_path, headers=headers,
                    json={**draft, "user_confirmed": False}).status_code == 422
    assert api.post(memory_path, headers=headers,
                    json={**draft, "content": " \n "}).status_code == 422
    assert api.post(memory_path, headers=headers,
                    json={**draft, "source_type": "verified_activity"}).status_code == 422
    assert api.post(memory_path, headers=headers,
                    json={**draft, "source_ref": str(uuid4())}).status_code == 422
    assert api.post(memory_path, headers=headers,
                    json={**draft, "pet_id": str(uuid4())}).status_code == 422
    assert api.post(memory_path, headers=headers,
                    json={**draft, "route": [[1.0, 2.0]]}).status_code == 422
    assert api.post(memory_path, headers={"Authorization": "Bearer other"},
                    json=draft).status_code == 403
    assert api.post(memory_path, headers=headers, json=draft).json()["created"] is True
    assert api.post(memory_path, headers=headers, json=draft).json()["created"] is False
    listed = api.get(memory_path, headers=headers,
                     params={"consent_version": 1})
    assert listed.headers["cache-control"] == "no-store"
    assert listed.json()[0]["source_ref"] == str(event_id)
    exported = api.get(f"{memory_path}/export", headers=headers,
                       params={"consent_version": 1})
    assert exported.headers["cache-control"] == "no-store"
    assert exported.json()[0]["content"] == "We walked together"
    for invalid_version in (0, -1):
        assert api.get(memory_path, headers=headers,
                       params={"consent_version": invalid_version}).status_code == 422
        assert api.get(f"{memory_path}/export", headers=headers,
                       params={"consent_version": invalid_version}).status_code == 422


def test_memory_http_edit_delete_revoke_and_cloud_sync_delete(tmp_path):
    api, _, _, pet, event_id, headers = setup(tmp_path)
    consent_path = f"/v1/pets/{pet}/memory-consent"
    memory_path = f"/v1/pets/{pet}/memories"
    assert api.post(consent_path, headers=headers,
                    json={"schema_version": 1, "consent_version": 1,
                          "confirmed": True}).status_code == 200
    memory_id = uuid4()
    draft = {"schema_version": 1, "memory_id": str(memory_id), "pet_id": str(pet),
             "source_type": "fictional_event", "source_ref": str(event_id),
             "content": "A paper butterfly", "consent_version": 1,
             "user_confirmed": True}
    assert api.post(memory_path, headers=headers, json=draft).status_code == 200
    item_path = f"{memory_path}/{memory_id}"
    assert api.patch(item_path, headers=headers, json={
        "schema_version": 1, "content": "  A glowing acorn  ",
        "consent_version": 1,
    }).json()["changed"] is True
    assert api.get(memory_path, headers=headers,
                   params={"consent_version": 1}).json()[0]["content"] == "A glowing acorn"
    assert api.delete(item_path, headers=headers).json()["deleted"] is True
    assert api.delete(item_path, headers=headers).json()["deleted"] is False
    assert api.post(memory_path, headers=headers, json=draft).status_code == 409
    draft = {**draft, "memory_id": str(uuid4())}
    assert api.post(memory_path, headers=headers, json=draft).status_code == 200
    assert api.delete(consent_path, headers=headers).json()["deleted_count"] == 1
    assert api.get(memory_path, headers=headers,
                   params={"consent_version": 1}).status_code == 403
    assert api.post(consent_path, headers=headers,
                    json={"schema_version": 1, "consent_version": 1,
                          "confirmed": True}).status_code == 409
    assert api.post(consent_path, headers=headers,
                    json={"schema_version": 1, "consent_version": 2,
                          "confirmed": True}).status_code == 200
    renewed = {**draft, "memory_id": str(uuid4()), "consent_version": 2}
    assert api.post(memory_path, headers=headers, json=renewed).status_code == 200
    assert api.delete(f"/v1/sync/pets/{pet}", headers=headers).json()["deleted"] is True
    assert api.get(memory_path, headers=headers,
                   params={"consent_version": 2}).status_code == 403


def test_memory_and_source_report_are_deleted_as_a_pair(tmp_path):
    api, events, _, pet, event_id, headers = setup(tmp_path)
    consent_path = f"/v1/pets/{pet}/memory-consent"
    memory_path = f"/v1/pets/{pet}/memories"
    assert api.post(consent_path, headers=headers, json={
        "schema_version": 1, "consent_version": 1, "confirmed": True,
    }).status_code == 200
    memory = {"schema_version": 1, "memory_id": str(uuid4()), "pet_id": str(pet),
              "source_type": "user_report", "source_ref": str(event_id),
              "content": "A quiet walk", "consent_version": 1,
              "user_confirmed": True}
    assert api.post(memory_path, headers=headers, json=memory).status_code == 200
    assert api.delete(f"/v1/pets/{pet}/activities/{event_id}",
                      headers=headers).json()["deleted"] is True
    assert api.get(memory_path, headers=headers,
                   params={"consent_version": 1}).json() == []
    with sqlite3.connect(events.path) as db:
        assert db.execute("SELECT COUNT(*) FROM activity_events WHERE event_id=?",
                          (str(event_id),)).fetchone()[0] == 0
    with sqlite3.connect(tmp_path / "memories.sqlite") as db:
        assert db.execute("SELECT COUNT(*) FROM pet_memories WHERE source_ref=?",
                          (str(event_id),)).fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM pet_memory_tombstones WHERE memory_id=?",
                          (memory["memory_id"],)).fetchone()[0] == 1
    assert api.post(memory_path, headers=headers, json=memory).status_code == 422
    new_event = uuid4()
    start = datetime(2026, 11, 30, 8, tzinfo=timezone.utc)
    assert api.post("/v1/activities", headers=headers, json={
        "schema_version": 1, "event_id": str(new_event), "pet_id": str(pet),
        "source_type": "user_report", "activity_type": "walk",
        "started_at": start.isoformat(),
        "ended_at": (start + timedelta(minutes=30)).isoformat(),
        "dedup_key": f"cloud-memory:{uuid4()}", "consent_version": 1,
    }).status_code == 200
    assert api.post(memory_path, headers=headers, json={
        **memory, "memory_id": str(uuid4()), "source_ref": str(new_event),
    }).status_code == 200
