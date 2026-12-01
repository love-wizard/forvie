from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from backend.wildbound_ai.account_store import SQLiteAccountStore
from backend.wildbound_ai.api import create_app
from backend.wildbound_ai.apple_account_service import AppleAccountService
from backend.wildbound_ai.apple_identity import AppleIdentityVerifier
from backend.wildbound_ai.apple_login_challenges import SQLiteAppleLoginChallenges
from backend.wildbound_ai.event_store import SQLiteEventStore


def setup(tmp_path):
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    accounts = SQLiteAccountStore(tmp_path / "accounts.sqlite")
    service = AppleAccountService(
        identity=AppleIdentityVerifier(
            audience="com.wildbound.lifelab",
            key_resolver=lambda _: private.public_key(),
        ),
        challenges=SQLiteAppleLoginChallenges(tmp_path / "challenges.sqlite"),
        accounts=accounts,
    )
    api = TestClient(create_app(verifier=accounts,
                                events=SQLiteEventStore(tmp_path / "events.sqlite"),
                                apple_accounts=service))
    return api, accounts, private


def signed_identity(private, nonce, subject="apple-user-1"):
    now = datetime.now(timezone.utc)
    return jwt.encode({"iss": "https://appleid.apple.com",
                       "aud": "com.wildbound.lifelab", "sub": subject,
                       "iat": now, "exp": now + timedelta(minutes=5),
                       "nonce": nonce}, private, algorithm="RS256",
                      headers={"kid": "test-key"})


def login(api, private, subject="apple-user-1"):
    challenge_response = api.post("/v1/auth/apple/challenge")
    assert challenge_response.headers["cache-control"] == "no-store"
    challenge = challenge_response.json()
    exchange = api.post("/v1/auth/apple/exchange", json={
        "schema_version": 1, "challenge_id": challenge["challenge_id"],
        "identity_token": signed_identity(private, challenge["nonce"], subject),
    })
    assert exchange.status_code == 200, exchange.text
    assert exchange.headers["cache-control"] == "no-store"
    return challenge, exchange.json()


def test_verified_apple_login_claims_one_pet_before_sync(tmp_path):
    api, accounts, private = setup(tmp_path)
    challenge, session = login(api, private)
    token = session["bearer_token"]
    headers = {"Authorization": f"Bearer {token}"}
    pet = uuid4()
    identity = {"schema_version": 1, "pet_id": str(pet),
                "species": "forest_spirit", "asset_version": "forest-01-v1",
                "identity_origin": "demo", "sync_consent_version": 1}
    assert api.post("/v1/identities", headers=headers, json=identity).status_code == 403
    assert api.post("/v1/identities", headers={
        "Authorization": f"Bearer {signed_identity(private, challenge['nonce'])}"
    }, json=identity).status_code == 401
    assert api.post("/v1/auth/pets/claim", headers=headers, json={
        "schema_version": 1, "pet_id": str(pet),
        "sync_consent_version": 1, "confirmed": False,
    }).status_code == 422
    claim = {"schema_version": 1, "pet_id": str(pet),
             "sync_consent_version": 1, "confirmed": True}
    assert api.post("/v1/auth/pets/claim", headers=headers,
                    json=claim).json()["claimed"] is True
    assert api.post("/v1/auth/pets/claim", headers=headers,
                    json=claim).json()["claimed"] is False
    assert api.post("/v1/identities", headers=headers, json=identity).status_code == 200
    assert api.post("/v1/auth/apple/exchange", json={
        "schema_version": 1, "challenge_id": challenge["challenge_id"],
        "identity_token": signed_identity(private, challenge["nonce"]),
    }).status_code == 401

    second_challenge, second_session = login(api, private)
    assert second_challenge["challenge_id"] != challenge["challenge_id"]
    assert second_session["account_id"] == session["account_id"]
    assert accounts.verify(second_session["bearer_token"]).pet_ids == frozenset({pet})
    with sqlite3.connect(accounts.path) as db:
        assert db.execute("SELECT token_hash FROM account_sessions").fetchone()[0] != token
    assert accounts.revoke_session(token)
    assert api.post("/v1/identities", headers=headers, json=identity).status_code == 401


