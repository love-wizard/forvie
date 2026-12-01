"""Text-free server response timing for accepted B1 intent requests."""

from __future__ import annotations

import sqlite3
import re
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from math import ceil
from pathlib import Path
from typing import Iterator
from uuid import UUID

from .contracts import PolicyDecision


@dataclass(frozen=True)
class DailyIntentResponseMetrics:
    responses: int
    server_p50_ms: int | None
    server_p95_ms: int | None
    decisions: dict[str, int]
    reason_codes: dict[str, int]


class SQLiteIntentResponseMetrics:
    """Counts successful HTTP intent responses, including cache and fallback."""

    def __init__(self, path: Path, *, retention_days: int = 32):
        if retention_days < 1:
            raise ValueError("retention_days must be positive")
        self.path = path
        self.retention_days = retention_days
        with self._connect() as db:
            tables = {row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"accounts", "pet_scopes", "pet_identities"}.issubset(tables):
                raise ValueError("account and pet identity stores must be initialized first")
            db.execute("""CREATE TABLE IF NOT EXISTS intent_response_metrics (
                id INTEGER PRIMARY KEY,
                account_id TEXT NOT NULL,
                pet_id TEXT NOT NULL,
                utc_day TEXT NOT NULL,
                created_at TEXT NOT NULL,
                server_ms INTEGER NOT NULL CHECK (server_ms>=0),
                decision TEXT NOT NULL CHECK (decision IN ('deliver','fallback','silent')),
                reason_code TEXT NOT NULL
            )""")
            db.execute("""CREATE INDEX IF NOT EXISTS intent_response_metrics_day
                ON intent_response_metrics(account_id, utc_day)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS erase_intent_metrics_on_pet_delete
                AFTER DELETE ON pet_identities BEGIN
                    DELETE FROM intent_response_metrics
                    WHERE account_id=OLD.account_id AND pet_id=OLD.pet_id;
                END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS erase_intent_metrics_on_pet_deactivate
                AFTER UPDATE OF active ON pet_scopes WHEN NEW.active=0 BEGIN
                    DELETE FROM intent_response_metrics
                    WHERE account_id=NEW.account_id AND pet_id=NEW.pet_id;
                END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS erase_intent_metrics_on_account_delete
                AFTER DELETE ON accounts BEGIN
                    DELETE FROM intent_response_metrics WHERE account_id=OLD.account_id;
                END""")

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=5)
        db.execute("PRAGMA busy_timeout = 5000")
        db.execute("PRAGMA secure_delete = ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def record(self, account_id: UUID, pet_id: UUID, decision: PolicyDecision,
               server_ms: int, *, now: datetime | None = None) -> bool:
        if server_ms < 0:
            raise ValueError("server_ms cannot be negative")
        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("now must have a timezone")
        now = now.astimezone(timezone.utc)
        if re.fullmatch(r"[a-z0-9_]{1,64}", decision.reason_code) is None:
            raise ValueError("invalid reason code")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM intent_response_metrics WHERE created_at<?",
                       ((now - timedelta(days=self.retention_days)).isoformat(),))
            cursor = db.execute("""INSERT INTO intent_response_metrics
                (account_id, pet_id, utc_day, created_at, server_ms, decision, reason_code)
                SELECT ?, ?, ?, ?, ?, ?, ?
                WHERE EXISTS (SELECT 1 FROM pet_identities i
                              JOIN pet_scopes s ON s.pet_id=i.pet_id
                              WHERE i.account_id=? AND i.pet_id=?
                                AND s.account_id=i.account_id AND s.active=1)""",
                (str(account_id), str(pet_id), now.date().isoformat(), now.isoformat(),
                 server_ms, decision.decision, decision.reason_code,
                 str(account_id), str(pet_id)))
            return cursor.rowcount == 1

    def daily(self, account_id: UUID, *, now: datetime | None = None
              ) -> DailyIntentResponseMetrics:
        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("now must have a timezone")
        day = now.astimezone(timezone.utc).date().isoformat()
        with self._connect() as db:
            rows = db.execute("""SELECT server_ms, decision, reason_code
                FROM intent_response_metrics WHERE account_id=? AND utc_day=?""",
                (str(account_id), day)).fetchall()
        durations = sorted(row[0] for row in rows)

        def percentile(fraction: float) -> int | None:
            return durations[ceil(len(durations) * fraction) - 1] if durations else None

        decisions: dict[str, int] = {}
        reasons: dict[str, int] = {}
        for _, decision, reason in rows:
            decisions[decision] = decisions.get(decision, 0) + 1
            reasons[reason] = reasons.get(reason, 0) + 1
        return DailyIntentResponseMetrics(
            responses=len(rows), server_p50_ms=percentile(0.50),
            server_p95_ms=percentile(0.95), decisions=decisions, reason_codes=reasons)
