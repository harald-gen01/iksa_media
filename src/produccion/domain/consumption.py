"""Presupuestos discretos y reservas; nunca contienen precios o credenciales."""

from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import Field, model_validator

from produccion.domain.models import Digest, Record, Text, utc_now

Provider = Literal["openai", "gemini", "elevenlabs"]
Resource = Literal[
    "openai_calls", "gemini_calls", "elevenlabs_characters", "images", "music_tracks"
]


class ConsumptionLimits(Record):
    providers: list[Provider] = Field(min_length=1)
    openai_calls: int = Field(ge=0)
    gemini_calls: int = Field(ge=0)
    elevenlabs_characters: int = Field(ge=0)
    images: int = Field(ge=0)
    # Pistas generadas por Music Track Producer; una política que no las declara no las permite.
    music_tracks: int = Field(default=0, ge=0)
    max_attempts_per_work: int = Field(ge=1, le=10)
    max_resource_revisions: int = Field(ge=0, le=10)
    provider_terms_accepted: Literal[True]

    @model_validator(mode="after")
    def unique_providers(self):
        if len(set(self.providers)) != len(self.providers):
            raise ValueError("Los proveedores no deben repetirse.")
        return self


class ConsumptionPolicy(Record):
    project_id: UUID
    version: int = Field(ge=1)
    previous_id: str | None = None
    previous_sha256: Digest | None = None
    limits: ConsumptionLimits
    registered_by: Text
    reason: Text
    registered_at: datetime = Field(default_factory=utc_now)


class ConsumptionAttempt(Record):
    attempt_id: UUID = Field(default_factory=uuid4)
    work_key: Digest
    resource_key: Digest
    agent_id: Text
    provider: Provider
    resource: Resource
    reserved: int = Field(gt=0)
    policy_id: Text
    policy_sha256: Digest
    status: Literal["reserved", "received", "uncertain", "not_sent", "consumed"] = "reserved"
    receipt_id: str | None = None
    resolved_by: str | None = None
    resolution_reason: str | None = None
    created_at: datetime = Field(default_factory=utc_now)


class ConsumptionLedger(Record):
    project_id: UUID
    version: int = Field(default=0, ge=0)
    previous_id: str | None = None
    attempts: list[ConsumptionAttempt] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_attempts(self):
        if len({a.attempt_id for a in self.attempts}) != len(self.attempts):
            raise ValueError("Una reserva no puede duplicarse.")
        return self

    def spent(self, resource):
        return sum(
            a.reserved for a in self.attempts if a.resource == resource and a.status != "not_sent"
        )
