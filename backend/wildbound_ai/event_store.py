from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Literal
from uuid import UUID

from pydantic import Field, model_validator

from .contracts import StrictModel


class IdentitySubmission(StrictModel):
    schema_version: Literal[1]
    pet_id: UUID
    species: Literal["forest_spirit"]
    asset_version: str = Field(min_length=1, max_length=100)
    identity_origin: Literal["demo", "hatch"]
    sync_consent_version: int = Field(ge=1)


class PersonaSubmission(StrictModel):
    schema_version: Literal[1]
    pet_id: UUID
    persona_version: int = Field(ge=1)
    tone_preference: Literal["quiet", "curious", "warm"]


class ActivitySubmission(StrictModel):
    schema_version: Literal[1]
    event_id: UUID
    pet_id: UUID
    # A claimed HealthKit source cannot be verified by this POC server.
    source_type: Literal["user_report"]
    activity_type: Literal["walk", "run", "hike"]
    started_at: datetime
    ended_at: datetime
    dedup_key: str = Field(min_length=1, max_length=120)
    consent_version: int = Field(ge=1)

    @model_validator(mode="after")
    def check_interval(self) -> ActivitySubmission:
        if self.started_at.tzinfo is None or self.ended_at.tzinfo is None:
            raise ValueError("activity timestamps must include a timezone")
        minutes = (self.ended_at - self.started_at).total_seconds() / 60
        if not 15 <= minutes <= 1440:
            raise ValueError("activity duration must be 15–1440 minutes")
        return self


class EventStoreConflict(Exception):
    pass


class EventStoreForbidden(Exception):
    pass


