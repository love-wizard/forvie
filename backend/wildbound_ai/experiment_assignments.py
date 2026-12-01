"""Durable B1 assignment primitive; not exposed before research consent is ready."""

from __future__ import annotations

import secrets
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterator, Literal
from uuid import UUID


class AssignmentConflict(Exception):
    pass


class AssignmentIneligible(Exception):
    pass


@dataclass(frozen=True)
class ExperimentAssignment:
    account_id: UUID
    pet_id: UUID
    stage: Literal["b1"]
    experiment_id: str
    assignment_version: int
    variant: Literal["rule", "ai"]
    assigned_at: datetime


class SQLiteExperimentAssignments:
    """One immutable B1 allocation per owned pet, with no user activity text.

    The caller must separately verify informed research consent and that the
    first recap was visible. This store only checks server-persisted ownership
    and a qualifying activity; it has no public API until those gates exist.
    """

    def __init__(self, path: str | Path):
        self.path = str(path)
        with self._connect() as db:
            tables = {row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            required = {"accounts", "pet_scopes", "pet_identities", "activity_events"}
            if not required.issubset(tables):
                raise ValueError("account and activity stores must be initialized first")
            db.execute("""CREATE TABLE IF NOT EXISTS experiment_assignments (
                account_id TEXT NOT NULL,
                pet_id TEXT NOT NULL,
                stage TEXT NOT NULL CHECK (stage='b1'),
                experiment_id TEXT NOT NULL,
                assignment_version INTEGER NOT NULL CHECK (assignment_version>0),
                variant TEXT NOT NULL CHECK (variant IN ('rule', 'ai')),
                assigned_at TEXT NOT NULL,
                PRIMARY KEY (account_id, pet_id, stage)
            )""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS erase_experiment_on_account_delete
                AFTER DELETE ON accounts BEGIN
                    DELETE FROM experiment_assignments WHERE account_id=OLD.account_id;
                END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS erase_experiment_on_pet_deactivate
                AFTER UPDATE OF active ON pet_scopes WHEN NEW.active=0 BEGIN
                    DELETE FROM experiment_assignments WHERE pet_id=NEW.pet_id;
                END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS erase_experiment_on_pet_scope_delete
                AFTER DELETE ON pet_scopes BEGIN
                    DELETE FROM experiment_assignments WHERE pet_id=OLD.pet_id;
                END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS erase_experiment_on_identity_delete
                AFTER DELETE ON pet_identities BEGIN
                    DELETE FROM experiment_assignments WHERE pet_id=OLD.pet_id;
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

    @staticmethod
    def _parse(row: tuple[str, str, str, int, str],
               account_id: UUID, pet_id: UUID) -> ExperimentAssignment:
        stage, experiment_id, variant, version, assigned_at = row
        return ExperimentAssignment(account_id, pet_id, stage, experiment_id,
                                    version, variant, datetime.fromisoformat(assigned_at))

    def get_b1(self, account_id: UUID, pet_id: UUID) -> ExperimentAssignment | None:
        with self._connect() as db:
            row = db.execute("""SELECT stage, experiment_id, variant,
                assignment_version, assigned_at
                FROM experiment_assignments
                WHERE account_id=? AND pet_id=? AND stage='b1'""",
                (str(account_id), str(pet_id))).fetchone()
        return None if row is None else self._parse(row, account_id, pet_id)

    def assign_b1(self, account_id: UUID, pet_id: UUID, *, experiment_id: str,
                  assignment_version: int, qualifying_event_id: UUID,
                  now: datetime | None = None,
                  draw: Callable[[int], int] = secrets.randbelow) -> ExperimentAssignment:
        if not experiment_id or len(experiment_id) > 64 or not all(
            char.isascii() and (char.isalnum() or char in "._-")
            for char in experiment_id
        ):
            raise ValueError("experiment_id must be 1-64 ASCII letters, digits, dot, dash, or underscore")
        if assignment_version < 1:
            raise ValueError("assignment_version must be positive")
        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("now must have a timezone")
        now = now.astimezone(timezone.utc)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("""SELECT stage, experiment_id, variant,
                assignment_version, assigned_at
                FROM experiment_assignments
                WHERE account_id=? AND pet_id=? AND stage='b1'""",
                (str(account_id), str(pet_id))).fetchone()
            if existing is not None:
                assignment = self._parse(existing, account_id, pet_id)
                if (assignment.experiment_id != experiment_id or
                    assignment.assignment_version != assignment_version):
                    raise AssignmentConflict("pet is already assigned in B1")
                return assignment
            eligible = db.execute("""SELECT 1 FROM pet_scopes s
                JOIN pet_identities i ON i.pet_id=s.pet_id AND i.account_id=s.account_id
                JOIN activity_events e ON e.pet_id=s.pet_id AND e.account_id=s.account_id
                WHERE s.account_id=? AND s.pet_id=? AND s.active=1
                  AND e.event_id=? AND e.source_type='user_report'
                  AND e.ended_at<=? AND e.consent_version=s.last_consent_version
                  AND i.sync_consent_version=s.last_consent_version""",
                (str(account_id), str(pet_id), str(qualifying_event_id), now.isoformat())
            ).fetchone()
            if eligible is None:
                raise AssignmentIneligible("owned qualifying activity is required")
            bit = draw(2)
            if bit not in (0, 1):
                raise ValueError("assignment draw must return 0 or 1")
            variant = "rule" if bit == 0 else "ai"
            db.execute("""INSERT INTO experiment_assignments VALUES
                (?, ?, 'b1', ?, ?, ?, ?)""",
                (str(account_id), str(pet_id), experiment_id, assignment_version,
                 variant, now.isoformat()))
            return ExperimentAssignment(account_id, pet_id, "b1", experiment_id,
                                        assignment_version, variant, now)
