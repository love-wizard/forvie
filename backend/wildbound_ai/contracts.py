from __future__ import annotations

from enum import Enum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MemorySource(str, Enum):
    verified_activity = "verified_activity"
    user_report = "user_report"
    fictional_event = "fictional_event"


class MemorySnippet(StrictModel):
    memory_id: UUID
    pet_id: UUID
    source_type: MemorySource
    source_ref: UUID | None = None
    content: str = Field(min_length=1, max_length=160)
    user_confirmed: bool
    consent_version: int = Field(ge=0)


class LifeContext(StrictModel):
    pet_id: UUID
    event_id: UUID
    event_source: Literal["verified_activity", "user_report"]
    activity_type: Literal["walk", "run", "hike"]
    duration_minutes: int = Field(ge=15, le=1440)
    persona_version: int = Field(ge=1)
    tone_preference: Literal["quiet", "curious", "warm"] = "quiet"
    consent_version: int = Field(ge=0)
    policy_version: int = Field(ge=1)
    cloud_processing_consent: bool
    safety_context: Literal["normal", "cycling", "climbing", "technical_descent"]
    mode: Literal["activity_recap"]
    memories: list[MemorySnippet] = Field(default_factory=list, max_length=3)

    @model_validator(mode="after")
    def check_memory_scope(self) -> LifeContext:
        if self.memories and not self.cloud_processing_consent:
            raise ValueError("memory content requires cloud processing consent")
        if any(memory.pet_id != self.pet_id for memory in self.memories):
            raise ValueError("memory belongs to another pet")
        if any(not memory.user_confirmed for memory in self.memories):
            raise ValueError("unconfirmed memory is not model context")
        if any(memory.consent_version != self.consent_version for memory in self.memories):
            raise ValueError("memory consent version mismatch")
        if len({memory.memory_id for memory in self.memories}) != len(self.memories):
            raise ValueError("duplicate memory reference")
        return self


class IntentCandidate(StrictModel):
    schema_version: Literal[1]
    persona_version: int = Field(ge=1)
    event_id: UUID
    intent: Literal["recap", "remember", "silent"]
    memory_ref: UUID | None = None
    tone: Literal["curious", "warm", "quiet"]
    confidence: float = Field(ge=0, le=1)


class PolicyDecision(StrictModel):
    policy_version: int
    decision: Literal["deliver", "fallback", "silent"]
    reason_code: str
    intent: Literal["recap", "remember"] | None = None
    memory_ref: UUID | None = None
    tone: Literal["curious", "warm", "quiet"] | None = None
