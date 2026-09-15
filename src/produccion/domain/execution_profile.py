"""Perfil versionado de ejecución sin credenciales."""

from typing import Literal
from uuid import UUID

from pydantic import Field, model_serializer, model_validator

from produccion.domain.models import Digest, Record, Text


class ExecutionRole(Record):
    provider: Literal["openai", "gemini", "elevenlabs", "local", "simulated"]
    model: str | None
    instruction_sha256: Digest


class ExecutionProfile(Record):
    project_id: UUID
    version: int = Field(ge=1)
    execution: Literal["real", "simulated"]
    roles: dict[str, ExecutionRole]
    previous_id: str | None = None
    revised_by: Text
    reason: Text
    transport_policy: Literal["gemini-generate-content-v1"] = "gemini-generate-content-v1"
    image_model: str | None = None

    @model_serializer(mode="wrap")
    def legacy_image_model(self, handler):
        value = handler(self)
        if "image_model" not in self.model_fields_set:
            value.pop("image_model", None)
        return value

    @model_validator(mode="after")
    def consistent_execution(self):
        if not self.roles:
            raise ValueError("El perfil requiere roles.")
        for role in self.roles.values():
            if role.provider == "local":
                continue
            if (role.provider == "simulated") != (self.execution == "simulated"):
                raise ValueError("Un perfil no mezcla simulación y proveedores reales.")
            if role.provider in ("openai", "gemini") and not role.model:
                raise ValueError("Un rol LLM real requiere modelo.")
        return self


def build_profile(
    state, registry, settings, *, simulated=False, actor="configuracion", reason="Inicial"
):
    from produccion.config import OPENAI_MODEL_FIELDS

    roles = {}
    for role, spec in registry.specs.items():
        provider, model = "local", None
        if role == "production_reviewer" and state.workflow_mode == "comercial_automatico":
            provider = "simulated" if simulated else "gemini"
            model = None if simulated else settings.model_for(role)
        elif role in OPENAI_MODEL_FIELDS:
            provider = "simulated" if simulated else settings.provider_for(role)
            model = None if simulated else settings.model_for(role)
            if provider == "gemini" and role not in ("validator", "claim_auditor"):
                raise ValueError("Gemini solo integra Validator y Claim Auditor en B.")
        elif role == "audio_producer":
            provider = "simulated" if simulated else "elevenlabs"
            model = None if simulated else settings.elevenlabs_model_id
        roles[role] = ExecutionRole(
            provider=provider, model=model, instruction_sha256=registry.instruction_hash(role)
        )
    if not simulated and state.workflow_mode == "comercial_automatico":
        expected = {"writer": "openai", "validator": "gemini", "claim_auditor": "gemini"}
        if any(roles[role].provider != provider for role, provider in expected.items()):
            raise ValueError("El perfil comercial exige Writer OpenAI y revisores Gemini.")
    return ExecutionProfile(
        project_id=state.project_id,
        version=1,
        execution="simulated" if simulated else "real",
        roles=roles,
        revised_by=actor,
        reason=reason,
        **(
            {"image_model": settings.openai_model_image_generator}
            if settings.openai_model_image_generator
            else {}
        ),
    )
