from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from uuid import UUID

from pydantic import TypeAdapter

from .contracts import MemorySnippet
from .quota import SQLiteCallQuota


class SQLiteMemoryStore:
    """B1 domain repository. account_id must come from trusted server auth.

    This POC stores only confirmed, short memory snippets. The runtime HTTP
    adapter has Apple-backed sessions; external backup deletion is pending.
    """

    def __init__(self, path: str | Path, *, quota: SQLiteCallQuota | None = None):
        self.path = str(path)
        self.quota = quota
        orphan_scopes: list[tuple[str, str]] = []
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS pet_memories (
                account_id TEXT NOT NULL,
                pet_id TEXT NOT NULL,
                memory_id TEXT NOT NULL,
                source_type TEXT NOT NULL,
                source_ref TEXT NOT NULL,
                content TEXT NOT NULL,
                consent_version INTEGER NOT NULL,
                user_confirmed INTEGER NOT NULL CHECK (user_confirmed = 1),
                PRIMARY KEY (account_id, pet_id, memory_id)
            )""")
            db.execute("""CREATE INDEX IF NOT EXISTS pet_memories_scope
                ON pet_memories(account_id, pet_id, consent_version)""")
            # Earlier POC rows lacked provenance and must not enter model context.
            columns = {row[1] for row in db.execute("PRAGMA table_info(pet_memories)")}
            if "source_ref" not in columns:
                db.execute("ALTER TABLE pet_memories ADD COLUMN source_ref TEXT")
                db.execute("DELETE FROM pet_memories WHERE source_ref IS NULL")
            db.execute("""CREATE TABLE IF NOT EXISTS pet_memory_consent (
                account_id TEXT NOT NULL,
                pet_id TEXT NOT NULL,
                consent_version INTEGER NOT NULL,
                active INTEGER NOT NULL CHECK (active IN (0, 1)),
                PRIMARY KEY (account_id, pet_id)
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS pet_memory_tombstones (
                account_id TEXT NOT NULL,
                pet_id TEXT NOT NULL,
                memory_id TEXT NOT NULL,
                consent_version INTEGER NOT NULL,
                PRIMARY KEY (account_id, pet_id, memory_id)
            )""")
            tables = {row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if "activity_events" in tables:
                # Runtime uses one SQLite file. Purge legacy orphan snippets and
                # make the source check atomic with all future INSERTs.
                orphan_scopes = db.execute("""SELECT DISTINCT m.account_id, m.pet_id
                    FROM pet_memories m WHERE NOT EXISTS (
                        SELECT 1 FROM activity_events a
                        WHERE a.account_id=m.account_id AND a.pet_id=m.pet_id
                        AND a.event_id=m.source_ref AND a.source_type='user_report')""").fetchall()
                db.execute("""INSERT INTO pet_memory_tombstones
                    (account_id, pet_id, memory_id, consent_version)
                    SELECT m.account_id, m.pet_id, m.memory_id, c.consent_version
                    FROM pet_memories m JOIN pet_memory_consent c
                    ON c.account_id=m.account_id AND c.pet_id=m.pet_id AND c.active=1
                    WHERE NOT EXISTS (SELECT 1 FROM activity_events a
                        WHERE a.account_id=m.account_id AND a.pet_id=m.pet_id
                        AND a.event_id=m.source_ref AND a.source_type='user_report')
                    ON CONFLICT(account_id, pet_id, memory_id) DO UPDATE SET
                    consent_version=max(consent_version, excluded.consent_version)""")
                db.execute("""DELETE FROM pet_memories WHERE NOT EXISTS (
                    SELECT 1 FROM activity_events a
                    WHERE a.account_id=pet_memories.account_id
                    AND a.pet_id=pet_memories.pet_id
                    AND a.event_id=pet_memories.source_ref
                    AND a.source_type='user_report')""")
                db.execute("""CREATE TRIGGER IF NOT EXISTS guard_memory_source_insert
                    BEFORE INSERT ON pet_memories
                    WHEN NOT EXISTS (SELECT 1 FROM activity_events a
                        WHERE a.account_id=NEW.account_id AND a.pet_id=NEW.pet_id
                        AND a.event_id=NEW.source_ref AND a.source_type='user_report')
                    BEGIN SELECT RAISE(ABORT, 'memory source activity is missing'); END""")
        if self.quota is not None:
            for account_id, pet_id in orphan_scopes:
                self.quota.invalidate_pet_cache(UUID(account_id), UUID(pet_id))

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

    def grant(self, account_id: UUID, pet_id: UUID, *, consent_version: int) -> bool:
        """Called only after an authenticated, explicit consent action."""
        if consent_version < 1:
            raise ValueError("cloud consent version must be positive")
        key = (str(account_id), str(pet_id))
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("""SELECT consent_version, active FROM pet_memory_consent
                WHERE account_id=? AND pet_id=?""", key).fetchone()
            if existing is not None:
                if existing[0] == consent_version and existing[1] == 1:
                    return False
                if consent_version <= existing[0]:
                    raise PermissionError("renewed consent requires a newer version")
            db.execute("""INSERT INTO pet_memory_consent
                (account_id, pet_id, consent_version, active) VALUES (?, ?, ?, 1)
                ON CONFLICT(account_id, pet_id) DO UPDATE SET
                    consent_version=excluded.consent_version, active=1""",
                (*key, consent_version))
        return True

    @staticmethod
    def _require_consent(db: sqlite3.Connection, account_id: UUID, pet_id: UUID,
                         cloud_processing_consent: bool, consent_version: int) -> None:
        if not cloud_processing_consent:
            raise PermissionError("cloud memory consent is required")
        row = db.execute("""SELECT consent_version, active FROM pet_memory_consent
            WHERE account_id=? AND pet_id=?""",
            (str(account_id), str(pet_id))).fetchone()
        if row != (consent_version, 1):
            raise PermissionError("cloud memory consent is inactive or has changed")

    def active_consent_version(self, account_id: UUID, pet_id: UUID) -> int | None:
        with self._connect() as db:
            row = db.execute("""SELECT consent_version FROM pet_memory_consent
                WHERE account_id=? AND pet_id=? AND active=1""",
                (str(account_id), str(pet_id))).fetchone()
        return row[0] if row is not None else None

    def save(self, account_id: UUID, memory: MemorySnippet, *,
             cloud_processing_consent: bool, consent_version: int) -> bool:
        content = memory.content.strip()
        if not content or len(content) > 160:
            raise ValueError("memory content must contain 1–160 characters")
        if not memory.user_confirmed or memory.consent_version != consent_version:
            raise PermissionError("memory is unconfirmed or consent version has changed")
        if memory.source_ref is None:
            raise ValueError("memory source reference is required")
        if memory.source_type.value == "verified_activity":
            raise ValueError("verified activity memory requires a trusted activity repository")
        key = (str(account_id), str(memory.pet_id), str(memory.memory_id))
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._require_consent(db, account_id, memory.pet_id,
                                  cloud_processing_consent, consent_version)
            tombstone = db.execute("""SELECT consent_version FROM pet_memory_tombstones
                WHERE account_id=? AND pet_id=? AND memory_id=?""", key).fetchone()
            if tombstone is not None:
                if tombstone[0] >= consent_version:
                    raise ValueError("memory ID was deleted under this consent version")
                db.execute("""DELETE FROM pet_memory_tombstones
                    WHERE account_id=? AND pet_id=? AND memory_id=?""", key)
            existing = db.execute("""SELECT source_type, source_ref, content, consent_version
                FROM pet_memories WHERE account_id=? AND pet_id=? AND memory_id=?""", key).fetchone()
            value = (memory.source_type.value, str(memory.source_ref),
                     content, memory.consent_version)
            if existing is not None:
                if existing != value:
                    raise ValueError("memory ID already exists with different content")
                return False
            try:
                db.execute("""INSERT INTO pet_memories
                    (account_id, pet_id, memory_id, source_type, source_ref, content,
                     consent_version, user_confirmed)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 1)""", (*key, *value))
            except sqlite3.IntegrityError as error:
                raise ValueError("memory source activity is missing") from error
        self._invalidate(account_id, memory.pet_id)
        return True

    def list(self, account_id: UUID, pet_id: UUID, *, cloud_processing_consent: bool,
             consent_version: int, limit: int | None = 3) -> list[MemorySnippet]:
        if consent_version < 0 or (limit is not None and limit < 1):
            raise ValueError("invalid consent version or limit")
        sql = """SELECT memory_id, source_type, source_ref, content FROM pet_memories
            WHERE account_id=? AND pet_id=? AND consent_version=?
            ORDER BY rowid DESC"""
        parameters: tuple[object, ...] = (str(account_id), str(pet_id), consent_version)
        if limit is not None:
            sql += " LIMIT ?"
            parameters += (limit,)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._require_consent(db, account_id, pet_id,
                                  cloud_processing_consent, consent_version)
            rows = db.execute(sql, parameters).fetchall()
        return [MemorySnippet(memory_id=UUID(memory_id), pet_id=pet_id,
                              source_type=source_type, source_ref=UUID(source_ref),
                              content=content,
                              user_confirmed=True, consent_version=consent_version)
                for memory_id, source_type, source_ref, content in rows]

    def export(self, account_id: UUID, pet_id: UUID, *, cloud_processing_consent: bool,
               consent_version: int) -> str:
        memories = self.list(account_id, pet_id,
                             cloud_processing_consent=cloud_processing_consent,
                             consent_version=consent_version, limit=None)
        return TypeAdapter(list[MemorySnippet]).dump_json(memories, indent=2).decode("utf-8")

    def update(self, account_id: UUID, pet_id: UUID, memory_id: UUID, content: str, *,
               cloud_processing_consent: bool, consent_version: int) -> bool:
        edited = content.strip()
        if not edited or len(edited) > 160:
            raise ValueError("memory content must contain 1–160 characters")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._require_consent(db, account_id, pet_id,
                                  cloud_processing_consent, consent_version)
            row = db.execute("""SELECT content, consent_version FROM pet_memories
                WHERE account_id=? AND pet_id=? AND memory_id=?""",
                (str(account_id), str(pet_id), str(memory_id))).fetchone()
            if row is None:
                return False
            if row[1] != consent_version:
                raise PermissionError("memory consent version has changed")
            if row[0] == edited:
                return False
            db.execute("""UPDATE pet_memories SET content=?
                WHERE account_id=? AND pet_id=? AND memory_id=?""",
                (edited, str(account_id), str(pet_id), str(memory_id)))
        self._invalidate(account_id, pet_id)
        return True

    def delete(self, account_id: UUID, pet_id: UUID, memory_id: UUID) -> bool:
        """Deletion remains available after consent is withdrawn."""
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            consent = db.execute("""SELECT consent_version, active FROM pet_memory_consent
                WHERE account_id=? AND pet_id=?""", (str(account_id), str(pet_id))).fetchone()
            if consent is not None and consent[1] == 1:
                db.execute("""INSERT INTO pet_memory_tombstones
                    (account_id, pet_id, memory_id, consent_version) VALUES (?, ?, ?, ?)
                    ON CONFLICT(account_id, pet_id, memory_id) DO UPDATE SET
                        consent_version=max(consent_version, excluded.consent_version)""",
                    (str(account_id), str(pet_id), str(memory_id), consent[0]))
            result = db.execute("""DELETE FROM pet_memories
                WHERE account_id=? AND pet_id=? AND memory_id=?""",
                (str(account_id), str(pet_id), str(memory_id)))
        if result.rowcount:
            self._invalidate(account_id, pet_id)
        return result.rowcount != 0

    def delete_by_source(self, account_id: UUID, pet_id: UUID, event_id: UUID) -> int:
        """Clear every snippet citing a deleted self-report in split-store POCs."""
        key = (str(account_id), str(pet_id), str(event_id))
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            consent = db.execute("""SELECT consent_version FROM pet_memory_consent
                WHERE account_id=? AND pet_id=? AND active=1""", key[:2]).fetchone()
            if consent is not None:
                db.execute("""INSERT INTO pet_memory_tombstones
                    (account_id, pet_id, memory_id, consent_version)
                    SELECT account_id, pet_id, memory_id, ? FROM pet_memories
                    WHERE account_id=? AND pet_id=? AND source_ref=?
                    ON CONFLICT(account_id, pet_id, memory_id) DO UPDATE SET
                    consent_version=max(consent_version, excluded.consent_version)""",
                    (consent[0], *key))
            deleted = db.execute("""DELETE FROM pet_memories
                WHERE account_id=? AND pet_id=? AND source_ref=?""", key).rowcount
        if deleted:
            self._invalidate(account_id, pet_id)
        return deleted

    def revoke(self, account_id: UUID, pet_id: UUID) -> int:
        """Remove all retained snippets for a pet when cloud consent is withdrawn."""
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""INSERT INTO pet_memory_consent
                (account_id, pet_id, consent_version, active) VALUES (?, ?, 0, 0)
                ON CONFLICT(account_id, pet_id) DO UPDATE SET active=0""",
                (str(account_id), str(pet_id)))
            result = db.execute("""DELETE FROM pet_memories
                WHERE account_id=? AND pet_id=?""", (str(account_id), str(pet_id)))
            db.execute("""DELETE FROM pet_memory_tombstones
                WHERE account_id=? AND pet_id=?""", (str(account_id), str(pet_id)))
        self._invalidate(account_id, pet_id)
        return result.rowcount

    def _invalidate(self, account_id: UUID, pet_id: UUID) -> None:
        if self.quota is not None:
            self.quota.invalidate_pet_cache(account_id, pet_id)
