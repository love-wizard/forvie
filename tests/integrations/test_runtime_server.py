from datetime import datetime, timedelta, timezone
import sqlite3
import stat
from unittest.mock import patch
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from backend.wildbound_ai.account_deletion import SQLiteAccountDeletion
from backend.wildbound_ai.account_store import SQLiteAccountStore
from backend.wildbound_ai.api import create_app
from backend.wildbound_ai.apple_account_service import AppleAccountService
from backend.wildbound_ai.apple_identity import AppleIdentity
from backend.wildbound_ai.apple_login_challenges import SQLiteAppleLoginChallenges
from backend.wildbound_ai.event_store import SQLiteEventStore
from backend.wildbound_ai.server import create_runtime_app


class TestAppleIdentity:
    def verify(self, token, *, expected_nonce):
        if token not in {"test-apple-token", "other-apple-token"} or not expected_nonce:
            return None
        return AppleIdentity(subject=("stable-apple-subject" if token == "test-apple-token"
                                      else "other-apple-subject"))


class RecordingProvider:
    def __init__(self):
        self.contexts = []

    async def propose(self, context):
        self.contexts.append(context)
        return {"schema_version": 1, "persona_version": context.persona_version,
                "event_id": context.event_id, "intent": "recap",
                "memory_ref": None, "tone": "quiet", "confidence": 0.9}


def env(tmp_path):
    return {"WILDBOUND_DATA_DIR": str(tmp_path / "private"),
            "WILDBOUND_APPLE_AUDIENCE": "com.wildbound.lifelab"}


def model_env(tmp_path):
    return {**env(tmp_path), "OPENAI_API_KEY": "test-key-never-used",
            "WILDBOUND_OPENAI_MODEL": "injected-test-model",
            "WILDBOUND_DAILY_MODEL_CALLS": "2",
            "WILDBOUND_DAILY_EXPOSURE_MICROS": "1000",
            "WILDBOUND_PER_CALL_EXPOSURE_MICROS": "500",
            "WILDBOUND_INPUT_PRICE_MICROS_PER_MILLION": "100",
            "WILDBOUND_OUTPUT_PRICE_MICROS_PER_MILLION": "200",
            "WILDBOUND_MODEL_COOLDOWN_SECONDS": "0"}


def sign_in_and_claim(api, *, identity_token="test-apple-token"):
    challenge = api.post("/v1/auth/apple/challenge").json()
    session = api.post("/v1/auth/apple/exchange", json={
        "schema_version": 1, "challenge_id": challenge["challenge_id"],
        "identity_token": identity_token,
    }).json()
    headers = {"Authorization": f"Bearer {session['bearer_token']}"}
    pet = uuid4()
    assert api.post("/v1/auth/pets/claim", headers=headers, json={
        "schema_version": 1, "pet_id": str(pet),
        "sync_consent_version": 1, "confirmed": True,
    }).status_code == 200
    assert api.post("/v1/identities", headers=headers, json={
        "schema_version": 1, "pet_id": str(pet), "species": "forest_spirit",
        "asset_version": "forest-01-v1", "identity_origin": "demo",
        "sync_consent_version": 1,
    }).status_code == 200
    return pet, headers


def test_runtime_requires_explicit_credentials_and_model_budget(tmp_path):
    with pytest.raises(ValueError, match="WILDBOUND_APPLE_AUDIENCE"):
        create_runtime_app(env={"WILDBOUND_DATA_DIR": str(tmp_path)})
    with pytest.raises(ValueError, match="absolute"):
        create_runtime_app(env={"WILDBOUND_DATA_DIR": "relative",
                                "WILDBOUND_APPLE_AUDIENCE": "com.wildbound.lifelab"})
    with pytest.raises(ValueError, match="set together"):
        create_runtime_app(env={**env(tmp_path), "OPENAI_API_KEY": "key"})
    with pytest.raises(ValueError, match="WILDBOUND_DAILY_EXPOSURE_MICROS"):
        create_runtime_app(env={**model_env(tmp_path),
                                "WILDBOUND_DAILY_EXPOSURE_MICROS": ""},
                           provider=RecordingProvider())
    assert not (tmp_path / "private").exists()
    legacy = tmp_path / "legacy"
    legacy.mkdir()
    (legacy / "accounts.sqlite").touch()
    with pytest.raises(ValueError, match="require migration"):
        create_runtime_app(env={"WILDBOUND_APPLE_AUDIENCE": "com.wildbound.lifelab",
                                "WILDBOUND_DATA_DIR": str(legacy)})
    assert not (legacy / "wildbound.sqlite").exists()


