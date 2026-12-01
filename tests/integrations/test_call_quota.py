import asyncio
import sqlite3
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from backend.wildbound_ai.contracts import LifeContext, MemorySnippet, PolicyDecision
from backend.wildbound_ai.gateway import IntentGateway, ProviderResult, TokenUsage
from backend.wildbound_ai.quota import MeteredIntentGateway, ModelPricing, SQLiteCallQuota


class CountingProvider:
    def __init__(self, *, delay=0):
        self.calls = 0
        self.delay = delay

    async def propose(self, context):
        self.calls += 1
        if self.delay:
            await asyncio.sleep(self.delay)
        return {
            "schema_version": 1, "persona_version": context.persona_version,
            "event_id": context.event_id, "intent": "recap", "memory_ref": None,
            "tone": "warm", "confidence": 0.8,
        }


def context(*, consent=True, safety="normal"):
    return LifeContext(
        pet_id=uuid4(), event_id=uuid4(), event_source="user_report",
        activity_type="walk", duration_minutes=20, persona_version=1,
        consent_version=1, policy_version=1, cloud_processing_consent=consent,
        safety_context=safety, mode="activity_recap",
    )


def test_quota_persists_and_replays_without_second_model_call(tmp_path):
    path = tmp_path / "quota.sqlite"
    provider = CountingProvider()
    account_id = uuid4()
    now = datetime(2026, 11, 30, 23, 50, tzinfo=timezone.utc)
    ctx = context()
    gateway = MeteredIntentGateway(IntentGateway(provider), SQLiteCallQuota(path, daily_limit=1))
    first = asyncio.run(gateway.evaluate(ctx, account_id=account_id, now=now))
    assert first.decision == "deliver"
    # A new process can construct a new ledger and get the same saved decision.
    fresh = MeteredIntentGateway(IntentGateway(provider), SQLiteCallQuota(path, daily_limit=1))
    assert asyncio.run(fresh.evaluate(ctx, account_id=account_id, now=now)) == first
    assert provider.calls == 1
    assert fresh.quota.daily_usage(account_id, now=now)["unknown_cost_attempts"] == 1
    assert asyncio.run(fresh.evaluate(context(), account_id=account_id, now=now)).reason_code == "quota_exhausted"
    assert provider.calls == 1
    assert asyncio.run(fresh.evaluate(context(), account_id=account_id, now=now + timedelta(days=1))).decision == "deliver"
    assert provider.calls == 2
    with sqlite3.connect(path) as db:
        serialized = " ".join(str(row) for row in db.execute("SELECT * FROM model_calls"))
    assert "content" not in serialized
    assert "pet_id" not in serialized


def test_concurrent_requests_reserve_one_slot(tmp_path):
    provider = CountingProvider(delay=0.05)
    gateway = MeteredIntentGateway(IntentGateway(provider), SQLiteCallQuota(tmp_path / "calls.sqlite", daily_limit=1))
    account_id = uuid4()
    first_ctx = context()
    second_ctx = context()

    async def race():
        return await asyncio.gather(
            gateway.evaluate(first_ctx, account_id=account_id),
            gateway.evaluate(second_ctx, account_id=account_id),
        )

    decisions = asyncio.run(race())
    assert sorted(decision.reason_code for decision in decisions) == ["allowed", "quota_exhausted"]
    assert provider.calls == 1


def test_pending_duplicate_does_not_call_provider_twice(tmp_path):
    provider = CountingProvider(delay=0.05)
    gateway = MeteredIntentGateway(IntentGateway(provider), SQLiteCallQuota(tmp_path / "calls.sqlite", daily_limit=2))
    account_id = uuid4()
    ctx = context()

    async def race():
        return await asyncio.gather(
            gateway.evaluate(ctx, account_id=account_id),
            gateway.evaluate(ctx, account_id=account_id),
        )

    decisions = asyncio.run(race())
    assert sorted(decision.reason_code for decision in decisions) == ["allowed", "request_in_progress"]
    assert provider.calls == 1


def test_missing_consent_or_risk_does_not_consume_quota(tmp_path):
    provider = CountingProvider()
    gateway = MeteredIntentGateway(IntentGateway(provider), SQLiteCallQuota(tmp_path / "calls.sqlite", daily_limit=1))
    account_id = uuid4()
    assert asyncio.run(gateway.evaluate(context(consent=False), account_id=account_id)).reason_code == "consent_required"
    assert asyncio.run(gateway.evaluate(context(safety="climbing"), account_id=account_id)).reason_code == "risk_activity"
    assert asyncio.run(gateway.evaluate(context(), account_id=account_id)).decision == "deliver"
    assert provider.calls == 1


