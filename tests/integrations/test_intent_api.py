from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.wildbound_ai.api import TrustedPrincipal, create_app
from backend.wildbound_ai.event_store import SQLiteEventStore
from backend.wildbound_ai.gateway import IntentGateway
from backend.wildbound_ai.memory_store import SQLiteMemoryStore
from backend.wildbound_ai.quota import MeteredIntentGateway, SQLiteCallQuota


class Verifier:
    def __init__(self, tokens):
        self.tokens = tokens

    def verify(self, token):
        return self.tokens.get(token)


class RecordingProvider:
    def __init__(self):
        self.contexts = []

    async def propose(self, context):
        self.contexts.append(context)
        memory = context.memories[0] if context.memories else None
        return {"schema_version": 1, "persona_version": context.persona_version,
                "event_id": context.event_id,
                "intent": "remember" if memory else "recap",
                "memory_ref": memory.memory_id if memory else None,
                "tone": "warm", "confidence": 0.8}


def setup(tmp_path):
    pet = uuid4()
    owner = TrustedPrincipal(uuid4(), frozenset({pet}), 1)
    stranger = TrustedPrincipal(uuid4(), frozenset({pet}), 1)
    events = SQLiteEventStore(tmp_path / "events.sqlite")
    quota = SQLiteCallQuota(tmp_path / "calls.sqlite", daily_limit=2)
    memories = SQLiteMemoryStore(tmp_path / "memories.sqlite", quota=quota)
    provider = RecordingProvider()
    gateway = MeteredIntentGateway(IntentGateway(provider), quota)
    changed_consent = TrustedPrincipal(owner.account_id, frozenset({pet}), 2)
    api = TestClient(create_app(verifier=Verifier({"owner": owner, "other": stranger,
                                                  "changed": changed_consent}),
                                events=events, memories=memories, model_gateway=gateway))
    headers = {"Authorization": "Bearer owner"}
    identity = {"schema_version": 1, "pet_id": str(pet), "species": "forest_spirit",
                "asset_version": "forest-01-v1", "identity_origin": "demo",
                "sync_consent_version": 1}
    assert api.post("/v1/identities", headers=headers, json=identity).status_code == 200
    persona = {"schema_version": 1, "pet_id": str(pet),
               "persona_version": 1, "tone_preference": "quiet"}
    assert api.put(f"/v1/pets/{pet}/persona", headers=headers,
                   json=persona).json()["changed"] is True
    event_id = uuid4()
    start = datetime.now(timezone.utc) - timedelta(hours=2)
    activity = {"schema_version": 1, "event_id": str(event_id), "pet_id": str(pet),
                "source_type": "user_report", "activity_type": "walk",
                "started_at": start.isoformat(),
                "ended_at": (start + timedelta(minutes=30)).isoformat(),
                "dedup_key": f"manual:{event_id}", "consent_version": 1}
    assert api.post("/v1/activities", headers=headers, json=activity).status_code == 200
    return api, provider, quota, owner, pet, event_id, headers


def test_intent_uses_server_stored_activity_and_authorized_memory(tmp_path):
    api, provider, quota, owner, pet, event_id, headers = setup(tmp_path)
    path = f"/v1/pets/{pet}/intent"
    request = {"schema_version": 1, "event_id": str(event_id),
               "persona_version": 1, "policy_version": 1, "consent_version": 1}
    assert api.post(path, json=request).status_code == 401
    assert api.post(path, headers={"Authorization": "Bearer other"},
                    json=request).status_code == 403
    assert api.post(path, headers=headers, json=request).status_code == 403
    assert api.post(f"/v1/pets/{pet}/memory-consent", headers=headers, json={
        "schema_version": 1, "consent_version": 1, "confirmed": True,
    }).status_code == 200
    memory_id = uuid4()
    assert api.post(f"/v1/pets/{pet}/memories", headers=headers, json={
        "schema_version": 1, "memory_id": str(memory_id), "pet_id": str(pet),
        "source_type": "user_report", "source_ref": str(event_id),
        "content": "We walked together", "consent_version": 1,
        "user_confirmed": True,
    }).status_code == 200
    assert api.post(path, headers=headers, json={**request,
        "memories": [{"content": "a fabricated location"}]}).status_code == 422
    assert api.post(path, headers=headers, json={**request,
        "activity_type": "hike"}).status_code == 422
    first = api.post(path, headers=headers, json=request)
    assert first.status_code == 200
    assert first.json()["decision"] == "deliver"
    assert first.json()["memory_ref"] == str(memory_id)
    assert len(provider.contexts) == 1
    context = provider.contexts[0]
    assert context.event_id == event_id and context.activity_type == "walk"
    assert context.duration_minutes == 30
    assert [memory.content for memory in context.memories] == ["We walked together"]
    assert api.post(path, headers=headers, json=request).json() == first.json()
    assert len(provider.contexts) == 1
    assert quota.daily_usage(owner.account_id)["attempts"] == 1
    assert api.delete(f"/v1/pets/{pet}/memories/{memory_id}",
                      headers=headers).status_code == 200
    after_delete = api.post(path, headers=headers, json=request)
    assert after_delete.json()["reason_code"] == "memory_cache_invalidated"
    assert after_delete.json()["memory_ref"] is None
    assert len(provider.contexts) == 1


