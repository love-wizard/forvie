from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
from pathlib import Path
import sqlite3
from time import monotonic_ns
from typing import Literal, Protocol
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import Field, field_validator
from starlette.background import BackgroundTask

from .contracts import LifeContext, MemorySnippet, PolicyDecision, StrictModel
from .account_store import AccountScopeConflict, TrustedPrincipal
from .account_deletion import SQLiteAccountDeletion
from .apple_account_service import AppleAccountService, AppleLoginRejected
from .event_store import (ActivitySubmission, EventStoreConflict,
                          EventStoreForbidden, IdentitySubmission, PersonaSubmission,
                          SQLiteEventStore)
from .memory_store import SQLiteMemoryStore
from .intent_response_metrics import SQLiteIntentResponseMetrics
from .quota import MeteredIntentGateway


class TokenVerifier(Protocol):
    """Implementation must verify a server-trusted token on every request."""

    def verify(self, token: str) -> TrustedPrincipal | None: ...


class WriteResult(StrictModel):
    created: bool
    object_id: UUID


class DeleteResult(StrictModel):
    deleted: bool
    pet_id: UUID


class UpdateResult(StrictModel):
    changed: bool
    memory_id: UUID


class PersonaWriteResult(StrictModel):
    changed: bool
    pet_id: UUID
    persona_version: int


class MemoryConsentSubmission(StrictModel):
    schema_version: Literal[1]
    consent_version: int = Field(ge=1)
    confirmed: Literal[True]