def test_account_delete_cannot_be_enabled_across_split_stores(tmp_path):
    accounts = SQLiteAccountStore(tmp_path / "accounts.sqlite")
    apple = AppleAccountService(identity=TestAppleIdentity(),
                                challenges=SQLiteAppleLoginChallenges(
                                    tmp_path / "challenges.sqlite"), accounts=accounts)
    with pytest.raises(ValueError, match="one shared SQLite database"):
        create_app(verifier=accounts,
                   events=SQLiteEventStore(tmp_path / "events.sqlite"),
                   apple_accounts=apple,
                   account_deletion=SQLiteAccountDeletion(accounts.path))


def test_runtime_uses_apple_sessions_and_no_model_without_configuration(tmp_path):
    api = TestClient(create_runtime_app(env=env(tmp_path),
                                        identity_verifier=TestAppleIdentity()))
    assert api.get("/healthz").json() == {"status": "ok"}
    assert api.post("/v1/identities", headers={
        "Authorization": "Bearer arbitrary",
    }, json={}).status_code == 401
    pet, headers = sign_in_and_claim(api)
    assert api.get("/v1/auth/pet/memory-recovery", headers=headers).status_code == 404
    assert api.post(f"/v1/pets/{pet}/intent", headers=headers,
                    json={}).status_code == 404
    assert (tmp_path / "private" / "wildbound.sqlite").exists()
    assert stat.S_IMODE((tmp_path / "private").stat().st_mode) == 0o700
    for name in ("wildbound.sqlite", "apple-challenges.sqlite"):
        assert stat.S_IMODE((tmp_path / "private" / name).stat().st_mode) == 0o600
    with sqlite3.connect(tmp_path / "private" / "wildbound.sqlite") as db:
        assert not db.execute("SELECT 1 FROM sqlite_master WHERE name='model_calls'").fetchone()
        assert not db.execute("""SELECT 1 FROM sqlite_master
            WHERE name='intent_response_metrics'""").fetchone()
    assert api.request("DELETE", "/v1/auth/account", headers=headers, json={
        "schema_version": 1, "confirmed": True,
    }).json() == {"deleted": True}
    assert api.post("/v1/identities", headers=headers, json={}).status_code == 401
    assert api.request("DELETE", "/v1/auth/account", headers=headers, json={
        "schema_version": 1, "confirmed": True,
    }).json() == {"deleted": True}


def test_runtime_tightens_existing_storage_permissions(tmp_path):
    private = tmp_path / "private"
    private.mkdir(mode=0o755)
    state = private / "wildbound.sqlite"
    challenge = private / "apple-challenges.sqlite"
    state.touch(mode=0o644)
    challenge.touch(mode=0o644)
    private.chmod(0o755)
    state.chmod(0o644)
    challenge.chmod(0o644)

    create_runtime_app(env=env(tmp_path), identity_verifier=TestAppleIdentity())

    assert stat.S_IMODE(private.stat().st_mode) == 0o700
    assert stat.S_IMODE(state.stat().st_mode) == 0o600
    assert stat.S_IMODE(challenge.stat().st_mode) == 0o600


