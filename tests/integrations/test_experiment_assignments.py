from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from backend.wildbound_ai.account_deletion import SQLiteAccountDeletion
from backend.wildbound_ai.account_store import SQLiteAccountStore
from backend.wildbound_ai.event_store import (ActivitySubmission, IdentitySubmission,
                                              SQLiteEventStore)
from backend.wildbound_ai.experiment_assignments import (
    AssignmentConflict, AssignmentIneligible, SQLiteExperimentAssignments,
)


NOW = datetime(2026, 12, 1, 8, tzinfo=timezone.utc)


def prepared_stores(tmp_path):
    path = tmp_path / "wildbound.sqlite"
    accounts = SQLiteAccountStore(path)
    events = SQLiteEventStore(path)
    assignments = SQLiteExperimentAssignments(path)
    session = accounts.create_session("verified-apple-subject")
    pet_id = uuid4()
    assert accounts.claim_pet(session.account_id, pet_id, sync_consent_version=1)
    assert events.save_identity(session.account_id, IdentitySubmission(
        schema_version=1, pet_id=pet_id, species="forest_spirit",
        asset_version="forest-01", identity_origin="demo", sync_consent_version=1))
    event_id = uuid4()
    assert events.save_activity(session.account_id, ActivitySubmission(
        schema_version=1, event_id=event_id, pet_id=pet_id,
        source_type="user_report", activity_type="walk",
        started_at=NOW - timedelta(hours=2),
        ended_at=NOW - timedelta(hours=1, minutes=30),
        dedup_key=f"experiment:{event_id}", consent_version=1))[0]
    return path, accounts, events, assignments, session, pet_id, event_id


def test_b1_assignment_is_stable_scoped_and_cannot_switch_experiment(tmp_path):
    _, accounts, events, assignments, session, pet_id, event_id = prepared_stores(tmp_path)
    attempts = []

    def draw(options):
        attempts.append(options)
        return 1

    first = assignments.assign_b1(
        session.account_id, pet_id, experiment_id="b1-pilot-v1",
        assignment_version=1, qualifying_event_id=event_id, now=NOW, draw=draw)
    assert first.variant == "ai"
    assert first.assigned_at == NOW
    assert assignments.assign_b1(
        session.account_id, pet_id, experiment_id="b1-pilot-v1",
        assignment_version=1, qualifying_event_id=uuid4(), now=NOW,
        draw=lambda _: 0) == first
    assert attempts == [2]
    assert SQLiteExperimentAssignments(assignments.path).get_b1(
        session.account_id, pet_id) == first
    assert assignments.get_b1(uuid4(), pet_id) is None
    with pytest.raises(AssignmentConflict):
        assignments.assign_b1(session.account_id, pet_id,
                              experiment_id="b1-pilot-v2", assignment_version=2,
                              qualifying_event_id=event_id, now=NOW)
    other = accounts.create_session("another-verified-subject")
    with pytest.raises(AssignmentIneligible):
        assignments.assign_b1(other.account_id, pet_id,
                              experiment_id="b1-pilot-v1", assignment_version=1,
                              qualifying_event_id=event_id, now=NOW)
    assert events.delete_activity(session.account_id, pet_id, event_id)
    assert assignments.get_b1(session.account_id, pet_id) == first


def test_b1_assignment_requires_owned_past_activity_and_valid_config(tmp_path):
    _, accounts, _, assignments, session, pet_id, event_id = prepared_stores(tmp_path)
    with pytest.raises(AssignmentIneligible):
        assignments.assign_b1(session.account_id, pet_id,
                              experiment_id="b1-pilot-v1", assignment_version=1,
                              qualifying_event_id=event_id,
                              now=NOW - timedelta(days=1))
    with pytest.raises(AssignmentIneligible):
        assignments.assign_b1(session.account_id, pet_id,
                              experiment_id="b1-pilot-v1", assignment_version=1,
                              qualifying_event_id=uuid4(), now=NOW)
    with pytest.raises(ValueError, match="experiment_id"):
        assignments.assign_b1(session.account_id, pet_id,
                              experiment_id="contains private text", assignment_version=1,
                              qualifying_event_id=event_id, now=NOW)
    with pytest.raises(ValueError, match="draw"):
        assignments.assign_b1(session.account_id, pet_id,
                              experiment_id="b1-pilot-v1", assignment_version=1,
                              qualifying_event_id=event_id, now=NOW, draw=lambda _: 2)
    assert assignments.get_b1(session.account_id, pet_id) is None
    assert accounts.deactivate_pet(session.account_id, pet_id)
    with pytest.raises(AssignmentIneligible):
        assignments.assign_b1(session.account_id, pet_id,
                              experiment_id="b1-pilot-v1", assignment_version=1,
                              qualifying_event_id=event_id, now=NOW)


def test_concurrent_assignment_draws_once_and_cloud_deletion_erases_it(tmp_path):
    path, accounts, _, assignments, session, pet_id, event_id = prepared_stores(tmp_path)
    draws = []

    def draw(options):
        draws.append(options)
        return 0

    def assign():
        return assignments.assign_b1(
            session.account_id, pet_id, experiment_id="b1-pilot-v1",
            assignment_version=1, qualifying_event_id=event_id, now=NOW, draw=draw)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = list(pool.map(lambda _: assign(), range(2)))
    assert first == second
    assert first.variant == "rule"
    assert draws == [2]
    assert SQLiteAccountDeletion(path).delete(session.account_id, session.bearer_token)
    assert assignments.get_b1(session.account_id, pet_id) is None
    assert accounts.verify(session.bearer_token) is None
    with pytest.raises(AssignmentIneligible):
        assign()


def test_pet_cloud_deletion_erases_assignment(tmp_path):
    _, accounts, events, assignments, session, pet_id, event_id = prepared_stores(tmp_path)
    assignments.assign_b1(session.account_id, pet_id,
                          experiment_id="b1-pilot-v1", assignment_version=1,
                          qualifying_event_id=event_id, now=NOW, draw=lambda _: 0)
    assert events.delete_pet_sync(session.account_id, pet_id)
    # Deleting the cloud identity itself must remove research assignment in
    # the same SQLite transaction, even before scope deactivation runs.
    assert assignments.get_b1(session.account_id, pet_id) is None
    assert accounts.deactivate_pet(session.account_id, pet_id)
    assert assignments.get_b1(session.account_id, pet_id) is None