def test_interrupted_reservation_becomes_cached_rule_fallback(tmp_path):
    quota = SQLiteCallQuota(tmp_path / "calls.sqlite", daily_limit=1, pending_ttl_seconds=3)
    account_id = uuid4()
    ctx = context()
    now = datetime(2026, 11, 30, tzinfo=timezone.utc)
    assert quota.reserve(account_id, ctx, now=now).status == "reserved"
    assert quota.reserve(account_id, ctx, now=now + timedelta(seconds=2)).status == "in_progress"
    expired = quota.reserve(account_id, ctx, now=now + timedelta(seconds=3))
    assert expired.status == "cached"
    assert expired.decision.reason_code == "model_attempt_interrupted"
    assert quota.reserve(account_id, ctx, now=now + timedelta(seconds=4)) == expired
    assert quota.reserve(account_id, context(), now=now + timedelta(seconds=4)).status == "exhausted"


def test_pending_ttl_must_exceed_model_timeout(tmp_path):
    with pytest.raises(ValueError, match="exceed"):
        MeteredIntentGateway(
            IntentGateway(CountingProvider(), timeout_seconds=5),
            SQLiteCallQuota(tmp_path / "calls.sqlite", daily_limit=1, pending_ttl_seconds=5),
        )


def test_cached_memory_intent_is_withdrawn_after_memory_deletion(tmp_path):
    class RememberProvider(CountingProvider):
        async def propose(self, context):
            result = await super().propose(context)
            result["intent"] = "remember"
            result["memory_ref"] = context.memories[0].memory_id
            return result

    provider = RememberProvider()
    pet_id = uuid4()
    memory = MemorySnippet(
        memory_id=uuid4(), pet_id=pet_id, source_type="fictional_event",
        content="A lantern in the trees", user_confirmed=True, consent_version=1,
    )
    data = context().model_dump()
    data["pet_id"] = pet_id
    data["memories"] = [memory]
    ctx = LifeContext.model_validate(data)
    account_id = uuid4()
    quota = SQLiteCallQuota(tmp_path / "calls.sqlite", daily_limit=1)
    gateway = MeteredIntentGateway(IntentGateway(provider), quota)
    assert asyncio.run(gateway.evaluate(ctx, account_id=account_id)).intent == "remember"
    erased = LifeContext.model_validate({**data, "memories": []})
    assert asyncio.run(gateway.evaluate(erased, account_id=account_id)).reason_code == "invalid_memory_reference"
    assert quota.invalidate_pet_cache(account_id, pet_id) == 1
    assert asyncio.run(gateway.evaluate(erased, account_id=account_id)).reason_code == "memory_cache_invalidated"
    with sqlite3.connect(quota.path) as db:
        serialized = " ".join(str(row) for row in db.execute("SELECT * FROM model_calls"))
    assert str(memory.memory_id) not in serialized
    assert provider.calls == 1


def test_invalidation_during_pending_call_drops_model_decision(tmp_path):
    provider = CountingProvider(delay=0.03)
    quota = SQLiteCallQuota(tmp_path / "calls.sqlite", daily_limit=1)
    gateway = MeteredIntentGateway(IntentGateway(provider), quota)
    account_id = uuid4()
    ctx = context()

    async def run():
        task = asyncio.create_task(gateway.evaluate(ctx, account_id=account_id))
        await asyncio.sleep(0.01)
        assert quota.invalidate_pet_cache(account_id, ctx.pet_id) == 1
        return await task

    decision = asyncio.run(run())
    assert decision.reason_code == "memory_cache_invalidated"
    assert provider.calls == 1
    assert asyncio.run(gateway.evaluate(ctx, account_id=account_id)).reason_code == "memory_cache_invalidated"


