"""Minimal persistent account sessions and one-pet sync scope for B1."""

from __future__ import annotations

import hashlib
import secrets
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator
from uuid import UUID, uuid4


@dataclass(frozen=True)
class TrustedPrincipal:
    account_id: UUID
    pet_ids: frozenset[UUID]
    sync_consent_version: int
    deletable_pet_ids: frozenset[UUID] = frozenset()


@dataclass(frozen=True)
class IssuedSession:
    account_id: UUID
    bearer_token: str
    expires_at: float


class AccountScopeConflict(Exception):
    pass


class SQLiteAccountStore:
    """Opaque sessions are stored by digest; a new account has no pet scope."""

    def __init__(self, path: Path, *, session_lifetime_seconds: int = 7 * 24 * 3600):
        if not 3600 <= session_lifetime_seconds <= 30 * 24 * 3600:
            raise ValueError("session lifetime must be 1 hour to 30 days")
        self.path = path
        self.session_lifetime_seconds = session_lifetime_seconds
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS accounts (
                account_id TEXT PRIMARY KEY,
                apple_subject TEXT NOT NULL UNIQUE,
                sync_consent_version INTEGER NOT NULL DEFAULT 0
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS pet_scopes (
                pet_id TEXT PRIMARY KEY,
                account_id TEXT NOT NULL,
                active INTEGER NOT NULL,
                last_consent_version INTEGER NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS account_sessions (
                token_hash TEXT PRIMARY KEY,
                account_id TEXT NOT NULL,
                expires_at REAL NOT NULL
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

    def create_session(self, apple_subject: str, *, now: float | None = None) -> IssuedSession:
        if not apple_subject.strip():
            raise ValueError("verified Apple subject is required")
        now = time.time() if now is None else now
        token = secrets.token_urlsafe(32)
        digest = hashlib.sha256(token.encode("ascii")).hexdigest()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT account_id FROM accounts WHERE apple_subject=?",
                             (apple_subject,)).fetchone()
            account_id = UUID(row[0]) if row else uuid4()
            if row is None:
                db.execute("INSERT INTO accounts (account_id, apple_subject) VALUES (?, ?)",
                           (str(account_id), apple_subject))
            db.execute("DELETE FROM account_sessions WHERE expires_at <= ?", (now,))
            db.execute("INSERT INTO account_sessions VALUES (?, ?, ?)",
                       (digest, str(account_id), now + self.session_lifetime_seconds))
        return IssuedSession(account_id, token, now + self.session_lifetime_seconds)

    def verify(self, token: str, *, now: float | None = None) -> TrustedPrincipal | None:
        if not token or len(token) > 256:
            return None
        now = time.time() if now is None else now
        digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
        with self._connect() as db:
            row = db.execute("""SELECT s.account_id, a.sync_consent_version
                FROM account_sessions s JOIN accounts a ON a.account_id=s.account_id
                WHERE s.token_hash=? AND s.expires_at>?""", (digest, now)).fetchone()
            if row is None:
                return None
            scopes = db.execute("""SELECT pet_id, active FROM pet_scopes
                WHERE account_id=?""", (row[0],)).fetchall()
        pets = frozenset(UUID(pet) for pet, active in scopes if active)
        deleted = frozenset(UUID(pet) for pet, active in scopes if not active)
        return TrustedPrincipal(UUID(row[0]), pets, row[1], deleted)

    def claim_pet(self, account_id: UUID, pet_id: UUID, *,
                  sync_consent_version: int) -> bool:
        if sync_consent_version < 1:
            raise ValueError("sync consent must be positive")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            account = db.execute("""SELECT sync_consent_version FROM accounts
                WHERE account_id=?""", (str(account_id),)).fetchone()
            if account is None:
                raise AccountScopeConflict("account is unknown")
            existing = db.execute("""SELECT account_id, active, last_consent_version
                FROM pet_scopes WHERE pet_id=?""", (str(pet_id),)).fetchone()
            if existing is not None and existing[0] != str(account_id):
                raise AccountScopeConflict("pet belongs to another account")
            if existing is not None and existing[1]:
                if account[0] != sync_consent_version or (
                    existing[2] != sync_consent_version
                ):
                    raise AccountScopeConflict("account scope or consent version differs")
                return False
            if account[0] != 0 or db.execute("""SELECT 1 FROM pet_scopes
                WHERE account_id=? AND active=1""", (str(account_id),)).fetchone():
                raise AccountScopeConflict("account already has an active pet")
            if existing is not None:
                if sync_consent_version <= existing[2]:
                    raise AccountScopeConflict("re-consent version must increase")
                db.execute("""UPDATE pet_scopes SET active=1, last_consent_version=?
                    WHERE pet_id=?""", (sync_consent_version, str(pet_id)))
            else:
                db.execute("INSERT INTO pet_scopes VALUES (?, ?, 1, ?)",
                           (str(pet_id), str(account_id), sync_consent_version))
            db.execute("""UPDATE accounts SET sync_consent_version=?
                WHERE account_id=?""", (sync_consent_version, str(account_id)))
            return True

    def deactivate_pet(self, account_id: UUID, pet_id: UUID) -> bool:
        """Retain ownership as a tombstone so deletion can be retried safely."""
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("""SELECT active FROM pet_scopes
                WHERE pet_id=? AND account_id=?""",
                (str(pet_id), str(account_id))).fetchone()
            if row is None or not row[0]:
                return False
            db.execute("UPDATE pet_scopes SET active=0 WHERE pet_id=?",
                       (str(pet_id),))
            db.execute("""UPDATE accounts SET sync_consent_version=0
                WHERE account_id=?""", (str(account_id),))
            return True

    def revoke_session(self, token: str) -> bool:
        digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
        with self._connect() as db:
            return bool(db.execute("DELETE FROM account_sessions WHERE token_hash=?",
                                   (digest,)).rowcount)
