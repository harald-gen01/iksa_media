"""Configuración local explícita; separa secretos y selección de modelos."""

import os
from collections.abc import Mapping
from pathlib import Path

from dotenv import dotenv_values
from pydantic import BaseModel, Field, SecretStr

from produccion.provider_config import RoleModel, load_roles

OPENAI_MODEL_FIELDS = {
    "idea_producer": "openai_model_idea_producer",
    "research_producer": "openai_model_research_producer",
    "writer": "openai_model_writer",
    "validator": "openai_model_validator",
    "claim_auditor": "openai_model_claim_auditor",
    "visual_producer": "openai_model_visual_producer",
    "host_segments_writer": "openai_model_host_segments_writer",
    "music_producer": "openai_model_music_producer",
    "packaging_producer": "openai_model_packaging_producer",
    "metadata_producer": "openai_model_metadata_producer",
}
MODEL_SETTING_FIELDS = {
    *OPENAI_MODEL_FIELDS.values(),
    "openai_model_image_generator",
    "elevenlabs_model_id",
    "elevenlabs_model_host",
    "production_review_model",
    "gemini_model_music",
}


def system_root() -> Path:
    """Raíz del checkout usado en la instalación editable local."""
    return Path(__file__).resolve().parents[2]


class Settings(BaseModel):
    role_models: dict[str, RoleModel] = Field(default_factory=dict)
    gemini_api_key: SecretStr | None = None
    channel_name: str | None = None
    openai_api_key: SecretStr | None = None
    openai_model_idea_producer: str | None = None
    openai_model_research_producer: str | None = None
    openai_model_writer: str | None = None
    openai_model_validator: str | None = None
    openai_model_claim_auditor: str | None = None
    openai_model_visual_producer: str | None = None
    openai_model_host_segments_writer: str | None = None
    openai_model_music_producer: str | None = None
    openai_model_packaging_producer: str | None = None
    openai_model_metadata_producer: str | None = None
    openai_model_image_generator: str | None = None
    elevenlabs_api_key: SecretStr | None = None
    elevenlabs_voice_id: str | None = None
    elevenlabs_model_id: str | None = None
    # Modelo de voz del intro y el outro del conductor; la voz es la misma del contenido.
    elevenlabs_model_host: str | None = None
    production_review_model: str | None = None
    gemini_model_music: str | None = None

    @classmethod
    def load(cls, root: Path, environ: Mapping[str, str] | None = None) -> "Settings":
        secrets = dotenv_values(root / ".env", interpolate=False)
        models = dotenv_values(root / ".env_modelos", interpolate=False)
        process = os.environ if environ is None else environ
        return cls(
            # Los modelos se leen solo de .env_modelos; el entorno no los sustituye.
            role_models=load_roles(OPENAI_MODEL_FIELDS, models),
            **{
                field: (
                    (
                        models.get(field.upper())
                        if field in MODEL_SETTING_FIELDS
                        else process.get(field.upper(), secrets.get(field.upper()))
                    )
                    or ""
                ).strip()
                or None
                for field in cls.model_fields
                if field != "role_models"
            }
        )

    def model_for(self, agent_id: str) -> str:
        if agent_id == "production_reviewer":
            if not self.production_review_model:
                raise ValueError("Configura PRODUCTION_REVIEW_MODEL para usar production_reviewer.")
            return self.production_review_model
        if agent_id in self.role_models:
            return self.role_models[agent_id].model
        try:
            field = OPENAI_MODEL_FIELDS[agent_id]
        except KeyError:
            raise ValueError(f"{agent_id}: no tiene modelo OpenAI integrado.") from None
        model = getattr(self, field)
        if not model:
            raise ValueError(f"Configura {field.upper()} para usar {agent_id}.")
        return model

    def provider_for(self, agent_id: str) -> str:
        if agent_id == "production_reviewer":
            return "gemini"
        if agent_id not in OPENAI_MODEL_FIELDS:
            raise ValueError("Rol sin proveedor LLM integrado.")
        return self.role_models[agent_id].provider if agent_id in self.role_models else "openai"