def test_runtime_purges_legacy_memory_without_a_source_activity(tmp_path):
    config = env(tmp_path)
    api = TestClient(create_runtime_app(env=config,
                                        identity_verifier=TestAppleIdentity()))
    pet, headers = sign_in_and_claim(api)
    assert api.post(f"/v1/pets/{pet}/memory-consent", headers=headers, json={
        "schema_version": 1, "consent_version": 1, "confirmed": True,
    }).status_code == 200
    state = tmp_path / "private" / "wildbound.sqlite"
    missing_event = uuid4()
    old_memory = uuid4()
    with sqlite3.connect(state) as db:
        account_id = db.execute("SELECT account_id FROM accounts").fetchone()[0]
        db.execute("DROP TRIGGER guard_memory_source_insert")
        db.execute("""INSERT INTO pet_memories VALUES (?, ?, ?, ?, ?, ?, ?, 1)""",
                   (account_id, str(pet), str(old_memory), "user_report",
                    str(missing_event), "old orphan", 1))
    create_runtime_app(env=config, identity_verifier=TestAppleIdentity())
    with sqlite3.connect(state) as db:
        assert db.execute("SELECT COUNT(*) FROM pet_memories").fetchone()[0] == 0
        assert db.execute("SELECT memory_id FROM pet_memory_tombstones").fetchone()[0] == str(old_memory)
        with pytest.raises(sqlite3.IntegrityError, match="memory source activity is missing"):
            db.execute("""INSERT INTO pet_memories VALUES (?, ?, ?, ?, ?, ?, ?, 1)""",
                       (account_id, str(pet), str(uuid4()), "user_report",
                        str(missing_event), "late upload", 1))


def test_cloud_pet_read_requires_active_owned_and_uploaded_identity(tmp_path):
    api = TestClient(create_runtime_app(env=env(tmp_path),
                                        identity_verifier=TestAppleIdentity()))
    challenge = api.post("/v1/auth/apple/challenge").json()
    session = api.post("/v1/auth/apple/exchange", json={
        "schema_version": 1, "challenge_id": challenge["challenge_id"],
        "identity_token": "test-apple-token",
    }).json()
    headers = {"Authorization": f"Bearer {session['bearer_token']}"}
    assert api.get("/v1/auth/pet", headers=headers).status_code == 404
    pet = uuid4()
    assert api.post("/v1/auth/pets/claim", headers=headers, json={
        "schema_version": 1, "pet_id": str(pet),
        "sync_consent_version": 1, "confirmed": True,
    }).status_code == 200
    assert api.get("/v1/auth/pet", headers=headers).status_code == 404
    assert api.post("/v1/identities", headers=headers, json={
        "schema_version": 1, "pet_id": str(pet), "species": "forest_spirit",
        "asset_version": "forest-01-v1", "identity_origin": "demo",
        "sync_consent_version": 1,
    }).status_code == 200
    preview = api.get("/v1/auth/pet", headers=headers)
    assert preview.status_code == 200
    assert preview.headers["cache-control"] == "no-store"
    assert preview.json() == {"schema_version": 1, "sync_consent_version": 1,
                              "identity": {
        "schema_version": 1, "pet_id": str(pet), "species": "forest_spirit",
        "asset_version": "forest-01-v1", "identity_origin": "demo",
        "sync_consent_version": 1,
    }, "persona": None}
    assert api.put(f"/v1/pets/{pet}/persona", headers=headers, json={
        "schema_version": 1, "pet_id": str(pet),
        "persona_version": 2, "tone_preference": "warm",
    }).status_code == 200
    assert api.get("/v1/auth/pet", headers=headers).json()["persona"]["tone_preference"] == "warm"
    other_pet, other_headers = sign_in_and_claim(api,
                                                identity_token="other-apple-token")
    assert other_pet != pet
    assert api.get("/v1/auth/pet", headers=other_headers).json()["identity"]["pet_id"] == str(other_pet)
    assert api.request("DELETE", "/v1/auth/account", headers=headers, json={
        "schema_version": 1, "confirmed": True,
    }).status_code == 200
    assert api.get("/v1/auth/pet", headers=headers).status_code == 401


