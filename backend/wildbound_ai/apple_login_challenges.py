"""Single-use server challenges for a future native Apple account exchange."""

from __future__ import annotations

import secrets
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator
from uuid import UUID, uuid4


@dataclass(frozen=True)
class AppleLoginChallenge:
    challenge_id: UUID
    nonce: str


class SQLiteAppleLoginChallenges:
    def __init__(self, path: Path, *, ttl_seconds: int = 300):
        if ttl_seconds < 1 or ttl_seconds > 600:
            raise ValueError("login challenge lifetime must be 1–600 seconds")
        self.path = path
        self.ttl_seconds = ttl_seconds
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS apple_login_challenges (
                challenge_id TEXT PRIMARY KEY,
                nonce TEXT NOT NULL,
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

    def issue(self, *, now: float | None = None) -> AppleLoginChallenge:
        now = time.time() if now is None else now
        challenge = AppleLoginChallenge(uuid4(), secrets.token_urlsafe(32))
        with self._connect() as db:
            db.execute("DELETE FROM apple_login_challenges WHERE expires_at <= ?", (now,))
            db.execute("""INSERT INTO apple_login_challenges
                (challenge_id, nonce, expires_at) VALUES (?, ?, ?)""",
                (str(challenge.challenge_id), challenge.nonce, now + self.ttl_seconds))
        return challenge

    def take(self, challenge_id: UUID, *, now: float | None = None) -> str | None:
        """Consume before verification; a failed exchange cannot replay this nonce."""
        now = time.time() if now is None else now
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("""SELECT nonce, expires_at FROM apple_login_challenges
                WHERE challenge_id = ?""", (str(challenge_id),)).fetchone()
            if row is None:
                return None
            db.execute("DELETE FROM apple_login_challenges WHERE challenge_id = ?",
                       (str(challenge_id),))
            return row[0] if row[1] > now else None
