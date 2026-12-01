from __future__ import annotations

import sqlite3
from math import ceil
from time import monotonic_ns
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator, Literal
from uuid import UUID

from .contracts import LifeContext, PolicyDecision
from .gateway import IntentGateway, TokenUsage


@dataclass(frozen=True)
class Reservation:
    status: Literal["reserved", "cached", "in_progress", "exhausted", "throttled", "budget_exhausted"]
    decision: PolicyDecision | None = None


@dataclass(frozen=True)
class ModelPricing:
    input_micros_per_million: int
    output_micros_per_million: int

    def __post_init__(self) -> None:
        if self.input_micros_per_million < 0 or self.output_micros_per_million < 0:
            raise ValueError("model prices cannot be negative")

    def estimate_micros(self, usage: TokenUsage) -> int:
        numerator = (usage.input_tokens * self.input_micros_per_million
                     + usage.output_tokens * self.output_micros_per_million)
        return (numerator + 999_999) // 1_000_000


@dataclass(frozen=True)
class DailyAttemptMetrics:
    attempts: int
    completed: int
    pending: int
    observed_latency_attempts: int
    unknown_latency_attempts: int
    latency_p50_ms: int | None
    latency_p95_ms: int | None
    decisions: dict[str, int]
    reason_codes: dict[str, int]