class SQLiteEventStore:
    """Minimal versioned identity and self-reported activity reception POC."""

    def __init__(self, path: str | Path):
        self.path = str(path)
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS pet_identities (
                pet_id TEXT PRIMARY KEY,
                account_id TEXT NOT NULL,
                species TEXT NOT NULL,
                asset_version TEXT NOT NULL,
                identity_origin TEXT NOT NULL,
                sync_consent_version INTEGER NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS activity_events (
                account_id TEXT NOT NULL,
                pet_id TEXT NOT NULL,
                event_id TEXT NOT NULL,
                source_type TEXT NOT NULL,
                activity_type TEXT NOT NULL,
                started_at TEXT NOT NULL,
                ended_at TEXT NOT NULL,
                dedup_key TEXT NOT NULL,
                consent_version INTEGER NOT NULL,
                PRIMARY KEY (account_id, pet_id, event_id),
                UNIQUE (account_id, pet_id, dedup_key)
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS activity_tombstones (
                account_id TEXT NOT NULL,
                pet_id TEXT NOT NULL,
                event_id TEXT NOT NULL,
                consent_version INTEGER NOT NULL,
                PRIMARY KEY (account_id, pet_id, event_id)
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS pet_personas (
                account_id TEXT NOT NULL,
                pet_id TEXT NOT NULL,
                persona_version INTEGER NOT NULL,
                tone_preference TEXT NOT NULL,
                PRIMARY KEY (account_id, pet_id)
            )""")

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

    def save_identity(self, account_id: UUID, identity: IdentitySubmission) -> bool:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("""SELECT account_id, species, asset_version,
                identity_origin, sync_consent_version FROM pet_identities WHERE pet_id=?""",
                (str(identity.pet_id),)).fetchone()
            expected = (str(account_id), identity.species, identity.asset_version,
                        identity.identity_origin, identity.sync_consent_version)
            if existing is not None:
                if existing[0] != str(account_id):
                    raise EventStoreForbidden("pet belongs to another account")
                if existing != expected:
                    raise EventStoreConflict("pet identity already exists with different data")
                return False
            db.execute("""INSERT INTO pet_identities
                (pet_id, account_id, species, asset_version, identity_origin,
                 sync_consent_version) VALUES (?, ?, ?, ?, ?, ?)""",
                (str(identity.pet_id), *expected))
        return True

    def get_identity(self, account_id: UUID, pet_id: UUID) -> IdentitySubmission | None:
        with self._connect() as db:
            row = db.execute("""SELECT species, asset_version, identity_origin,
                sync_consent_version FROM pet_identities
                WHERE account_id=? AND pet_id=?""",
                (str(account_id), str(pet_id))).fetchone()
        if row is None:
            return None
        return IdentitySubmission(schema_version=1, pet_id=pet_id,
                                  species=row[0], asset_version=row[1],
                                  identity_origin=row[2], sync_consent_version=row[3])

    def save_activity(self, account_id: UUID, event: ActivitySubmission) -> tuple[bool, UUID]:
        key = (str(account_id), str(event.pet_id))
        start = event.started_at.astimezone(timezone.utc).isoformat()
        end = event.ended_at.astimezone(timezone.utc).isoformat()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            owner = db.execute("""SELECT account_id, sync_consent_version
                FROM pet_identities WHERE pet_id=?""", (str(event.pet_id),)).fetchone()
            if owner is None or owner[0] != str(account_id):
                raise EventStoreForbidden("pet identity is not registered to this account")
            if owner[1] != event.consent_version:
                raise EventStoreForbidden("activity sync consent version has changed")
            deleted_version = db.execute("""SELECT consent_version FROM activity_tombstones
                WHERE account_id=? AND pet_id=? AND event_id=?""",
                (*key, str(event.event_id))).fetchone()
            if deleted_version is not None and deleted_version[0] >= event.consent_version:
                raise EventStoreConflict("activity ID was deleted under this consent version")
            existing = db.execute("""SELECT event_id, source_type, activity_type,
                started_at, ended_at, dedup_key, consent_version FROM activity_events
                WHERE account_id=? AND pet_id=? AND (event_id=? OR dedup_key=?)""",
                (*key, str(event.event_id), event.dedup_key)).fetchone()
            if existing is not None:
                expected = (str(event.event_id), event.source_type, event.activity_type,
                            start, end, event.dedup_key, event.consent_version)
                if existing != expected:
                    raise EventStoreConflict("activity event or dedup key already exists with different data")
                return False, event.event_id
            db.execute("""INSERT INTO activity_events
                (account_id, pet_id, event_id, source_type, activity_type,
                 started_at, ended_at, dedup_key, consent_version)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*key, str(event.event_id), event.source_type, event.activity_type,
                 start, end, event.dedup_key, event.consent_version))
        return True, event.event_id

    def save_persona(self, account_id: UUID, persona: PersonaSubmission, *,
                     sync_consent_version: int) -> bool:
        """Persist the device's versioned preference under an owned pet."""
        key = (str(account_id), str(persona.pet_id))
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            owner = db.execute("""SELECT account_id, sync_consent_version
                FROM pet_identities WHERE pet_id=?""",
                               (str(persona.pet_id),)).fetchone()
            if owner is None or owner[0] != str(account_id):
                raise EventStoreForbidden("pet identity is not registered to this account")
            if owner[1] != sync_consent_version:
                raise EventStoreForbidden("persona sync consent version has changed")
            existing = db.execute("""SELECT persona_version, tone_preference FROM pet_personas
                WHERE account_id=? AND pet_id=?""", key).fetchone()
            if existing is not None:
                if existing == (persona.persona_version, persona.tone_preference):
                    return False
                if persona.persona_version <= existing[0]:
                    raise EventStoreConflict("persona version must increase")
            db.execute("""INSERT INTO pet_personas
                (account_id, pet_id, persona_version, tone_preference) VALUES (?, ?, ?, ?)
                ON CONFLICT(account_id, pet_id) DO UPDATE SET
                    persona_version=excluded.persona_version,
                    tone_preference=excluded.tone_preference""",
                (*key, persona.persona_version, persona.tone_preference))
        return True

    def get_persona(self, account_id: UUID, pet_id: UUID) -> PersonaSubmission | None:
        with self._connect() as db:
            row = db.execute("""SELECT persona_version, tone_preference FROM pet_personas
                WHERE account_id=? AND pet_id=?""",
                (str(account_id), str(pet_id))).fetchone()
        if row is None:
            return None
        return PersonaSubmission(schema_version=1, pet_id=pet_id,
                                 persona_version=row[0], tone_preference=row[1])

    def delete_pet_sync(self, account_id: UUID, pet_id: UUID) -> bool:
        """Erase this account's cloud identity and normalized activities."""
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            owner = db.execute("SELECT account_id FROM pet_identities WHERE pet_id=?",
                               (str(pet_id),)).fetchone()
            if owner is None:
                return False
            if owner[0] != str(account_id):
                raise EventStoreForbidden("pet belongs to another account")
            db.execute("DELETE FROM activity_events WHERE account_id=? AND pet_id=?",
                       (str(account_id), str(pet_id)))
            db.execute("DELETE FROM activity_tombstones WHERE account_id=? AND pet_id=?",
                       (str(account_id), str(pet_id)))
            db.execute("DELETE FROM pet_personas WHERE account_id=? AND pet_id=?",
                       (str(account_id), str(pet_id)))
            db.execute("DELETE FROM pet_identities WHERE pet_id=?", (str(pet_id),))
        return True

    def delete_activity(self, account_id: UUID, pet_id: UUID, event_id: UUID) -> bool:
        """Remove one shared report and reject a delayed POST with the same ID."""
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            owner = db.execute("""SELECT account_id, sync_consent_version
                FROM pet_identities WHERE pet_id=?""", (str(pet_id),)).fetchone()
            if owner is None or owner[0] != str(account_id):
                raise EventStoreForbidden("pet identity is not registered to this account")
            db.execute("""INSERT INTO activity_tombstones
                (account_id, pet_id, event_id, consent_version) VALUES (?, ?, ?, ?)
                ON CONFLICT(account_id, pet_id, event_id) DO UPDATE SET
                    consent_version=max(consent_version, excluded.consent_version)""",
                (str(account_id), str(pet_id), str(event_id), owner[1]))
            tables = {row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if "pet_memories" in tables:
                if {"pet_memory_consent", "pet_memory_tombstones"} <= tables:
                    db.execute("""INSERT INTO pet_memory_tombstones
                        (account_id, pet_id, memory_id, consent_version)
                        SELECT m.account_id, m.pet_id, m.memory_id, c.consent_version
                        FROM pet_memories m JOIN pet_memory_consent c
                        ON c.account_id=m.account_id AND c.pet_id=m.pet_id AND c.active=1
                        WHERE m.account_id=? AND m.pet_id=? AND m.source_ref=?
                        ON CONFLICT(account_id, pet_id, memory_id) DO UPDATE SET
                        consent_version=max(consent_version, excluded.consent_version)""",
                        (str(account_id), str(pet_id), str(event_id)))
                db.execute("""DELETE FROM pet_memories
                    WHERE account_id=? AND pet_id=? AND source_ref=?""",
                    (str(account_id), str(pet_id), str(event_id)))
            result = db.execute("""DELETE FROM activity_events
                WHERE account_id=? AND pet_id=? AND event_id=?""",
                (str(account_id), str(pet_id), str(event_id)))
        return result.rowcount != 0

    def has_activity(self, account_id: UUID, pet_id: UUID, event_id: UUID,
                     *, source_type: Literal["user_report"] = "user_report") -> bool:
        with self._connect() as db:
            return db.execute("""SELECT 1 FROM activity_events
                WHERE account_id=? AND pet_id=? AND event_id=? AND source_type=?""",
                (str(account_id), str(pet_id), str(event_id), source_type)).fetchone() is not None

    def get_activity(self, account_id: UUID, pet_id: UUID,
                     event_id: UUID) -> ActivitySubmission | None:
        """Return only a stored self-report, never client-supplied model context."""
        with self._connect() as db:
            row = db.execute("""SELECT source_type, activity_type, started_at, ended_at,
                dedup_key, consent_version FROM activity_events
                WHERE account_id=? AND pet_id=? AND event_id=? AND source_type='user_report'""",
                (str(account_id), str(pet_id), str(event_id))).fetchone()
        if row is None:
            return None
        return ActivitySubmission(schema_version=1, event_id=event_id, pet_id=pet_id,
                                  source_type=row[0], activity_type=row[1],
                                  started_at=datetime.fromisoformat(row[2]),
                                  ended_at=datetime.fromisoformat(row[3]),
                                  dedup_key=row[4], consent_version=row[5])

    def owns_pet(self, account_id: UUID, pet_id: UUID) -> bool:
        with self._connect() as db:
            return db.execute("""SELECT 1 FROM pet_identities
                WHERE account_id=? AND pet_id=?""",
                (str(account_id), str(pet_id))).fetchone() is not None
