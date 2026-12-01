import asyncio
import sqlite3
from uuid import uuid4

import pytest

from backend.wildbound_ai.contracts import LifeContext, MemorySnippet
from backend.wildbound_ai.gateway import IntentGateway
from backend.wildbound_ai.memory_store import SQLiteMemoryStore
from backend.wildbound_ai.quota import MeteredIntentGateway, SQLiteCallQuota


def memory(pet_id, *, source="user_report", consent_version=1, confirmed=True):
    return MemorySnippet(memory_id=uuid4(), pet_id=pet_id, source_type=source,
                         source_ref=uuid4(),
                         content="A walk we chose to remember", user_confirmed=confirmed,
                         consent_version=consent_version)


def test_memory_is_scoped_to_account_pet_and_consent_version(tmp_path):
    store = SQLiteMemoryStore(tmp_path / "memory.sqlite")
    owner, stranger, pet, other_pet = uuid4(), uuid4(), uuid4(), uuid4()
    assert store.grant(owner, pet, consent_version=1)
    assert not store.grant(owner, pet, consent_version=1)
    assert store.grant(stranger, pet, consent_version=1)
    assert store.grant(owner, other_pet, consent_version=1)
    saved = memory(pet)
    assert store.save(owner, saved, cloud_processing_consent=True, consent_version=1)
    assert not store.save(owner, saved, cloud_processing_consent=True, consent_version=1)
    reopened = SQLiteMemoryStore(store.path)
    assert reopened.list(owner, pet, cloud_processing_consent=True, consent_version=1) == [saved]
    assert store.list(stranger, pet, cloud_processing_consent=True, consent_version=1) == []
    assert store.list(owner, other_pet, cloud_processing_consent=True, consent_version=1) == []
    with pytest.raises(PermissionError):
        store.list(owner, pet, cloud_processing_consent=True, consent_version=2)
    assert saved.content in store.export(owner, pet, cloud_processing_consent=True, consent_version=1)
    assert saved.content not in store.export(stranger, pet, cloud_processing_consent=True,
                                             consent_version=1)
    with pytest.raises(ValueError, match="different content"):
        store.save(owner, saved.model_copy(update={"content": "Changed"}),
                   cloud_processing_consent=True, consent_version=1)


def test_unconfirmed_unconsented_and_unverified_source_cannot_be_saved(tmp_path):
    store = SQLiteMemoryStore(tmp_path / "memory.sqlite")
    owner, pet = uuid4(), uuid4()
    with pytest.raises(ValueError, match="positive"):
        store.grant(owner, pet, consent_version=0)
    with pytest.raises(PermissionError):
        store.save(owner, memory(pet), cloud_processing_consent=False, consent_version=1)
    with pytest.raises(PermissionError):
        store.save(owner, memory(pet), cloud_processing_consent=True, consent_version=1)
    assert store.grant(owner, pet, consent_version=1)
    with pytest.raises(PermissionError):
        store.save(owner, memory(pet, confirmed=False),
                   cloud_processing_consent=True, consent_version=1)
    with pytest.raises(PermissionError):
        store.save(owner, memory(pet), cloud_processing_consent=True, consent_version=2)
    with pytest.raises(ValueError, match="trusted activity repository"):
        store.save(owner, memory(pet, source="verified_activity"),
                   cloud_processing_consent=True, consent_version=1)
    with pytest.raises(ValueError, match="source reference"):
        store.save(owner, memory(pet).model_copy(update={"source_ref": None}),
                   cloud_processing_consent=True, consent_version=1)
    with pytest.raises(ValueError, match="content"):
        store.save(owner, memory(pet).model_copy(update={"content": " \n "}),
                   cloud_processing_consent=True, consent_version=1)
    with pytest.raises(PermissionError):
        store.list(owner, pet, cloud_processing_consent=False, consent_version=1)
    with pytest.raises(PermissionError):
        store.export(owner, pet, cloud_processing_consent=False, consent_version=1)
    assert store.list(owner, pet, cloud_processing_consent=True, consent_version=1) == []
    padded = memory(pet).model_copy(update={"content": "  A paper butterfly  "})
    assert store.save(owner, padded, cloud_processing_consent=True, consent_version=1)
    assert store.list(owner, pet, cloud_processing_consent=True,
                      consent_version=1)[0].content == "A paper butterfly"
    assert not store.save(owner, padded, cloud_processing_consent=True, consent_version=1)


def test_delete_arriving_before_delayed_upload_prevents_resurrection(tmp_path):
    store = SQLiteMemoryStore(tmp_path / "memory.sqlite")
    owner, pet = uuid4(), uuid4()
    draft = memory(pet)
    assert store.grant(owner, pet, consent_version=1)
    assert not store.delete(owner, pet, draft.memory_id)
    with pytest.raises(ValueError, match="deleted under this consent version"):
        store.save(owner, draft, cloud_processing_consent=True, consent_version=1)
    assert store.list(owner, pet, cloud_processing_consent=True, consent_version=1) == []
    assert store.revoke(owner, pet) == 0
    with sqlite3.connect(store.path) as db:
        assert db.execute("SELECT COUNT(*) FROM pet_memory_tombstones").fetchone()[0] == 0
    assert store.grant(owner, pet, consent_version=2)
    with pytest.raises(PermissionError):
        store.save(owner, draft, cloud_processing_consent=True, consent_version=1)
    renewed = draft.model_copy(update={"consent_version": 2})
    assert store.save(owner, renewed, cloud_processing_consent=True, consent_version=2)


