"""Verify a native Sign in with Apple identity token before account exchange.

This verifies identity only. It does not grant a pet scope, persist a session,
or treat the Apple token as a Wildbound API bearer token.
"""

from __future__ import annotations

from dataclasses import dataclass
from hmac import compare_digest
from typing import Any, Callable

import jwt
from jwt import PyJWKClient


APPLE_ISSUER = "https://appleid.apple.com"
APPLE_KEYS_URL = "https://appleid.apple.com/auth/keys"


@dataclass(frozen=True)
class AppleIdentity:
    subject: str


class AppleIdentityVerifier:
    """Validate an Apple ID token against a server-held expected nonce.

    The caller must issue and consume that nonce once. Accepting a nonce
    supplied by the same request as the token would allow token replay.
    """

    def __init__(self, *, audience: str,
                 key_resolver: Callable[[str], Any] | None = None):
        if not audience or audience.strip() != audience:
            raise ValueError("Apple audience must be a configured app identifier")
        self.audience = audience
        if key_resolver is None:
            jwks = PyJWKClient(APPLE_KEYS_URL, timeout=3, lifespan=300)
            key_resolver = lambda token: jwks.get_signing_key_from_jwt(token).key
        self._key_resolver = key_resolver

    def verify(self, token: str, *, expected_nonce: str) -> AppleIdentity | None:
        if not token or not expected_nonce:
            return None
        try:
            header = jwt.get_unverified_header(token)
            if header.get("alg") != "RS256" or not header.get("kid"):
                return None
            claims = jwt.decode(
                token, self._key_resolver(token), algorithms=["RS256"],
                audience=self.audience, issuer=APPLE_ISSUER,
                options={"require": ["exp", "iat", "iss", "aud", "sub", "nonce"]},
                leeway=30,
            )
        except (jwt.PyJWTError, ValueError, TypeError, OSError):
            return None
        subject = claims.get("sub")
        nonce = claims.get("nonce")
        if not isinstance(subject, str) or not subject.strip():
            return None
        if not isinstance(nonce, str) or not compare_digest(nonce, expected_nonce):
            return None
        return AppleIdentity(subject=subject)
