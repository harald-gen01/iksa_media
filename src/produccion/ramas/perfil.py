"""Perfil de una rama por canal: voz, hashtags y marca, junto al perfil del canal."""

import hashlib
import re
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator

from produccion.domain.layout import absolute_root
from produccion.domain.models import Record, Text
from produccion.ramas.plataforma import Platform

HASHTAG = re.compile(r"^#\w+$")


class BranchVoiceSettings(Record):
    """Solo los ajustes que el modelo de voz reconoce; el modelo vive en .env_modelos_<id>."""

    provider: Literal["elevenlabs"] = "elevenlabs"
    voice_id: Text
    stability: float = Field(ge=0, le=1)
    similarity_boost: float = Field(ge=0, le=1)
    language_code: str = Field(pattern=r"^[a-z]{2}$")
    output_format: Literal["mp3_44100_192"]


class BranchProfile(Record):
    schema_version: Literal[1] = 1
    channel_id: UUID
    platform_id: Text
    version: int = Field(ge=1)
    fixed_hashtags: list[str]
    voice: BranchVoiceSettings
    # El modelo de voz no ajusta la velocidad: el armado la acelera sin cambiar el tono.
    # 1.0 es la voz tal cual; así abren también las ramas creadas antes de este campo.
    voice_tempo: float = Field(default=1.0, ge=1.0, le=1.5)
    # Fondo de gráficas y tarjetas, portada y logo sonoro del arranque; viven fuera del
    # motor y de los videos.
    data_background: Text
    intro_card: Text
    intro_sound: Text

    @field_validator("data_background", "intro_card", "intro_sound")
    @classmethod
    def absolute_brand(cls, value: str) -> str:
        if not Path(value).is_absolute():
            raise ValueError("Los archivos de marca se declaran con ruta absoluta.")
        return value

    @field_validator("fixed_hashtags")
    @classmethod
    def valid_hashtags(cls, value: list[str]) -> list[str]:
        if any(not HASHTAG.fullmatch(tag) for tag in value):
            raise ValueError("Cada hashtag fijo empieza con # y no lleva espacios.")
        if len({tag.casefold() for tag in value}) != len(value):
            raise ValueError("Los hashtags fijos no deben repetirse.")
        return value


def profile_path(channel_profile: Path, platform_id: str) -> Path:
    """`canal.json` → `canal.<plataforma>.json`, en la misma carpeta."""
    return absolute_root(channel_profile).with_suffix(f".{platform_id}.json")


def load_branch_profile(
    channel_profile: Path, platform: Platform, channel_id: UUID
) -> tuple[BranchProfile, str]:
    path = profile_path(channel_profile, platform.platform_id)
    if not path.is_file():
        raise ValueError(f"Falta {path.name} junto al perfil del canal.")
    data = path.read_bytes()
    profile = BranchProfile.model_validate_json(data)
    if profile.channel_id != channel_id:
        raise ValueError("El perfil de la rama pertenece a otro canal.")
    if profile.platform_id != platform.platform_id:
        raise ValueError("El perfil de la rama declara otra plataforma.")
    if len(profile.fixed_hashtags) != platform.format.fixed_hashtags:
        raise ValueError(
            f"La plataforma pide {platform.format.fixed_hashtags} hashtags fijos en el perfil."
        )
    return profile, hashlib.sha256(data).hexdigest()