def test_runtime_wires_confirmed_context_to_metered_model(tmp_path):
    provider = RecordingProvider()
    api = TestClient(create_runtime_app(env=model_env(tmp_path),
                                        identity_verifier=TestAppleIdentity(),
                                        provider=provider))
    pet, headers = sign_in_and_claim(api)
    assert api.put(f"/v1/pets/{pet}/persona", headers=headers, json={
        "schema_version": 1, "pet_id": str(pet),
        "persona_version": 1, "tone_preference": "quiet",
    }).status_code == 200
    event = uuid4()
    start = datetime.now(timezone.utc) - timedelta(hours=2)
    assert api.post("/v1/activities", headers=headers, json={
        "schema_version": 1, "event_id": str(event), "pet_id": str(pet),
        "source_type": "user_report", "activity_type": "walk",
        "started_at": start.isoformat(),
        "ended_at": (start + timedelta(minutes=30)).isoformat(),
        "dedup_key": f"cloud-memory:{event}", "consent_version": 1,
    }).status_code == 200
    assert api.post(f"/v1/pets/{pet}/memory-consent", headers=headers, json={
        "schema_version": 1, "consent_version": 1, "confirmed": True,
    }).status_code == 200
    assert api.post(f"/v1/pets/{pet}/memories", headers=headers, json={
        "schema_version": 1, "memory_id": str(uuid4()), "pet_id": str(pet),
        "source_type": "user_report", "source_ref": str(event),
        "content": "A quiet walk", "consent_version": 1,
        "user_confirmed": True,
    }).status_code == 200
    bundle = api.get("/v1/auth/pet/memory-recovery", headers=headers)
    assert bundle.status_code == 200
    assert bundle.headers["cache-control"] == "no-store"
    assert bundle.json()["pet_id"] == str(pet)
    assert bundle.json()["consent_version"] == 1
    assert [row["event_id"] for row in bundle.json()["activities"]] == [str(event)]
    assert [row["source_ref"] for row in bundle.json()["memories"]] == [str(event)]
    decision = api.post(f"/v1/pets/{pet}/intent", headers=headers, json={
        "schema_version": 1, "event_id": str(event),
        "persona_version": 1, "policy_version": 1,
        "consent_version": 1,
    })
    assert decision.status_code == 200
    assert decision.json()["decision"] == "deliver"
    assert decision.headers["server-timing"].startswith("wildbound;dur=")
    assert int(decision.headers["server-timing"].split("=")[1]) >= 0
    assert len(provider.contexts) == 1
    assert provider.contexts[0].memories[0].content == "A quiet walk"
    replay = api.post(f"/v1/pets/{pet}/intent", headers=headers, json={
        "schema_version": 1, "event_id": str(event),
        "persona_version": 1, "policy_version": 1, "consent_version": 1,
    })
    assert replay.json() == decision.json()
    assert len(provider.contexts) == 1
    with sqlite3.connect(tmp_path / "private" / "wildbound.sqlite") as db:
        account_id = UUID(db.execute("SELECT account_id FROM accounts").fetchone()[0])
    response_metrics = api.app.state.intent_response_metrics.daily(account_id)
    assert response_metrics.responses == 2
    assert response_metrics.decisions == {"deliver": 2}
    with patch.object(api.app.state.intent_response_metrics, "record",
                      side_effect=sqlite3.OperationalError("busy")):
        still_delivered = api.post(f"/v1/pets/{pet}/intent", headers=headers,
                                   json={"schema_version": 1, "event_id": str(event),
                                         "persona_version": 1, "policy_version": 1,
                                         "consent_version": 1})
    assert still_delivered.status_code == 200
    assert still_delivered.json() == decision.json()
    assert api.app.state.intent_response_metrics.daily(account_id).responses == 2
    with sqlite3.connect(tmp_path / "private" / "wildbound.sqlite") as db:
        assert db.execute("SELECT COUNT(*) FROM model_calls").fetchone()[0] == 1
    assert api.delete(f"/v1/pets/{pet}/activities/{event}",
                      headers=headers).json()["deleted"] is True
    assert api.get(f"/v1/pets/{pet}/memories", headers=headers,
                   params={"consent_version": 1}).json() == []
    assert api.get("/v1/auth/pet/memory-recovery", headers=headers).json()["memories"] == []
    with sqlite3.connect(tmp_path / "private" / "wildbound.sqlite") as db:
        assert db.execute("SELECT COUNT(*) FROM pet_memory_tombstones").fetchone()[0] == 1
        account_id = db.execute("SELECT account_id FROM accounts").fetchone()[0]
        with pytest.raises(sqlite3.IntegrityError, match="memory source activity is missing"):
            db.execute("""INSERT INTO pet_memories VALUES (?, ?, ?, ?, ?, ?, ?, 1)""",
                       (account_id, str(pet), str(uuid4()),
                        "user_report", str(event), "late upload", 1))
    next_event = uuid4()
    assert api.post("/v1/activities", headers=headers, json={
        "schema_version": 1, "event_id": str(next_event), "pet_id": str(pet),
        "source_type": "user_report", "activity_type": "walk",
        "started_at": start.isoformat(),
        "ended_at": (start + timedelta(minutes=30)).isoformat(),
        "dedup_key": f"after-source-delete:{next_event}", "consent_version": 1,
    }).status_code == 200
    assert api.post(f"/v1/pets/{pet}/intent", headers=headers, json={
        "schema_version": 1, "event_id": str(next_event),
        "persona_version": 1, "policy_version": 1, "consent_version": 1,
    }).status_code == 200
    assert provider.contexts[-1].memories == []
    other_pet, other_headers = sign_in_and_claim(api,
                                                identity_token="other-apple-token")
    assert other_pet != pet
    assert api.get("/v1/auth/pet/memory-recovery", headers=other_headers).status_code == 404
    assert api.delete(f"/v1/pets/{pet}/memory-consent", headers=headers).status_code == 200
    assert api.get("/v1/auth/pet/memory-recovery", headers=headers).status_code == 404


