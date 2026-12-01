"""Exchange one Apple login challenge for an opaque Wildbound session."""

from __future__ import annotations

from uuid import UUID

from .account_store import IssuedSession, SQLiteAccountStore
from .apple_identity import AppleIdentityVerifier
from .apple_login_challenges import AppleLoginChallenge, SQLiteAppleLoginChallenges


class AppleLoginRejected(Exception):
    pass


class AppleAccountService:
    def __init__(self, *, identity: AppleIdentityVerifier,
                 challenges: SQLiteAppleLoginChallenges,
                 accounts: SQLiteAccountStore):
        self.identity = identity
        self.challenges = challenges
        self.accounts = accounts

    def issue_challenge(self) -> AppleLoginChallenge:
        return self.challenges.issue()

    def exchange(self, challenge_id: UUID, identity_token: str) -> IssuedSession:
        nonce = self.challenges.take(challenge_id)
        if nonce is None:
            raise AppleLoginRejected("login challenge is missing or expired")
        identity = self.identity.verify(identity_token, expected_nonce=nonce)
        if identity is None:
            raise AppleLoginRejected("Apple identity token is invalid")
        return self.accounts.create_session(identity.subject)