def test_token_usage_and_configured_cost_are_recorded_once(tmp_path):
    class UsageProvider(CountingProvider):
        async def propose(self, context):
            return ProviderResult(await super().propose(context), TokenUsage(100, 20))

    provider = UsageProvider()
    pricing = ModelPricing(input_micros_per_million=1_250_000,
                           output_micros_per_million=10_000_000)
    quota = SQLiteCallQuota(tmp_path / "calls.sqlite", daily_limit=1, pricing=pricing)
    gateway = MeteredIntentGateway(IntentGateway(provider), quota)
    ctx = context()
    account_id = uuid4()
    now = datetime(2026, 11, 30, tzinfo=timezone.utc)
    assert asyncio.run(gateway.evaluate(ctx, account_id=account_id, now=now)).decision == "deliver"
    assert asyncio.run(gateway.evaluate(ctx, account_id=account_id, now=now)).decision == "deliver"
    assert quota.daily_usage(account_id, now=now) == {
        "attempts": 1, "input_tokens": 100, "output_tokens": 20,
        "estimated_cost_micros": 325, "unknown_usage_attempts": 0,
        "unknown_cost_attempts": 0,
    }
    assert provider.calls == 1
    metrics = quota.daily_attempt_metrics(account_id, now=now)
    assert metrics.attempts == 1
    assert metrics.completed == 1
    assert metrics.observed_latency_attempts == 1
    assert metrics.latency_p50_ms is not None
    assert metrics.latency_p95_ms == metrics.latency_p50_ms
    assert metrics.decisions == {"deliver": 1}
    assert metrics.reason_codes == {"allowed": 1}


def test_daily_attempt_metrics_use_only_ledger_counts_and_ignore_old_missing_latency(tmp_path):
    path = tmp_path / "calls.sqlite"
    quota = SQLiteCallQuota(path, daily_limit=30)
    account_id = uuid4()
    other_account = uuid4()
    now = datetime(2026, 11, 30, tzinfo=timezone.utc)
    for milliseconds in range(1, 21):
        ctx = context()
        assert quota.reserve(account_id, ctx, now=now).status == "reserved"
        decision = PolicyDecision(
            policy_version=1,
            decision="deliver" if milliseconds <= 10 else "fallback",
            reason_code="allowed" if milliseconds <= 10 else "model_timeout",
            intent="recap", tone="quiet",
        )
        quota.complete(account_id, ctx, decision, latency_ms=milliseconds)
    pending = context()
    assert quota.reserve(account_id, pending, now=now).status == "reserved"
    other = context()
    assert quota.reserve(other_account, other, now=now).status == "reserved"
    quota.complete(other_account, other, IntentGateway._fallback(other, "model_timeout"),
                   latency_ms=999)

    metrics = SQLiteCallQuota(path, daily_limit=30).daily_attempt_metrics(
        account_id, now=now)
    assert (metrics.attempts, metrics.completed, metrics.pending) == (21, 20, 1)
    assert (metrics.observed_latency_attempts,
            metrics.unknown_latency_attempts) == (20, 1)
    assert (metrics.latency_p50_ms, metrics.latency_p95_ms) == (10, 19)
    assert metrics.decisions == {"deliver": 10, "fallback": 10}
    assert metrics.reason_codes == {"allowed": 10, "model_timeout": 10}
    assert quota.daily_attempt_metrics(account_id, now=now + timedelta(days=1)).attempts == 0
    with pytest.raises(ValueError, match="latency_ms"):
        quota.complete(account_id, pending, IntentGateway._fallback(pending, "test"),
                       latency_ms=-1)


def test_per_pet_frequency_limit_survives_restart_and_preserves_cached_reply(tmp_path):
    path = tmp_path / "calls.sqlite"
    provider = CountingProvider()
    account_id = uuid4()
    now = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
    first = context()
    gateway = MeteredIntentGateway(
        IntentGateway(provider),
        SQLiteCallQuota(path, daily_limit=10, minimum_interval_seconds=3600),
    )
    assert asyncio.run(gateway.evaluate(first, account_id=account_id, now=now)).decision == "deliver"
    fresh = MeteredIntentGateway(
        IntentGateway(provider),
        SQLiteCallQuota(path, daily_limit=10, minimum_interval_seconds=3600),
    )
    second = first.model_copy(update={"event_id": uuid4()})
    assert asyncio.run(fresh.evaluate(first, account_id=account_id, now=now)).decision == "deliver"
    assert asyncio.run(fresh.evaluate(second, account_id=account_id,
                                      now=now + timedelta(minutes=59))).reason_code == "frequency_limited"
    assert asyncio.run(fresh.evaluate(second, account_id=account_id,
                                      now=now + timedelta(hours=1))).decision == "deliver"
    assert provider.calls == 2
    assert fresh.quota.daily_usage(account_id, now=now)["attempts"] == 2


