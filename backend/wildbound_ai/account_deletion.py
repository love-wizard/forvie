"""Atomic account erasure for the single-file runtime SQLite database."""

from __future__ import annotations

import sqlite3
import hashlib
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from uuid import UUID


class SQLiteAccountDeletion:
    """Erase account-scoped rows together; reject inserts from late requests."""

    _account_tables = (
        "pet_memories", "pet_memory_consent", "pet_memory_tombstones",
        "activity_events", "activity_tombstones", "pet_personas", "pet_identities",
        "model_calls", "pet_call_cooldown", "experiment_assignments",
        "intent_response_metrics",
        "pet_scopes", "account_sessions",
    )

    def __init__(self, path: Path):
        self.path = path
        with self._connect() as db:
            tables = {row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if "accounts" not in tables:
                raise ValueError("account database must be initialized first")
            db.execute("""CREATE TABLE IF NOT EXISTS account_deletion_receipts (
                token_hash TEXT PRIMARY KEY,
                expires_at REAL NOT NULL
            )""")
            db.execute("DELETE FROM account_deletion_receipts WHERE expires_at<=?",
                       (time.time(),))
            for table in self._account_tables:
                if table not in tables:
                    continue
                db.execute(f"""CREATE TRIGGER IF NOT EXISTS guard_{table}_account_insert
                    BEFORE INSERT ON {table}
                    WHEN NOT EXISTS (
                        SELECT 1 FROM accounts WHERE account_id=NEW.account_id
                    )
                    BEGIN SELECT RAISE(ABORT, 'account no longer exists'); END""")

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
    def _digest(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def was_deleted(self, token: str) -> bool:
        if not token or len(token) > 256:
            return False
        with self._connect() as db:
            db.execute("DELETE FROM account_deletion_receipts WHERE expires_at<=?",
                       (time.time(),))
            return db.execute("""SELECT 1 FROM account_deletion_receipts
                WHERE token_hash=? AND expires_at>?""",
                (self._digest(token), time.time())).fetchone() is not None

    def delete(self, account_id: UUID, token: str) -> bool:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            session = db.execute("""SELECT expires_at FROM account_sessions
                WHERE account_id=? AND token_hash=? AND expires_at>?""",
                (str(account_id), self._digest(token), time.time())).fetchone()
            if session is None:
                return False
            db.execute("DELETE FROM account_deletion_receipts WHERE expires_at<=?",
                       (time.time(),))
            db.execute("""INSERT OR REPLACE INTO account_deletion_receipts
                (token_hash, expires_at) VALUES (?, ?)""",
                (self._digest(token), session[0]))
            tables = {row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            for table in self._account_tables:
                if table in tables:
                    db.execute(f"DELETE FROM {table} WHERE account_id=?", (str(account_id),))
            db.execute("DELETE FROM accounts WHERE account_id=?", (str(account_id),))
        return True
