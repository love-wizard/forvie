import asyncio
from uuid import uuid4

import pytest
from pydantic import ValidationError

from backend.wildbound_ai.contracts import LifeContext, MemorySnippet
from backend.wildbound_ai.gateway import IntentGateway


class FakeProvider:
    def __init__(self, result=None, delay=0):
        self.result = result
        self.delay = delay
        self.calls = 0

    async def propose(self, context):
        self.calls += 1
        if self.delay:
            await asyncio.sleep(self.delay)
        return self.result


def context(*, consent=True, safety="normal", memories=None):
    return LifeContext(
        pet_id=uuid4(), event_id=uuid4(), event_source="user_report",
        activity_type="hike", duration_minutes=35, persona_version=1,
        consent_version=2, policy_version=1, cloud_processing_consent=consent,
        safety_context=safety, mode="activity_recap", memories=memories or [],
    )


def candidate(ctx, *, intent="recap", memory_ref=None):
    return dict(schema_version=1, persona_version=ctx.persona_version,
                event_id=ctx.event_id, intent=intent, memory_ref=memory_ref,
                tone="curious", confidence=0.8)


@pytest.mark.parametrize("consent,safety,quota,expected", [
    (False, "normal", True, "consent_required"),
    (True, "cycling", True, "risk_activity"),
    (True, "normal", False, "quota_exhausted"),
])
def test_no_provider_call_without_consent_or_in_risk_or_over_quota(
    consent, safety, quota, expected,
):
    ctx = context(consent=consent, safety=safety)
    provider = FakeProvider(candidate(ctx))
    decision = asyncio.run(IntentGateway(provider).evaluate(ctx, quota_allowed=quota))
    assert provider.calls == 0
    assert decision.reason_code == expected
    assert decision.decision == ("silent" if safety != "normal" else "fallback")


def test_only_confirmed_same_pet_memory_can_enter_context_or_be_selected():
    pet_id = uuid4()
    memory = MemorySnippet(memory_id=uuid4(), pet_id=pet_id,
                           source_type="fictional_event", content="Silver moss",
                           user_confirmed=True, consent_version=2)
    data = context().model_dump()
    data["pet_id"] = pet_id
    data["memories"] = [memory]
    ctx = LifeContext.model_validate(data)
    provider = FakeProvider(candidate(ctx, intent="remember", memory_ref=memory.memory_id))
    decision = asyncio.run(IntentGateway(provider).evaluate(ctx, quota_allowed=True))
    assert decision.decision == "deliver"
    assert decision.memory_ref == memory.memory_id

    provider.result = candidate(ctx, intent="remember", memory_ref=uuid4())
    assert asyncio.run(IntentGateway(provider).evaluate(ctx, quota_allowed=True)).reason_code == (
        "invalid_memory_reference"
    )
    with pytest.raises(ValidationError):
        LifeContext.model_validate({**data, "cloud_processing_consent": False})
    with pytest.raises(ValidationError):
        LifeContext.model_validate({**data, "pet_id": uuid4()})
    with pytest.raises(ValidationError):
        LifeContext.model_validate({**data, "memories": [{**memory.model_dump(), "user_confirmed": False}]})


def test_invalid_model_shape_context_or_timeout_uses_rule_fallback():
    ctx = context()
    provider = FakeProvider({**candidate(ctx), "reward": 100})
    assert asyncio.run(IntentGateway(provider).evaluate(ctx, quota_allowed=True)).reason_code == (
        "model_invalid_or_unavailable"
    )
    provider.result = {**candidate(ctx), "event_id": uuid4()}
    assert asyncio.run(IntentGateway(provider).evaluate(ctx, quota_allowed=True)).reason_code == (
        "candidate_context_mismatch"
    )
    provider = FakeProvider(candidate(ctx), delay=0.02)
    decision = asyncio.run(IntentGateway(provider, timeout_seconds=0.001).evaluate(
        ctx, quota_allowed=True,
    ))
    assert decision.reason_code == "model_timeout"