def test_update_delete_revoke_and_cache_invalidation(tmp_path):
    class RememberProvider:
        async def propose(self, context):
            return {"schema_version": 1, "persona_version": context.persona_version,
                    "event_id": context.event_id, "intent": "remember",
                    "memory_ref": context.memories[0].memory_id,
                    "tone": "warm", "confidence": 0.8}

    owner, pet = uuid4(), uuid4()
    quota = SQLiteCallQuota(tmp_path / "quota.sqlite", daily_limit=5)
    store = SQLiteMemoryStore(tmp_path / "memory.sqlite", quota=quota)
    assert store.grant(owner, pet, consent_version=1)
    first = memory(pet)
    assert store.save(owner, first, cloud_processing_consent=True, consent_version=1)
    context = LifeContext(
        pet_id=pet, event_id=uuid4(), event_source="user_report",
        activity_type="walk", duration_minutes=30, persona_version=1,
        consent_version=1, policy_version=1, cloud_processing_consent=True,
        safety_context="normal", mode="activity_recap", memories=[first],
    )
    gateway = MeteredIntentGateway(IntentGateway(RememberProvider()), quota)
    assert asyncio.run(gateway.evaluate(context, account_id=owner)).intent == "remember"
    assert store.update(owner, pet, first.memory_id, "  A revised walk  ",
                        cloud_processing_consent=True, consent_version=1)
    assert store.list(owner, pet, cloud_processing_consent=True,
                      consent_version=1)[0].content == "A revised walk"
    assert asyncio.run(gateway.evaluate(context, account_id=owner)).reason_code == "memory_cache_invalidated"
    stranger = uuid4()
    assert store.grant(stranger, pet, consent_version=1)
    assert not store.update(stranger, pet, first.memory_id, "Other",
                            cloud_processing_consent=True, consent_version=1)
    with pytest.raises(PermissionError):
        store.update(owner, pet, first.memory_id, "Other",
                     cloud_processing_consent=True, consent_version=2)
    with pytest.raises(PermissionError):
        store.update(owner, pet, first.memory_id, "Other",
                     cloud_processing_consent=False, consent_version=1)
    with pytest.raises(ValueError):
        store.update(owner, pet, first.memory_id, " ",
                     cloud_processing_consent=True, consent_version=1)
    assert store.delete(owner, pet, first.memory_id)
    assert not store.delete(owner, pet, first.memory_id)
    with pytest.raises(ValueError, match="deleted under this consent version"):
        store.save(owner, first, cloud_processing_consent=True, consent_version=1)
    second = memory(pet)
    assert store.save(owner, second, cloud_processing_consent=True, consent_version=1)
    assert store.revoke(owner, pet) == 1
    assert store.revoke(owner, pet) == 0
    with pytest.raises(PermissionError):
        SQLiteMemoryStore(store.path).list(owner, pet,
                                           cloud_processing_consent=True,
                                           consent_version=1)
    with pytest.raises(PermissionError):
        store.save(owner, memory(pet), cloud_processing_consent=True, consent_version=1)
    with pytest.raises(PermissionError):
        store.grant(owner, pet, consent_version=1)
    assert store.grant(owner, pet, consent_version=2)
    assert store.list(owner, pet, cloud_processing_consent=True, consent_version=2) == []
    with sqlite3.connect(store.path) as db:
        serialized = " ".join(str(row) for row in db.execute("SELECT * FROM pet_memories"))
    assert first.content not in serialized and second.content not in serialized


def test_legacy_memory_without_source_reference_is_removed_on_migration(tmp_path):
    path = tmp_path / "memory.sqlite"
    owner, pet = uuid4(), uuid4()
    with sqlite3.connect(path) as db:
        db.execute("""CREATE TABLE pet_memories (
            account_id TEXT NOT NULL, pet_id TEXT NOT NULL, memory_id TEXT NOT NULL,
            source_type TEXT NOT NULL, content TEXT NOT NULL,
            consent_version INTEGER NOT NULL, user_confirmed INTEGER NOT NULL,
            PRIMARY KEY (account_id, pet_id, memory_id))""")
        db.execute("""INSERT INTO pet_memories VALUES (?, ?, ?, ?, ?, ?, ?)""",
                   (str(owner), str(pet), str(uuid4()), "user_report",
                    "Legacy text without provenance", 1, 1))
    SQLiteMemoryStore(path)
    with sqlite3.connect(path) as db:
        columns = {row[1] for row in db.execute("PRAGMA table_info(pet_memories)")}
        remaining = db.execute("SELECT COUNT(*) FROM pet_memories").fetchone()[0]
    assert "source_ref" in columns
    assert remaining == 0