class SQLiteCallQuota:
    """Atomic, durable call-count limit for an already authenticated account.

    This does not authenticate callers. Failed or timed-out provider attempts
    still count and hold the per-pet cooldown, since the provider may have charged
    for them. Token cost is an estimate only when usage and pricing are available.
    """

    def __init__(self, path: str | Path, *, daily_limit: int,
                 pending_ttl_seconds: int = 60, pricing: ModelPricing | None = None,
                 minimum_interval_seconds: int = 0,
                 daily_exposure_limit_micros: int | None = None,
                 max_exposure_per_call_micros: int | None = None):
        if daily_limit < 1:
            raise ValueError("daily_limit must be positive")
        if pending_ttl_seconds < 1:
            raise ValueError("pending_ttl_seconds must be positive")
        if minimum_interval_seconds < 0:
            raise ValueError("minimum_interval_seconds cannot be negative")
        if (daily_exposure_limit_micros is None) != (max_exposure_per_call_micros is None):
            raise ValueError("both exposure limits must be configured together")
        if daily_exposure_limit_micros is not None and (
            max_exposure_per_call_micros is None
            or max_exposure_per_call_micros < 1
            or daily_exposure_limit_micros < max_exposure_per_call_micros
        ):
            raise ValueError("exposure limits must be positive and permit one call")
        self.path = str(path)
        self.daily_limit = daily_limit
        self.pending_ttl_seconds = pending_ttl_seconds
        self.pricing = pricing
        self.minimum_interval_seconds = minimum_interval_seconds
        self.daily_exposure_limit_micros = daily_exposure_limit_micros
        self.max_exposure_per_call_micros = max_exposure_per_call_micros
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS model_calls (
                account_id TEXT NOT NULL,
                pet_id TEXT NOT NULL,
                event_id TEXT NOT NULL,
                persona_version INTEGER NOT NULL,
                consent_version INTEGER NOT NULL,
                policy_version INTEGER NOT NULL,
                utc_day TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('pending', 'complete')),
                pending_until TEXT NOT NULL,
                decision_json TEXT,
                input_tokens INTEGER,
                output_tokens INTEGER,
                estimated_cost_micros INTEGER,
                reserved_exposure_micros INTEGER,
                latency_ms INTEGER CHECK (latency_ms IS NULL OR latency_ms >= 0),
                PRIMARY KEY (account_id, pet_id, event_id, persona_version,
                             consent_version, policy_version)
            )""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(model_calls)")}
            if "reserved_exposure_micros" not in columns:
                db.execute("ALTER TABLE model_calls ADD COLUMN reserved_exposure_micros INTEGER")
            if "latency_ms" not in columns:
                db.execute("ALTER TABLE model_calls ADD COLUMN latency_ms INTEGER")
            db.execute("""CREATE INDEX IF NOT EXISTS model_calls_day
                ON model_calls(account_id, utc_day)""")
            db.execute("""CREATE TABLE IF NOT EXISTS pet_call_cooldown (
                account_id TEXT NOT NULL,
                pet_id TEXT NOT NULL,
                next_allowed_at TEXT NOT NULL,
                PRIMARY KEY (account_id, pet_id)
            )""")

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=5)
        db.execute("PRAGMA busy_timeout = 5000")
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _key(account_id: UUID, context: LifeContext) -> tuple[str, str, str, int, int, int]:
        return (str(account_id), str(context.pet_id), str(context.event_id), context.persona_version,
                context.consent_version, context.policy_version)

    def reserve(self, account_id: UUID, context: LifeContext, *, now: datetime | None = None) -> Reservation:
        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("now must have a timezone")
        now = now.astimezone(timezone.utc)
        day = now.date().isoformat()
        key = self._key(account_id, context)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("""SELECT status, decision_json, pending_until FROM model_calls
                WHERE account_id=? AND pet_id=? AND event_id=? AND persona_version=?
                  AND consent_version=? AND policy_version=?""", key).fetchone()
            if row is not None:
                if row[0] == "complete" and row[1] is not None:
                    return Reservation("cached", PolicyDecision.model_validate_json(row[1]))
                if datetime.fromisoformat(row[2]) <= now:
                    decision = IntentGateway._fallback(context, "model_attempt_interrupted")
                    db.execute("""UPDATE model_calls SET status='complete', decision_json=?
                        WHERE account_id=? AND pet_id=? AND event_id=? AND persona_version=?
                          AND consent_version=? AND policy_version=?""",
                        (decision.model_dump_json(), *key))
                    return Reservation("cached", decision)
                return Reservation("in_progress")
            used = db.execute("""SELECT COUNT(*) FROM model_calls
                WHERE account_id=? AND utc_day=?""", (key[0], day)).fetchone()[0]
            if used >= self.daily_limit:
                return Reservation("exhausted")
            if self.daily_exposure_limit_micros is not None:
                assert self.max_exposure_per_call_micros is not None
                reserved = db.execute("""SELECT COALESCE(SUM(
                    MAX(COALESCE(reserved_exposure_micros, ?),
                        COALESCE(estimated_cost_micros, 0))), 0) FROM model_calls
                    WHERE account_id=? AND utc_day=?""",
                    (self.max_exposure_per_call_micros, key[0], day)).fetchone()[0]
                if reserved + self.max_exposure_per_call_micros > self.daily_exposure_limit_micros:
                    return Reservation("budget_exhausted")
            if self.minimum_interval_seconds:
                cooldown = db.execute("""SELECT next_allowed_at FROM pet_call_cooldown
                    WHERE account_id=? AND pet_id=?""", (key[0], key[1])).fetchone()
                if cooldown is not None and datetime.fromisoformat(cooldown[0]) > now:
                    return Reservation("throttled")
            db.execute("""INSERT INTO model_calls
                (account_id, pet_id, event_id, persona_version, consent_version,
                 policy_version, utc_day, status, pending_until, reserved_exposure_micros)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)""",
                (*key, day, (now + timedelta(seconds=self.pending_ttl_seconds)).isoformat(),
                 self.max_exposure_per_call_micros))
            if self.minimum_interval_seconds:
                db.execute("""INSERT INTO pet_call_cooldown
                    (account_id, pet_id, next_allowed_at) VALUES (?, ?, ?)
                    ON CONFLICT(account_id, pet_id) DO UPDATE SET next_allowed_at=excluded.next_allowed_at""",
                    (key[0], key[1],
                     (now + timedelta(seconds=self.minimum_interval_seconds)).isoformat()))
            return Reservation("reserved")

    def complete(self, account_id: UUID, context: LifeContext, decision: PolicyDecision,
                 usage: TokenUsage | None = None, latency_ms: int | None = None) -> None:
        if latency_ms is not None and latency_ms < 0:
            raise ValueError("latency_ms cannot be negative")
        cost = self.pricing.estimate_micros(usage) if usage is not None and self.pricing else None
        with self._connect() as db:
            result = db.execute("""UPDATE model_calls
                SET status='complete', decision_json=?, input_tokens=?,
                    output_tokens=?, estimated_cost_micros=?, latency_ms=?
                WHERE account_id=? AND pet_id=? AND event_id=? AND persona_version=?
                  AND consent_version=? AND policy_version=? AND status='pending'""",
                (decision.model_dump_json(),
                 usage.input_tokens if usage is not None else None,
                 usage.output_tokens if usage is not None else None,
                 cost, latency_ms, *self._key(account_id, context)))
            if result.rowcount != 1:
                raise RuntimeError("model call reservation missing or already completed")

    def invalidate_pet_cache(self, account_id: UUID, pet_id: UUID) -> int:
        """Remove cached memory references after deletion, without refunding calls."""
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute("""SELECT event_id, persona_version, consent_version,
                    policy_version FROM model_calls
                WHERE account_id=? AND pet_id=?""",
                (str(account_id), str(pet_id))).fetchall()
            for event_id, persona_version, consent_version, policy_version in rows:
                decision = PolicyDecision(
                    policy_version=policy_version, decision="fallback",
                    reason_code="memory_cache_invalidated", intent="recap", tone="quiet",
                )
                db.execute("""UPDATE model_calls SET status='complete', decision_json=?
                    WHERE account_id=? AND pet_id=? AND event_id=?
                      AND persona_version=? AND consent_version=? AND policy_version=?""",
                    (decision.model_dump_json(), str(account_id), str(pet_id), event_id,
                     persona_version, consent_version, policy_version))
            return len(rows)

    def daily_usage(self, account_id: UUID, *, now: datetime | None = None) -> dict[str, int]:
        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("now must have a timezone")
        day = now.astimezone(timezone.utc).date().isoformat()
        with self._connect() as db:
            count, input_tokens, output_tokens, cost, unknown_usage, unknown_cost = db.execute("""SELECT
                COUNT(*), SUM(input_tokens), SUM(output_tokens),
                SUM(estimated_cost_micros),
                SUM(CASE WHEN input_tokens IS NULL OR output_tokens IS NULL THEN 1 ELSE 0 END),
                SUM(CASE WHEN estimated_cost_micros IS NULL THEN 1 ELSE 0 END)
                FROM model_calls
                WHERE account_id=? AND utc_day=?""", (str(account_id), day)).fetchone()
        return {"attempts": count, "input_tokens": input_tokens or 0,
                "output_tokens": output_tokens or 0, "estimated_cost_micros": cost or 0,
                "unknown_usage_attempts": unknown_usage or 0,
                "unknown_cost_attempts": unknown_cost or 0}

    def daily_attempt_metrics(self, account_id: UUID, *,
                              now: datetime | None = None) -> DailyAttemptMetrics:
        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("now must have a timezone")
        day = now.astimezone(timezone.utc).date().isoformat()
        with self._connect() as db:
            rows = db.execute("""SELECT status, decision_json, latency_ms
                FROM model_calls WHERE account_id=? AND utc_day=?""",
                (str(account_id), day)).fetchall()
        durations: list[int] = []
        decisions: dict[str, int] = {}
        reasons: dict[str, int] = {}
        completed = 0
        for status, decision_json, latency_ms in rows:
            if status != "complete":
                continue
            completed += 1
            if latency_ms is not None:
                durations.append(latency_ms)
            if decision_json is not None:
                decision = PolicyDecision.model_validate_json(decision_json)
                decisions[decision.decision] = decisions.get(decision.decision, 0) + 1
                reasons[decision.reason_code] = reasons.get(decision.reason_code, 0) + 1
        durations.sort()

        def percentile(fraction: float) -> int | None:
            if not durations:
                return None
            return durations[ceil(len(durations) * fraction) - 1]

        return DailyAttemptMetrics(
            attempts=len(rows), completed=completed, pending=len(rows) - completed,
            observed_latency_attempts=len(durations),
            unknown_latency_attempts=len(rows) - len(durations),
            latency_p50_ms=percentile(0.50), latency_p95_ms=percentile(0.95),
            decisions=decisions, reason_codes=reasons,
        )


