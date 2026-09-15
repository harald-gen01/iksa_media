"""Selección no secreta de proveedor y modelo por especialista."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class RoleModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    provider: Literal["openai", "gemini"]
    model: str = Field(min_length=1)


def load_roles(roles, models, process):
    selected = {}
    for role in roles:
        provider_key, model_key = f"PROVIDER_{role.upper()}", f"MODEL_{role.upper()}"
        provider = process.get(provider_key, models.get(provider_key))
        model = process.get(model_key, models.get(model_key))
        if provider is None and model is None:
            continue
        provider, model = (provider or "").strip(), (model or "").strip()
        if provider not in ("openai", "gemini") or not model:
            raise ValueError(f"Configura {provider_key} y {model_key} válidos.")
        selected[role] = RoleModel(provider=provider, model=model)
    return selected
