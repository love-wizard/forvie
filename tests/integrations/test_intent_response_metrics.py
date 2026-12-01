from datetime import datetime, timedelta, timezone
import sqlite3
from uuid import uuid4

import pytest

from backend.wildbound_ai.account_store import SQLiteAccountStore
from backend.wildbound_ai.contracts import PolicyDecision
from backend.wildbound_ai.event_store import IdentitySubmission, SQLiteEventStore
from backend.wildbound_ai.intent_response_metrics import SQLiteIntentResponseMetrics


def _decision(kind="deliver", reason="model_approved"):
    return PolicyDecision(policy_version=1, decision=kind, reason_code=reason,
                          intent="recap" if kind == "deliver" else None,
                          tone="quiet" if kind == "deliver" else None)


def _owned_pet(path):
    accounts = SQLiteAccountStore(path)
    events = SQLiteEventStore(path)
    account_id = accounts.create_session("apple-subject").account_id
    pet_id = uuid4()
    accounts.claim_pet(account_id, pet_id, sync_consent_version=1)
    events.save_identity(account_id, IdentitySubmission(
        schema_version=1, pet_id=pet_id, species="forest_spirit",
        asset_version="forest-01-v1", identity_origin="demo",
        sync_consent_version=1))
    return accounts, events, account_id, pet_id


def test_response_metrics_count_replays_and_fallback_without_text(tmp_path):
    path = tmp_path / "runtime.sqlite"
    accounts, events, owner, pet = _owned_pet(path)
    metrics = SQLiteIntentResponseMetrics(path)
    now = datetime(2026, 12, 1, 8, tzinfo=timezone.utc)
    for latency, decision in ((10, _decision()), (30, _decision()),
                              (100, _decision("fallback", "quota_exhausted"))):
        assert metrics.record(owner, pet, decision, latency, now=now)
    daily = metrics.daily(owner, now=now)
    assert daily.responses == 3
    assert (daily.server_p50_ms, daily.server_p95_ms) == (30, 100)
    assert daily.decisions == {"deliver": 2, "fallback": 1}
    assert daily.reason_codes == {"model_approved": 2, "quota_exhausted": 1}
    assert metrics.daily(uuid4(), now=now).responses == 0
    with sqlite3.connect(path) as db:
        columns = {row[1] for row in db.execute(
            "PRAGMA table_info(intent_response_metrics)")}
    assert not columns.intersection({"content", "memory_ref", "route", "heart_rate"})
    with pytest.raises(ValueError, match="server_ms"):
        metrics.record(owner, pet, _decision(), -1)
    with pytest.raises(ValueError, match="reason code"):
        metrics.record(owner, pet, _decision(reason="walked at private place"), 1)
    assert accounts.deactivate_pet(owner, pet)
    assert metrics.daily(owner, now=now).responses == 0
    assert not metrics.record(owner, pet, _decision(), 5, now=now)


def test_response_metrics_retention_and_identity_deletion(tmp_path):
    path = tmp_path / "runtime.sqlite"
    _, events, owner, pet = _owned_pet(path)
    metrics = SQLiteIntentResponseMetrics(path, retention_days=32)
    now = datetime(2026, 12, 1, 8, tzinfo=timezone.utc)
    assert metrics.record(owner, pet, _decision(), 12, now=now - timedelta(days=33))
    assert metrics.record(owner, pet, _decision(), 24, now=now)
    assert metrics.daily(owner, now=now - timedelta(days=33)).responses == 0
    assert metrics.daily(owner, now=now).responses == 1
    assert events.delete_pet_sync(owner, pet)
    assert metrics.daily(owner, now=now).responses == 0
    assert not metrics.record(owner, pet, _decision(), 5, now=now)