def test_account_delete_is_confirmed_atomic_and_blocks_late_writes(tmp_path):
    api = TestClient(create_runtime_app(env=model_env(tmp_path),
                                        identity_verifier=TestAppleIdentity(),
                                        provider=RecordingProvider()))
    pet, headers = sign_in_and_claim(api)
    other_pet, other_headers = sign_in_and_claim(api,
                                                identity_token="other-apple-token")
    assert api.post(f"/v1/pets/{pet}/memory-consent", headers=headers, json={
        "schema_version": 1, "consent_version": 1, "confirmed": True,
    }).status_code == 200
    assert api.put(f"/v1/pets/{pet}/persona", headers=headers, json={
        "schema_version": 1, "pet_id": str(pet),
        "persona_version": 1, "tone_preference": "quiet",
    }).status_code == 200
    event = uuid4()
    start = datetime.now(timezone.utc) - timedelta(hours=2)
    assert api.post("/v1/activities", headers=headers, json={
        "schema_version": 1, "event_id": str(event), "pet_id": str(pet),
        "source_type": "user_report", "activity_type": "walk",
        "started_at": start.isoformat(),
        "ended_at": (start + timedelta(minutes=30)).isoformat(),
        "dedup_key": f"account-delete:{event}", "consent_version": 1,
    }).status_code == 200
    assert api.post(f"/v1/pets/{pet}/memories", headers=headers, json={
        "schema_version": 1, "memory_id": str(uuid4()), "pet_id": str(pet),
        "source_type": "user_report", "source_ref": str(event),
        "content": "A quiet walk", "consent_version": 1,
        "user_confirmed": True,
    }).status_code == 200
    assert api.post(f"/v1/pets/{pet}/intent", headers=headers, json={
        "schema_version": 1, "event_id": str(event),
        "persona_version": 1, "policy_version": 1, "consent_version": 1,
    }).status_code == 200
    assert api.delete("/v1/auth/account", headers=headers).status_code == 422
    assert api.request("DELETE", "/v1/auth/account", headers=headers, json={
        "schema_version": 1, "confirmed": False,
    }).status_code == 422
    state = tmp_path / "private" / "wildbound.sqlite"
    with sqlite3.connect(state) as db:
        original_id = db.execute("SELECT account_id FROM accounts WHERE apple_subject=?",
                                 ("stable-apple-subject",)).fetchone()[0]
        assert db.execute("SELECT COUNT(*) FROM activity_events WHERE account_id=?",
                          (original_id,)).fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM pet_memories WHERE account_id=?",
                          (original_id,)).fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM model_calls WHERE account_id=?",
                          (original_id,)).fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM intent_response_metrics WHERE account_id=?",
                          (original_id,)).fetchone()[0] == 1
    assignment = api.app.state.experiment_assignments.assign_b1(
        UUID(original_id), pet, experiment_id="b1-pilot-v1",
        assignment_version=1, qualifying_event_id=event, draw=lambda _: 1)
    assert assignment.variant == "ai"
    with sqlite3.connect(state) as db:
        assert db.execute("SELECT COUNT(*) FROM experiment_assignments WHERE account_id=?",
                          (original_id,)).fetchone()[0] == 1
    assert api.request("DELETE", "/v1/auth/account", headers=headers, json={
        "schema_version": 1, "confirmed": True,
    }).json() == {"deleted": True}
    assert api.request("DELETE", "/v1/auth/account", headers=headers, json={
        "schema_version": 1, "confirmed": True,
    }).json() == {"deleted": True}

    assert api.post("/v1/auth/pets/claim", headers=other_headers, json={
        "schema_version": 1, "pet_id": str(other_pet),
        "sync_consent_version": 1, "confirmed": True,
    }).json()["claimed"] is False
    with sqlite3.connect(state) as db:
        assert db.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] == 1
        receipt = db.execute("""SELECT token_hash, expires_at
            FROM account_deletion_receipts""").fetchone()
        assert receipt is not None and len(receipt[0]) == 64
        assert headers["Authorization"].removeprefix("Bearer ") != receipt[0]
        assert receipt[1] > datetime.now(timezone.utc).timestamp()
        db.execute("UPDATE account_deletion_receipts SET expires_at=0")
        assert db.execute("SELECT pet_id FROM pet_identities").fetchone()[0] == str(other_pet)
        assert db.execute("SELECT 1 FROM pet_memory_consent WHERE account_id=?",
                          (original_id,)).fetchone() is None
        assert db.execute("SELECT 1 FROM model_calls WHERE account_id=?",
                          (original_id,)).fetchone() is None
        assert db.execute("SELECT 1 FROM experiment_assignments WHERE account_id=?",
                          (original_id,)).fetchone() is None
        assert db.execute("SELECT 1 FROM intent_response_metrics WHERE account_id=?",
                          (original_id,)).fetchone() is None
        with pytest.raises(sqlite3.IntegrityError, match="account no longer exists"):
            db.execute("""INSERT INTO pet_memory_consent VALUES (?, ?, 1, 1)""",
                       (original_id, str(pet)))
        with pytest.raises(sqlite3.IntegrityError, match="account no longer exists"):
            db.execute("""INSERT INTO experiment_assignments VALUES
                (?, ?, 'b1', 'b1-pilot-v1', 1, 'ai', ?)""",
                (original_id, str(pet), datetime.now(timezone.utc).isoformat()))
        with pytest.raises(sqlite3.IntegrityError, match="account no longer exists"):
            db.execute("""INSERT INTO intent_response_metrics
                (account_id, pet_id, utc_day, created_at, server_ms, decision, reason_code)
                VALUES (?, ?, '2026-12-01', ?, 1, 'deliver', 'model_approved')""",
                (original_id, str(pet), datetime.now(timezone.utc).isoformat()))
    assert api.request("DELETE", "/v1/auth/account", headers=headers, json={
        "schema_version": 1, "confirmed": True,
    }).status_code == 401
    with sqlite3.connect(state) as db:
        assert db.execute("SELECT COUNT(*) FROM account_deletion_receipts").fetchone()[0] == 0

    assert api.request("DELETE", "/v1/auth/account", headers=other_headers, json={
        "schema_version": 1, "confirmed": True,
    }).status_code == 200
    assert api.post("/v1/auth/pets/claim", headers=other_headers, json={
        "schema_version": 1, "pet_id": str(uuid4()),
        "sync_consent_version": 1, "confirmed": True,
    }).status_code == 401
    with sqlite3.connect(state) as db:
        for table in ("accounts", "account_sessions", "pet_scopes", "pet_identities",
                      "pet_personas", "activity_events", "activity_tombstones",
                      "pet_memory_consent", "pet_memories", "pet_memory_tombstones",
                      "model_calls", "pet_call_cooldown", "experiment_assignments"):
            assert db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
    # A fresh Apple login after erasure receives a new account rather than the old data.
    challenge = api.post("/v1/auth/apple/challenge").json()
    relogin = api.post("/v1/auth/apple/exchange", json={
        "schema_version": 1, "challenge_id": challenge["challenge_id"],
        "identity_token": "test-apple-token",
    })
    assert relogin.status_code == 200
    assert relogin.json()["account_id"] != original_id
