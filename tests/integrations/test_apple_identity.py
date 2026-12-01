from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from backend.wildbound_ai.apple_identity import AppleIdentity, AppleIdentityVerifier


@pytest.fixture
def key_pair():
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private, private.public_key()


def token(private, **overrides):
    now = datetime.now(timezone.utc)
    claims = {
        "iss": "https://appleid.apple.com",
        "aud": "com.wildbound.lifelab",
        "sub": "apple-user-123",
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "nonce": "server-issued-nonce-digest",
    }
    claims.update(overrides)
    return jwt.encode(claims, private, algorithm="RS256", headers={"kid": "test-key"})


def verifier(public):
    return AppleIdentityVerifier(audience="com.wildbound.lifelab",
                                 key_resolver=lambda _: public)


def test_valid_apple_identity_requires_matching_server_nonce(key_pair):
    private, public = key_pair
    signed = token(private)
    assert verifier(public).verify(
        signed, expected_nonce="server-issued-nonce-digest"
    ) == AppleIdentity(subject="apple-user-123")
    assert verifier(public).verify(signed, expected_nonce="another-nonce") is None


@pytest.mark.parametrize("change", [
    {"iss": "https://attacker.example"},
    {"aud": "other.app"},
    {"exp": datetime.now(timezone.utc) - timedelta(minutes=2)},
    {"iat": datetime.now(timezone.utc) + timedelta(minutes=2)},
    {"sub": ""},
    {"nonce": ""},
])
def test_issuer_audience_time_subject_and_nonce_are_checked(key_pair, change):
    private, public = key_pair
    assert verifier(public).verify(token(private, **change),
                                   expected_nonce="server-issued-nonce-digest") is None


def test_tampered_signature_or_wrong_public_key_is_rejected(key_pair):
    private, public = key_pair
    signed = token(private)
    payload = signed.split(".")
    forged = ".".join([payload[0], payload[1][:-1] +
                       ("A" if payload[1][-1] != "A" else "B"), payload[2]])
    assert verifier(public).verify(forged,
                                   expected_nonce="server-issued-nonce-digest") is None
    another = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    assert verifier(another.public_key()).verify(
        signed, expected_nonce="server-issued-nonce-digest"
    ) is None


def test_hmac_tokens_are_rejected_before_key_resolution(key_pair):
    calls = []
    signed = jwt.encode({"sub": "apple-user-123"}, "test-secret-of-at-least-32-bytes-long", algorithm="HS256",
                        headers={"kid": "fake"})
    candidate = AppleIdentityVerifier(
        audience="com.wildbound.lifelab",
        key_resolver=lambda _: calls.append(True),
    )
    assert candidate.verify(signed, expected_nonce="nonce") is None
    assert calls == []
