from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Mapping, Protocol

from .contracts import IntentCandidate, LifeContext, PolicyDecision


@dataclass(frozen=True)
class TokenUsage:
    input_tokens: int
    output_tokens: int

    def __post_init__(self) -> None:
        if self.input_tokens < 0 or self.output_tokens < 0:
            raise ValueError("token usage cannot be negative")


@dataclass(frozen=True)
class ProviderResult:
    candidate: Mapping[str, object]
    usage: TokenUsage | None = None


@dataclass(frozen=True)
class GatewayOutcome:
    decision: PolicyDecision
    usage: TokenUsage | None = None


class IntentProvider(Protocol):
    async def propose(self, context: LifeContext) -> Mapping[str, object] | ProviderResult: ...


class IntentGateway:
    """The model chooses an intent; trusted rules decide whether it can be shown.

    No network transport, account binding, or memory repository is included in
    this POC. The caller must establish those before exposing it.
    """

    def __init__(self, provider: IntentProvider, *, timeout_seconds: float = 2.0):
        self.provider = provider
        self.timeout_seconds = timeout_seconds

    async def evaluate(self, context: LifeContext, *, quota_allowed: bool) -> PolicyDecision:
        return (await self.evaluate_outcome(context, quota_allowed=quota_allowed)).decision

    async def evaluate_outcome(self, context: LifeContext, *, quota_allowed: bool) -> GatewayOutcome:
        if context.safety_context != "normal":
            return GatewayOutcome(self._silent(context, "risk_activity"))
        if not context.cloud_processing_consent:
            return GatewayOutcome(self._fallback(context, "consent_required"))
        if not quota_allowed:
            return GatewayOutcome(self._fallback(context, "quota_exhausted"))

        usage = None
        try:
            raw = await asyncio.wait_for(self.provider.propose(context), self.timeout_seconds)
            if isinstance(raw, ProviderResult):
                usage = raw.usage
                raw = raw.candidate
            candidate = IntentCandidate.model_validate(raw)
        except TimeoutError:
            return GatewayOutcome(self._fallback(context, "model_timeout"), usage)
        except Exception:
            return GatewayOutcome(self._fallback(context, "model_invalid_or_unavailable"), usage)

        if candidate.event_id != context.event_id or candidate.persona_version != context.persona_version:
            return GatewayOutcome(self._fallback(context, "candidate_context_mismatch"), usage)
        if candidate.intent == "silent":
            if candidate.memory_ref is not None:
                return GatewayOutcome(self._fallback(context, "invalid_memory_reference"), usage)
            return GatewayOutcome(self._silent(context, "model_chose_silence"), usage)
        if candidate.intent == "remember":
            allowed_ids = {memory.memory_id for memory in context.memories}
            if candidate.memory_ref not in allowed_ids:
                return GatewayOutcome(self._fallback(context, "invalid_memory_reference"), usage)
        elif candidate.memory_ref is not None:
            return GatewayOutcome(self._fallback(context, "invalid_memory_reference"), usage)

        return GatewayOutcome(PolicyDecision(
            policy_version=context.policy_version, decision="deliver", reason_code="allowed",
            intent=candidate.intent, memory_ref=candidate.memory_ref, tone=candidate.tone,
        ), usage)

    @staticmethod
    def _fallback(context: LifeContext, reason: str) -> PolicyDecision:
        return PolicyDecision(policy_version=context.policy_version, decision="fallback",
                              reason_code=reason, intent="recap", tone="quiet")

    @staticmethod
    def _silent(context: LifeContext, reason: str) -> PolicyDecision:
        return PolicyDecision(policy_version=context.policy_version, decision="silent",
                              reason_code=reason)