def test_frequency_reservation_is_atomic_for_two_events_of_same_pet(tmp_path):
    provider = CountingProvider(delay=0.05)
    gateway = MeteredIntentGateway(
        IntentGateway(provider),
        SQLiteCallQuota(tmp_path / "calls.sqlite", daily_limit=10,
                        minimum_interval_seconds=3600),
    )
    account_id = uuid4()
    first = context()
    second = first.model_copy(update={"event_id": uuid4()})

    async def race():
        return await asyncio.gather(
            gateway.evaluate(first, account_id=account_id),
            gateway.evaluate(second, account_id=account_id),
        )

    assert sorted(decision.reason_code for decision in asyncio.run(race())) == [
        "allowed", "frequency_limited",
    ]
    assert provider.calls == 1


def test_negative_frequency_interval_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="minimum_interval_seconds"):
        SQLiteCallQuota(tmp_path / "calls.sqlite", daily_limit=1,
                        minimum_interval_seconds=-1)


def test_exposure_limit_is_atomic_persistent_and_resets_by_utc_day(tmp_path):
    path = tmp_path / "calls.sqlite"
    provider = CountingProvider(delay=0.05)
    account_id = uuid4()
    first = context()
    second = first.model_copy(update={"event_id": uuid4()})
    now = datetime(2026, 11, 30, 23, 59, tzinfo=timezone.utc)
    options = {"daily_limit": 10, "daily_exposure_limit_micros": 500,
               "max_exposure_per_call_micros": 400}
    gateway = MeteredIntentGateway(IntentGateway(provider), SQLiteCallQuota(path, **options))

    async def race():
        return await asyncio.gather(
            gateway.evaluate(first, account_id=account_id, now=now),
            gateway.evaluate(second, account_id=account_id, now=now),
        )

    assert sorted(decision.reason_code for decision in asyncio.run(race())) == [
        "allowed", "budget_exhausted",
    ]
    assert provider.calls == 1
    fresh = MeteredIntentGateway(IntentGateway(provider), SQLiteCallQuota(path, **options))
    assert asyncio.run(fresh.evaluate(second, account_id=account_id, now=now)).reason_code == "budget_exhausted"
    assert provider.calls == 1
    assert asyncio.run(fresh.evaluate(second, account_id=account_id,
                                      now=now + timedelta(minutes=2))).decision == "deliver"
    assert provider.calls == 2


def test_existing_call_rows_consume_exposure_when_budget_is_enabled(tmp_path):
    path = tmp_path / "calls.sqlite"
    account_id = uuid4()
    now = datetime(2026, 11, 30, tzinfo=timezone.utc)
    old_quota = SQLiteCallQuota(path, daily_limit=10)
    assert old_quota.reserve(account_id, context(), now=now).status == "reserved"
    budgeted = SQLiteCallQuota(path, daily_limit=10,
                               daily_exposure_limit_micros=500,
                               max_exposure_per_call_micros=400)
    assert budgeted.reserve(account_id, context(), now=now).status == "budget_exhausted"


def test_observed_cost_above_reservation_stops_further_calls(tmp_path):
    class ExpensiveProvider(CountingProvider):
        async def propose(self, ctx):
            return ProviderResult(await super().propose(ctx), TokenUsage(600, 0))

    provider = ExpensiveProvider()
    quota = SQLiteCallQuota(
        tmp_path / "calls.sqlite", daily_limit=10,
        pricing=ModelPricing(input_micros_per_million=1_000_000,
                             output_micros_per_million=0),
        daily_exposure_limit_micros=900,
        max_exposure_per_call_micros=400,
    )
    gateway = MeteredIntentGateway(IntentGateway(provider), quota)
    account_id = uuid4()
    now = datetime(2026, 11, 30, tzinfo=timezone.utc)
    assert asyncio.run(gateway.evaluate(context(), account_id=account_id,
                                        now=now)).decision == "deliver"
    assert quota.daily_usage(account_id, now=now)["estimated_cost_micros"] == 600
    assert asyncio.run(gateway.evaluate(context(), account_id=account_id,
                                        now=now)).reason_code == "budget_exhausted"
    assert provider.calls == 1


@pytest.mark.parametrize("limit, per_call", [(None, 100), (100, None), (0, 1), (100, 0), (50, 100)])
def test_invalid_exposure_configuration_is_rejected(tmp_path, limit, per_call):
    with pytest.raises(ValueError, match="exposure limits"):
        SQLiteCallQuota(tmp_path / "calls.sqlite", daily_limit=1,
                        daily_exposure_limit_micros=limit,
                        max_exposure_per_call_micros=per_call)
