from concurrent.futures import ThreadPoolExecutor

from backend.wildbound_ai.apple_login_challenges import SQLiteAppleLoginChallenges


def test_login_challenge_is_single_use_and_survives_process_restart(tmp_path):
    path = tmp_path / "login.sqlite"
    first = SQLiteAppleLoginChallenges(path)
    challenge = first.issue(now=1_000)
    assert len(challenge.nonce) >= 32
    second = SQLiteAppleLoginChallenges(path)
    assert second.take(challenge.challenge_id, now=1_010) == challenge.nonce
    assert first.take(challenge.challenge_id, now=1_011) is None


def test_expired_login_challenge_cannot_be_used(tmp_path):
    store = SQLiteAppleLoginChallenges(tmp_path / "login.sqlite", ttl_seconds=30)
    challenge = store.issue(now=1_000)
    assert store.take(challenge.challenge_id, now=1_030) is None
    assert store.take(challenge.challenge_id, now=1_001) is None


def test_concurrent_exchange_only_takes_challenge_once(tmp_path):
    store = SQLiteAppleLoginChallenges(tmp_path / "login.sqlite")
    challenge = store.issue(now=1_000)
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(
            lambda _: store.take(challenge.challenge_id, now=1_001), range(2)))
    assert results.count(challenge.nonce) == 1
    assert results.count(None) == 1