class MeteredIntentGateway:
    """B1 domain path; account_id must come from server authentication."""

    def __init__(self, gateway: IntentGateway, quota: SQLiteCallQuota):
        if quota.pending_ttl_seconds <= gateway.timeout_seconds:
            raise ValueError("quota pending TTL must exceed model timeout")
        self.gateway = gateway
        self.quota = quota

    async def evaluate(self, context: LifeContext, *, account_id: UUID,
                       now: datetime | None = None) -> PolicyDecision:
        if context.safety_context != "normal":
            return IntentGateway._silent(context, "risk_activity")
        if not context.cloud_processing_consent:
            return IntentGateway._fallback(context, "consent_required")
        reservation = self.quota.reserve(account_id, context, now=now)
        if reservation.status == "cached":
            assert reservation.decision is not None
            if reservation.decision.memory_ref is not None:
                allowed_ids = {memory.memory_id for memory in context.memories}
                if reservation.decision.memory_ref not in allowed_ids:
                    return IntentGateway._fallback(context, "invalid_memory_reference")
            return reservation.decision
        if reservation.status == "in_progress":
            return IntentGateway._fallback(context, "request_in_progress")
        if reservation.status == "exhausted":
            return IntentGateway._fallback(context, "quota_exhausted")
        if reservation.status == "budget_exhausted":
            return IntentGateway._fallback(context, "budget_exhausted")
        if reservation.status == "throttled":
            return IntentGateway._fallback(context, "frequency_limited")
        started_ns = monotonic_ns()
        try:
            outcome = await self.gateway.evaluate_outcome(context, quota_allowed=True)
            decision = outcome.decision
            usage = outcome.usage
        except Exception:
            decision = IntentGateway._fallback(context, "model_invalid_or_unavailable")
            usage = None
        latency_ms = (monotonic_ns() - started_ns + 999_999) // 1_000_000
        try:
            self.quota.complete(account_id, context, decision, usage,
                                latency_ms=latency_ms)
        except RuntimeError:
            # A memory deletion can invalidate a pending model request.
            return IntentGateway._fallback(context, "memory_cache_invalidated")
        return decision
