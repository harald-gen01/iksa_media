"""Autorización editorial automática; no representa una decisión humana."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field, model_serializer, model_validator

from produccion.domain.models import Digest, Record, Text, utc_now


class PromotionInput(Record):
    artifact_id: Text
    version: int = Field(ge=1)
    sha256: Digest
    agent_id: Text
    instruction_sha256: Digest | None
    executor: Literal["simulated", "openai", "gemini", "local"]
    model: str | None


class BriefAuthorization(Record):
    """Decisión técnica de política sobre un brief; nunca una aprobación humana."""

    schema_version: Literal[1] = 1
    authorization_id: Text
    project_id: UUID
    workflow_mode: Literal["comercial_automatico"] = "comercial_automatico"
    authority: Literal["commercial_policy"] = "commercial_policy"
    policy_id: Literal["brief-commercial-v1"] = "brief-commercial-v1"
    execution: Literal["simulada", "real"]
    brief_id: Text
    brief_version: int = Field(ge=1)
    brief_sha256: Digest
    controls: list[Text] = Field(min_length=1)
    execution_profile_id: str | None = None
    created_at: datetime = Field(default_factory=utc_now)


class AutomaticPromotion(Record):
    schema_version: Literal[1, 2] = 1
    promotion_id: Text
    project_id: UUID
    workflow_mode: Literal["comercial_automatico"] = "comercial_automatico"
    authority: Literal["commercial_policy"] = "commercial_policy"
    policy_id: Literal["editorial-commercial-v1", "editorial-commercial-v2"] = (
        "editorial-commercial-v1"
    )
    execution: Literal["simulated", "real"] = "simulated"
    editorial_cycle: int = Field(ge=1)
    validator_round: int = Field(ge=1, le=3)
    brief: PromotionInput
    script: PromotionInput
    diagnosis: PromotionInput
    claim_audit: PromotionInput
    production_text_id: Text
    production_text_sha256: Digest
    created_at: datetime = Field(default_factory=utc_now)
    execution_profile_id: str | None = None
    execution_profile_sha256: Digest | None = None
    writer_origin: PromotionInput | None = None

    @model_validator(mode="after")
    def policy_matches_schema(self):
        if self.policy_id != f"editorial-commercial-v{self.schema_version}":
            raise ValueError("Política de promoción incompatible con su esquema.")
        if self.execution == "real" and (
            self.schema_version != 2
            or not self.execution_profile_id
            or not self.execution_profile_sha256
        ):
            raise ValueError("La promoción real requiere perfil y política v2.")
        return self

    @model_serializer(mode="wrap")
    def preserve_legacy(self, handler):
        data = handler(self)
        for field in ("execution_profile_id", "execution_profile_sha256", "writer_origin"):
            if field not in self.model_fields_set:
                data.pop(field, None)
        return data