def test_intent_rejects_missing_future_and_revoked_sources(tmp_path):
    api, provider, quota, owner, pet, event_id, headers = setup(tmp_path)
    path = f"/v1/pets/{pet}/intent"
    request = {"schema_version": 1, "event_id": str(uuid4()),
               "persona_version": 1, "policy_version": 1, "consent_version": 1}
    assert api.post(path, headers=headers, json=request).status_code == 404
    assert api.post(path, headers=headers, json={**request,
        "policy_version": 2}).status_code == 422
    assert provider.contexts == []
    assert quota.daily_usage(owner.account_id)["attempts"] == 0
    assert api.post(f"/v1/pets/{pet}/memory-consent", headers=headers, json={
        "schema_version": 1, "consent_version": 1, "confirmed": True,
    }).status_code == 200
    future_id = uuid4()
    tomorrow = datetime.now(timezone.utc) + timedelta(days=1)
    assert api.post("/v1/activities", headers=headers, json={
        "schema_version": 1, "event_id": str(future_id), "pet_id": str(pet),
        "source_type": "user_report", "activity_type": "walk",
        "started_at": tomorrow.isoformat(),
        "ended_at": (tomorrow + timedelta(minutes=30)).isoformat(),
        "dedup_key": f"manual:{future_id}", "consent_version": 1,
    }).status_code == 200
    assert api.post(path, headers=headers, json={**request,
        "event_id": str(future_id)}).status_code == 422
    assert api.delete(f"/v1/pets/{pet}/memory-consent", headers=headers).status_code == 200
    assert api.post(path, headers=headers, json={**request,
        "event_id": str(event_id)}).status_code == 403
    assert provider.contexts == []


def test_persona_version_is_owned_monotonic_and_invalidates_old_decisions(tmp_path):
    api, provider, quota, owner, pet, event_id, headers = setup(tmp_path)
    persona_path = f"/v1/pets/{pet}/persona"
    request = {"schema_version": 1, "event_id": str(event_id),
               "persona_version": 1, "policy_version": 1, "consent_version": 1}
    assert api.put(persona_path, headers=headers, json={
        "schema_version": 1, "pet_id": str(pet), "persona_version": 1,
        "tone_preference": "quiet",
    }).json()["changed"] is False
    assert api.put(persona_path, headers={"Authorization": "Bearer other"}, json={
        "schema_version": 1, "pet_id": str(pet), "persona_version": 2,
        "tone_preference": "warm",
    }).status_code == 403
    assert api.put(persona_path, headers={"Authorization": "Bearer changed"}, json={
        "schema_version": 1, "pet_id": str(pet), "persona_version": 2,
        "tone_preference": "warm",
    }).status_code == 403
    assert api.put(persona_path, headers=headers, json={
        "schema_version": 1, "pet_id": str(pet), "persona_version": 1,
        "tone_preference": "warm",
    }).status_code == 409
    assert api.post(f"/v1/pets/{pet}/memory-consent", headers=headers, json={
        "schema_version": 1, "consent_version": 1, "confirmed": True,
    }).status_code == 200
    assert api.post(f"/v1/pets/{pet}/intent", headers=headers,
                    json=request).json()["decision"] == "deliver"
    assert len(provider.contexts) == 1
    assert api.put(persona_path, headers=headers, json={
        "schema_version": 1, "pet_id": str(pet), "persona_version": 2,
        "tone_preference": "warm",
    }).json()["changed"] is True
    assert api.post(f"/v1/pets/{pet}/intent", headers=headers,
                    json=request).status_code == 409
    current = api.post(f"/v1/pets/{pet}/intent", headers=headers,
                       json={**request, "persona_version": 2})
    assert current.status_code == 200
    assert current.json()["decision"] == "deliver"
    assert len(provider.contexts) == 2
    assert provider.contexts[-1].tone_preference == "warm"
    assert quota.daily_usage(owner.account_id)["attempts"] == 2
    assert api.delete(f"/v1/sync/pets/{pet}", headers=headers).status_code == 200
    assert api.post(f"/v1/pets/{pet}/intent", headers=headers,
                    json={**request, "persona_version": 2}).status_code == 403