def test_other_apple_account_cannot_claim_existing_pet(tmp_path):
    api, _, private = setup(tmp_path)
    _, owner = login(api, private)
    pet = uuid4()
    claim = {"schema_version": 1, "pet_id": str(pet),
             "sync_consent_version": 1, "confirmed": True}
    owner_headers = {"Authorization": f"Bearer {owner['bearer_token']}"}
    assert api.post("/v1/auth/pets/claim", headers=owner_headers,
                    json=claim).status_code == 200
    _, stranger = login(api, private, subject="apple-user-2")
    stranger_headers = {"Authorization": f"Bearer {stranger['bearer_token']}"}
    assert api.post("/v1/auth/pets/claim", headers=stranger_headers,
                    json=claim).status_code == 409
    assert api.post("/v1/identities", headers=stranger_headers, json={
        "schema_version": 1, "pet_id": str(pet), "species": "forest_spirit",
        "asset_version": "forest-01-v1", "identity_origin": "demo",
        "sync_consent_version": 1,
    }).status_code == 403


def test_invalid_identity_consumes_challenge_without_issuing_session(tmp_path):
    api, accounts, private = setup(tmp_path)
    challenge = api.post("/v1/auth/apple/challenge").json()
    body = {"schema_version": 1, "challenge_id": challenge["challenge_id"],
            "identity_token": signed_identity(private, "wrong-nonce")}
    assert api.post("/v1/auth/apple/exchange", json=body).status_code == 401
    body["identity_token"] = signed_identity(private, challenge["nonce"])
    assert api.post("/v1/auth/apple/exchange", json=body).status_code == 401
    with sqlite3.connect(accounts.path) as db:
        assert db.execute("SELECT COUNT(*) FROM account_sessions").fetchone()[0] == 0


def test_session_expires_and_cannot_claim_second_pet(tmp_path):
    api, accounts, private = setup(tmp_path)
    _, session = login(api, private)
    token = session["bearer_token"]
    expiry = datetime.fromisoformat(session["expires_at"].replace("Z", "+00:00"))
    # The JSON datetime is rounded to microseconds while SQLite stores the
    # original float. Step past that serialization boundary for a stable test.
    assert accounts.verify(token, now=expiry.timestamp() + 0.00001) is None
    headers = {"Authorization": f"Bearer {token}"}
    claim = {"schema_version": 1, "pet_id": str(uuid4()),
             "sync_consent_version": 1, "confirmed": True}
    assert api.post("/v1/auth/pets/claim", headers=headers,
                    json=claim).status_code == 200
    claim["pet_id"] = str(uuid4())
    assert api.post("/v1/auth/pets/claim", headers=headers,
                    json=claim).status_code == 409


def test_cloud_delete_revokes_upload_scope_but_allows_retry_and_new_pet(tmp_path):
    api, accounts, private = setup(tmp_path)
    _, session = login(api, private)
    headers = {"Authorization": f"Bearer {session['bearer_token']}"}
    old_pet = uuid4()
    claim = {"schema_version": 1, "pet_id": str(old_pet),
             "sync_consent_version": 1, "confirmed": True}
    assert api.post("/v1/auth/pets/claim", headers=headers,
                    json=claim).status_code == 200
    identity = {"schema_version": 1, "pet_id": str(old_pet),
                "species": "forest_spirit", "asset_version": "forest-01-v1",
                "identity_origin": "demo", "sync_consent_version": 1}
    assert api.post("/v1/identities", headers=headers, json=identity).status_code == 200
    path = f"/v1/sync/pets/{old_pet}"
    assert api.delete(path, headers=headers).json()["deleted"] is True
    assert api.delete(path, headers=headers).json()["deleted"] is False
    assert api.post("/v1/identities", headers=headers, json=identity).status_code == 403
    principal = accounts.verify(session["bearer_token"])
    assert principal.pet_ids == frozenset()
    assert principal.deletable_pet_ids == frozenset({old_pet})
    assert principal.sync_consent_version == 0
    assert api.post("/v1/auth/pets/claim", headers=headers,
                    json=claim).status_code == 409

    claim["sync_consent_version"] = 2
    assert api.post("/v1/auth/pets/claim", headers=headers,
                    json=claim).json()["claimed"] is True
    assert api.post("/v1/identities", headers=headers,
                    json={**identity, "sync_consent_version": 2}).status_code == 200
    assert api.delete(path, headers=headers).json()["deleted"] is True

    claim["sync_consent_version"] = 1
    claim["pet_id"] = str(uuid4())
    assert api.post("/v1/auth/pets/claim", headers=headers,
                    json=claim).json()["claimed"] is True
    assert api.post("/v1/identities", headers=headers,
                    json={**identity, "pet_id": claim["pet_id"]}).status_code == 200
    assert api.delete(path, headers=headers).json()["deleted"] is False