class MemorySubmission(StrictModel):
    schema_version: Literal[1]
    memory_id: UUID
    pet_id: UUID
    source_type: Literal["user_report", "fictional_event"]
    source_ref: UUID
    content: str = Field(min_length=1, max_length=160)
    consent_version: int = Field(ge=1)
    user_confirmed: Literal[True]

    @field_validator("content")
    @classmethod
    def normalize_content(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("memory content must not be blank")
        return cleaned


class MemoryEdit(StrictModel):
    schema_version: Literal[1]
    content: str = Field(min_length=1, max_length=160)
    consent_version: int = Field(ge=1)


class RevocationResult(StrictModel):
    deleted_count: int
    pet_id: UUID


class IntentRequest(StrictModel):
    schema_version: Literal[1]
    event_id: UUID
    persona_version: int = Field(ge=1)
    policy_version: Literal[1]
    consent_version: int = Field(ge=1)


class AppleExchangeRequest(StrictModel):
    schema_version: Literal[1]
    challenge_id: UUID
    identity_token: str = Field(min_length=1, max_length=8192)


class AppleChallengeReply(StrictModel):
    challenge_id: UUID
    nonce: str


class AppleSessionReply(StrictModel):
    account_id: UUID
    bearer_token: str
    expires_at: datetime


class PetClaimRequest(StrictModel):
    schema_version: Literal[1]
    pet_id: UUID
    sync_consent_version: int = Field(ge=1)
    confirmed: Literal[True]


class AccountDeletionRequest(StrictModel):
    schema_version: Literal[1]
    confirmed: Literal[True]


class AccountDeletionReply(StrictModel):
    deleted: bool


class PetClaimReply(StrictModel):
    claimed: bool
    pet_id: UUID


class CloudPetSnapshotReply(StrictModel):
    schema_version: Literal[1]
    sync_consent_version: int
    identity: IdentitySubmission
    persona: PersonaSubmission | None


class CloudMemoryRecoveryReply(StrictModel):
    schema_version: Literal[1]
    pet_id: UUID
    consent_version: int
    activities: list[ActivitySubmission]
    memories: list[MemorySnippet]


def create_app(*, verifier: TokenVerifier, events: SQLiteEventStore,
               memories: SQLiteMemoryStore | None = None,
               model_gateway: MeteredIntentGateway | None = None,
               apple_accounts: AppleAccountService | None = None,
               account_deletion: SQLiteAccountDeletion | None = None,
               intent_response_metrics: SQLiteIntentResponseMetrics | None = None) -> FastAPI:
    """Transport POC. No default verifier means it cannot silently run unauthenticated."""
    app = FastAPI(title="Wildbound API POC", version="1.0.0")
    if model_gateway is not None and memories is None:
        raise ValueError("intent endpoint requires a memory consent store")
    if intent_response_metrics is not None and model_gateway is None:
        raise ValueError("intent metrics require a model gateway")
    if account_deletion is not None and apple_accounts is None:
        raise ValueError("account deletion requires an Apple account store")
    if account_deletion is not None:
        paths = [apple_accounts.accounts.path, events.path]
        if memories is not None:
            paths.append(memories.path)
        if model_gateway is not None:
            paths.append(model_gateway.quota.path)
        if intent_response_metrics is not None:
            paths.append(intent_response_metrics.path)
        if any(Path(path).resolve() != account_deletion.path.resolve() for path in paths):
            raise ValueError("account deletion requires one shared SQLite database")

    if intent_response_metrics is not None:
        @app.middleware("http")
        async def measure_intent_response(http_request: Request, call_next):
            if (http_request.method != "POST" or
                    not http_request.url.path.startswith("/v1/pets/") or
                    not http_request.url.path.endswith("/intent")):
                return await call_next(http_request)
            started = monotonic_ns()
            response = await call_next(http_request)
            server_ms = (monotonic_ns() - started + 999_999) // 1_000_000
            response.headers["Server-Timing"] = f"wildbound;dur={server_ms}"
            principal = getattr(http_request.state, "intent_principal", None)
            pet_id = getattr(http_request.state, "intent_pet_id", None)
            decision = getattr(http_request.state, "intent_decision", None)
            if response.status_code == 200 and principal and pet_id and decision:
                async def record_after_response():
                    try:
                        await asyncio.to_thread(intent_response_metrics.record,
                                                principal.account_id, pet_id,
                                                decision, server_ms)
                    except (OSError, sqlite3.Error, ValueError):
                        logging.getLogger(__name__).warning(
                            "Could not record an intent response metric")
                response.background = BackgroundTask(record_after_response)
            return response
    bearer = HTTPBearer(auto_error=False)

    def required_bearer(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    ) -> HTTPAuthorizationCredentials:
        if credentials is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                                detail="Missing or invalid authentication",
                                headers={"WWW-Authenticate": "Bearer"})
        return credentials

    def current_principal(
        credentials: HTTPAuthorizationCredentials = Depends(required_bearer),
    ) -> TrustedPrincipal:
        principal = verifier.verify(credentials.credentials)
        if principal is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                                detail="Invalid authentication",
                                headers={"WWW-Authenticate": "Bearer"})
        return principal

    if apple_accounts is not None:
        if verifier is not apple_accounts.accounts:
            raise ValueError("account exchange and bearer verifier must share one account store")

        @app.post("/v1/auth/apple/challenge", response_model=AppleChallengeReply)
        def issue_apple_challenge(response: Response) -> AppleChallengeReply:
            response.headers["Cache-Control"] = "no-store"
            challenge = apple_accounts.issue_challenge()
            return AppleChallengeReply(challenge_id=challenge.challenge_id,
                                       nonce=challenge.nonce)

        @app.post("/v1/auth/apple/exchange", response_model=AppleSessionReply)
        def exchange_apple_identity(request: AppleExchangeRequest,
                                    response: Response) -> AppleSessionReply:
            response.headers["Cache-Control"] = "no-store"
            try:
                session = apple_accounts.exchange(request.challenge_id,
                                                  request.identity_token)
            except AppleLoginRejected as error:
                raise HTTPException(status_code=401, detail=str(error)) from error
            return AppleSessionReply(
                account_id=session.account_id, bearer_token=session.bearer_token,
                expires_at=datetime.fromtimestamp(session.expires_at, timezone.utc))

        @app.post("/v1/auth/pets/claim", response_model=PetClaimReply)
        def claim_pet_scope(request: PetClaimRequest,
                            principal: TrustedPrincipal = Depends(current_principal)) -> PetClaimReply:
            try:
                claimed = apple_accounts.accounts.claim_pet(
                    principal.account_id, request.pet_id,
                    sync_consent_version=request.sync_consent_version)
            except AccountScopeConflict as error:
                raise HTTPException(status_code=409, detail=str(error)) from error
            return PetClaimReply(claimed=claimed, pet_id=request.pet_id)

        @app.get("/v1/auth/pet", response_model=CloudPetSnapshotReply)
        def read_cloud_pet(response: Response,
                           principal: TrustedPrincipal = Depends(current_principal)) -> CloudPetSnapshotReply:
            response.headers["Cache-Control"] = "no-store"
            if len(principal.pet_ids) != 1:
                raise HTTPException(status_code=404, detail="No active cloud pet")
            pet_id = next(iter(principal.pet_ids))
            identity = events.get_identity(principal.account_id, pet_id)
            if identity is None or identity.sync_consent_version != principal.sync_consent_version:
                raise HTTPException(status_code=404, detail="Cloud pet identity is not ready")
            return CloudPetSnapshotReply(schema_version=1,
                                         sync_consent_version=identity.sync_consent_version,
                                         identity=identity,
                                         persona=events.get_persona(principal.account_id, pet_id))

        if account_deletion is not None:
            @app.delete("/v1/auth/account", response_model=AccountDeletionReply)
            def delete_account(request: AccountDeletionRequest, response: Response,
                               credentials: HTTPAuthorizationCredentials = Depends(required_bearer)) -> AccountDeletionReply:
                response.headers["Cache-Control"] = "no-store"
                token = credentials.credentials
                principal = verifier.verify(token)
                if principal is None:
                    if account_deletion.was_deleted(token):
                        return AccountDeletionReply(deleted=True)
                    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                                        detail="Invalid authentication",
                                        headers={"WWW-Authenticate": "Bearer"})
                return AccountDeletionReply(
                    deleted=account_deletion.delete(principal.account_id, token))

    @app.post("/v1/identities", response_model=WriteResult)
    def receive_identity(identity: IdentitySubmission,
                         principal: TrustedPrincipal = Depends(current_principal)) -> WriteResult:
        if identity.pet_id not in principal.pet_ids or (
            principal.sync_consent_version != identity.sync_consent_version
        ):
            raise HTTPException(status_code=403, detail="Pet or sync consent is not authorized")
        try:
            created = events.save_identity(principal.account_id, identity)
        except EventStoreForbidden as error:
            raise HTTPException(status_code=403, detail=str(error)) from error
        except EventStoreConflict as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        return WriteResult(created=created, object_id=identity.pet_id)

    @app.post("/v1/activities", response_model=WriteResult)
    def receive_activity(event: ActivitySubmission,
                         principal: TrustedPrincipal = Depends(current_principal)) -> WriteResult:
        if event.pet_id not in principal.pet_ids or (
            principal.sync_consent_version != event.consent_version
        ):
            raise HTTPException(status_code=403, detail="Pet or sync consent is not authorized")
        try:
            created, event_id = events.save_activity(principal.account_id, event)
        except EventStoreForbidden as error:
            raise HTTPException(status_code=403, detail=str(error)) from error
        except EventStoreConflict as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        return WriteResult(created=created, object_id=event_id)

    @app.delete("/v1/pets/{pet_id}/activities/{event_id}", response_model=DeleteResult)
    def delete_activity(pet_id: UUID, event_id: UUID,
                        principal: TrustedPrincipal = Depends(current_principal)) -> DeleteResult:
        if pet_id not in principal.pet_ids:
            raise HTTPException(status_code=403, detail="Pet is not authorized")
        try:
            if memories is not None and Path(memories.path).resolve() != Path(events.path).resolve():
                memories.delete_by_source(principal.account_id, pet_id, event_id)
            deleted = events.delete_activity(principal.account_id, pet_id, event_id)
        except EventStoreForbidden as error:
            raise HTTPException(status_code=403, detail=str(error)) from error
        if model_gateway is not None:
            model_gateway.quota.invalidate_pet_cache(principal.account_id, pet_id)
        return DeleteResult(deleted=deleted, pet_id=pet_id)

    @app.put("/v1/pets/{pet_id}/persona", response_model=PersonaWriteResult)
    def save_persona(pet_id: UUID, persona: PersonaSubmission,
                     principal: TrustedPrincipal = Depends(current_principal)) -> PersonaWriteResult:
        if pet_id not in principal.pet_ids or persona.pet_id != pet_id:
            raise HTTPException(status_code=403, detail="Pet is not authorized")
        try:
            changed = events.save_persona(principal.account_id, persona,
                                          sync_consent_version=principal.sync_consent_version)
        except EventStoreForbidden as error:
            raise HTTPException(status_code=403, detail=str(error)) from error
        except EventStoreConflict as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        if changed and model_gateway is not None:
            model_gateway.quota.invalidate_pet_cache(principal.account_id, pet_id)
        return PersonaWriteResult(changed=changed, pet_id=pet_id,
                                  persona_version=persona.persona_version)

    @app.delete("/v1/sync/pets/{pet_id}", response_model=DeleteResult)
    def delete_pet_sync(pet_id: UUID,
                        principal: TrustedPrincipal = Depends(current_principal)) -> DeleteResult:
        if pet_id not in principal.pet_ids and pet_id not in principal.deletable_pet_ids:
            raise HTTPException(status_code=403, detail="Pet is not authorized")
        try:
            if memories is not None and events.owns_pet(principal.account_id, pet_id):
                memories.revoke(principal.account_id, pet_id)
            deleted = events.delete_pet_sync(principal.account_id, pet_id)
            if apple_accounts is not None:
                apple_accounts.accounts.deactivate_pet(principal.account_id, pet_id)
        except EventStoreForbidden as error:
            raise HTTPException(status_code=403, detail=str(error)) from error
        return DeleteResult(deleted=deleted, pet_id=pet_id)

    if memories is not None:
        def require_pet(principal: TrustedPrincipal, pet_id: UUID) -> None:
            if pet_id not in principal.pet_ids or not events.owns_pet(principal.account_id, pet_id):
                raise HTTPException(status_code=403, detail="Pet is not authorized")

        @app.get("/v1/auth/pet/memory-recovery",
                 response_model=CloudMemoryRecoveryReply)
        def read_shared_memories(
            response: Response,
            principal: TrustedPrincipal = Depends(current_principal),
        ) -> CloudMemoryRecoveryReply:
            response.headers["Cache-Control"] = "no-store"
            if len(principal.pet_ids) != 1:
                raise HTTPException(status_code=404, detail="No active cloud pet")
            pet_id = next(iter(principal.pet_ids))
            if not events.owns_pet(principal.account_id, pet_id):
                raise HTTPException(status_code=404, detail="Cloud pet identity is not ready")
            version = memories.active_consent_version(principal.account_id, pet_id)
            if version is None:
                raise HTTPException(status_code=404, detail="Cloud memories are not shared")
            try:
                snippets = memories.list(principal.account_id, pet_id,
                                         cloud_processing_consent=True,
                                         consent_version=version, limit=None)
            except PermissionError as error:
                raise HTTPException(status_code=409, detail=str(error)) from error
            activities = []
            seen_events: set[UUID] = set()
            for snippet in snippets:
                if snippet.source_ref in seen_events:
                    continue
                activity = events.get_activity(principal.account_id, pet_id,
                                               snippet.source_ref)
                if activity is None:
                    raise HTTPException(status_code=409,
                                        detail="Shared memory source changed; retry")
                seen_events.add(snippet.source_ref)
                activities.append(activity)
            if memories.active_consent_version(principal.account_id, pet_id) != version:
                raise HTTPException(status_code=409,
                                    detail="Cloud memory consent changed; retry")
            return CloudMemoryRecoveryReply(schema_version=1, pet_id=pet_id,
                                            consent_version=version,
                                            activities=activities, memories=snippets)

        @app.post("/v1/pets/{pet_id}/memory-consent", response_model=WriteResult)
        def grant_memory_consent(pet_id: UUID, consent: MemoryConsentSubmission,
                                 principal: TrustedPrincipal = Depends(current_principal)) -> WriteResult:
            require_pet(principal, pet_id)
            try:
                created = memories.grant(principal.account_id, pet_id,
                                         consent_version=consent.consent_version)
            except PermissionError as error:
                raise HTTPException(status_code=409, detail=str(error)) from error
            return WriteResult(created=created, object_id=pet_id)

        @app.delete("/v1/pets/{pet_id}/memory-consent", response_model=RevocationResult)
        def revoke_memory_consent(pet_id: UUID,
                                  principal: TrustedPrincipal = Depends(current_principal)) -> RevocationResult:
            require_pet(principal, pet_id)
            deleted = memories.revoke(principal.account_id, pet_id)
            return RevocationResult(deleted_count=deleted, pet_id=pet_id)

        @app.post("/v1/pets/{pet_id}/memories", response_model=WriteResult)
        def save_memory(pet_id: UUID, memory: MemorySubmission,
                        principal: TrustedPrincipal = Depends(current_principal)) -> WriteResult:
            require_pet(principal, pet_id)
            if memory.pet_id != pet_id or not events.has_activity(
                principal.account_id, pet_id, memory.source_ref
            ):
                raise HTTPException(status_code=422, detail="Memory source is not a saved activity")
            snippet = MemorySnippet(memory_id=memory.memory_id, pet_id=pet_id,
                                    source_type=memory.source_type, source_ref=memory.source_ref,
                                    content=memory.content, user_confirmed=True,
                                    consent_version=memory.consent_version)
            try:
                created = memories.save(principal.account_id, snippet,
                                        cloud_processing_consent=True,
                                        consent_version=memory.consent_version)
            except PermissionError as error:
                raise HTTPException(status_code=403, detail=str(error)) from error
            except ValueError as error:
                raise HTTPException(status_code=409, detail=str(error)) from error
            return WriteResult(created=created, object_id=memory.memory_id)

        @app.get("/v1/pets/{pet_id}/memories", response_model=list[MemorySnippet])
        def list_memories(pet_id: UUID, response: Response,
                          consent_version: int = Query(ge=1),
                          principal: TrustedPrincipal = Depends(current_principal)) -> list[MemorySnippet]:
            require_pet(principal, pet_id)
            response.headers["Cache-Control"] = "no-store"
            try:
                return memories.list(principal.account_id, pet_id,
                                     cloud_processing_consent=True,
                                     consent_version=consent_version, limit=None)
            except PermissionError as error:
                raise HTTPException(status_code=403, detail=str(error)) from error

        @app.get("/v1/pets/{pet_id}/memories/export")
        def export_memories(pet_id: UUID, consent_version: int = Query(ge=1),
                            principal: TrustedPrincipal = Depends(current_principal)) -> Response:
            require_pet(principal, pet_id)
            try:
                content = memories.export(principal.account_id, pet_id,
                                          cloud_processing_consent=True,
                                          consent_version=consent_version)
            except PermissionError as error:
                raise HTTPException(status_code=403, detail=str(error)) from error
            return Response(content=content, media_type="application/json",
                            headers={"Cache-Control": "no-store"})

        @app.patch("/v1/pets/{pet_id}/memories/{memory_id}", response_model=UpdateResult)
        def edit_memory(pet_id: UUID, memory_id: UUID, edit: MemoryEdit,
                        principal: TrustedPrincipal = Depends(current_principal)) -> UpdateResult:
            require_pet(principal, pet_id)
            try:
                changed = memories.update(principal.account_id, pet_id, memory_id,
                                          edit.content, cloud_processing_consent=True,
                                          consent_version=edit.consent_version)
            except PermissionError as error:
                raise HTTPException(status_code=403, detail=str(error)) from error
            except ValueError as error:
                raise HTTPException(status_code=422, detail=str(error)) from error
            return UpdateResult(changed=changed, memory_id=memory_id)

        @app.delete("/v1/pets/{pet_id}/memories/{memory_id}", response_model=DeleteResult)
        def delete_memory(pet_id: UUID, memory_id: UUID,
                          principal: TrustedPrincipal = Depends(current_principal)) -> DeleteResult:
            require_pet(principal, pet_id)
            deleted = memories.delete(principal.account_id, pet_id, memory_id)
            return DeleteResult(deleted=deleted, pet_id=pet_id)

        if model_gateway is not None:
            @app.post("/v1/pets/{pet_id}/intent", response_model=PolicyDecision)
            async def evaluate_intent(
                pet_id: UUID, request: IntentRequest,
                http_request: Request,
                principal: TrustedPrincipal = Depends(current_principal),
            ) -> PolicyDecision:
                require_pet(principal, pet_id)
                activity = events.get_activity(principal.account_id, pet_id, request.event_id)
                if activity is None or activity.consent_version != principal.sync_consent_version:
                    raise HTTPException(status_code=404, detail="Activity is not available")
                persona = events.get_persona(principal.account_id, pet_id)
                if persona is None or persona.persona_version != request.persona_version:
                    raise HTTPException(status_code=409, detail="Persona version is not current")
                if activity.ended_at.astimezone(timezone.utc) > datetime.now(timezone.utc):
                    raise HTTPException(status_code=422, detail="Activity has not ended")
                try:
                    snippets = memories.list(
                        principal.account_id, pet_id, cloud_processing_consent=True,
                        consent_version=request.consent_version, limit=3,
                    )
                except PermissionError as error:
                    raise HTTPException(status_code=403, detail=str(error)) from error
                context = LifeContext(
                    pet_id=pet_id, event_id=activity.event_id,
                    event_source=activity.source_type,
                    activity_type=activity.activity_type,
                    duration_minutes=round((activity.ended_at - activity.started_at).total_seconds() / 60),
                    persona_version=request.persona_version,
                    tone_preference=persona.tone_preference,
                    consent_version=request.consent_version,
                    policy_version=request.policy_version,
                    cloud_processing_consent=True, safety_context="normal",
                    mode="activity_recap", memories=snippets,
                )
                decision = await model_gateway.evaluate(
                    context, account_id=principal.account_id)
                http_request.state.intent_principal = principal
                http_request.state.intent_pet_id = pet_id
                http_request.state.intent_decision = decision
                return decision

    return app
