"""Carpeta de una plataforma: reglas para agentes, formato comprobable y límites."""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from produccion.config import system_root
from produccion.domain.consumption import ConsumptionLimits
from produccion.domain.models import Record, Text

PLATFORM_ID = re.compile(r"^[a-z][a-z0-9_]{1,30}$")
FILES = ("reglas.md", "formato.json", "limites.json")


class SourceLabel(Record):
    # Debajo de la cifra: la zona inferior de los Reels la tapan perfil, post y botones.
    position: Literal["below_figure"]
    gap_px: int = Field(ge=0, le=200)
    height_px: int = Field(ge=12, le=120)
    opacity: float = Field(gt=0, le=1)


class CoverFormat(Record):
    # Dentro del cuadrado central: Meta recorta la portada 1:1 al compartirla al feed.
    text_zone_px: tuple[int, int]
    max_lines: int = Field(ge=1, le=5)
    max_words: int = Field(ge=1, le=10)
    highlight_rgb: tuple[int, int, int]


class ShortFormat(Record):
    schema_version: Literal[1] = 1
    platform_id: Text
    width: int = Field(ge=360, le=4096)
    height: int = Field(ge=360, le=4096)
    max_shorts: int = Field(ge=1, le=10)
    # Rondas guionista → revisor, como el límite de rondas Writer → Validator.
    review_rounds: int = Field(ge=1, le=5)
    # Solo topes: un short corto se entrega así; nunca se rellena.
    max_words: int = Field(ge=1)
    max_seconds: float = Field(gt=0)
    blocks: list[Text] = Field(min_length=1)
    # Bloques que dicen un dato duro con respaldo; los de figure_blocks además van en pantalla.
    fact_blocks: list[Text]
    # Llevan dato propio solo si la investigación lo tiene; si no, ninguna cifra.
    optional_fact_blocks: list[Text] = Field(default_factory=list)
    figure_blocks: list[Text]
    money_currency: Literal["USD"]
    hook_pause_seconds: float = Field(ge=0, le=5)
    # Portada de marca al arranque, dentro del aire inicial; la voz entra al terminarlo.
    intro_seconds: float = Field(ge=0, le=5)
    lead_in_seconds: float = Field(ge=0, le=5)
    tail_seconds: float = Field(ge=0, le=5)
    # Distancia de la música bajo la voz; en el teléfono pide menos que en YouTube.
    music_below_voice_lu: float = Field(ge=0, le=40)
    # Subida de la música al entrar (0: entra directa); el logo suena con la portada.
    music_fade_in_seconds: float = Field(ge=0, le=5)
    intro_sound_below_voice_lu: float = Field(ge=0, le=40)
    # Todo es estático: cada cambio de imagen se difumina durante este tiempo.
    dissolve_seconds: float = Field(gt=0, le=2)
    # Franjas verticales libres: arriba la cifra; abajo gráficas, tarjetas y evidencia.
    figure_band_px: tuple[int, int]
    content_zone_px: tuple[int, int]
    # Medida exacta que se pide al generar escenas verticales.
    image_size: str = Field(pattern=r"^[0-9]{3,4}x[0-9]{3,4}$")
    fixed_hashtags: int = Field(ge=0, le=10)
    variable_hashtags: int = Field(ge=0, le=10)
    forbidden_phrases: list[Text] = Field(default_factory=list)
    source_label: SourceLabel
    cover: CoverFormat

    @model_validator(mode="after")
    def coherent(self):
        if len(set(self.blocks)) != len(self.blocks):
            raise ValueError("Los bloques del formato no deben repetirse.")
        facts, optional = set(self.fact_blocks), set(self.optional_fact_blocks)
        if (
            not set(self.figure_blocks) <= facts
            or facts & optional
            or not (facts | optional) <= set(self.blocks)
        ):
            raise ValueError("Las cifras solo pueden ir en bloques de datos declarados.")
        if self.intro_seconds > self.lead_in_seconds:
            raise ValueError("La portada no puede quedar encima de la voz.")
        return self


@dataclass(frozen=True)
class Platform:
    platform_id: str
    format: ShortFormat
    rules: str
    limits: ConsumptionLimits
    sha256: dict[str, str]


def load_platform(platform_id: str, root: Path | None = None) -> Platform:
    if not PLATFORM_ID.fullmatch(platform_id):
        raise ValueError("El nombre de la plataforma solo admite minúsculas, números y _.")
    folder = (root or system_root()) / "ramas" / platform_id
    missing = [name for name in FILES if not (folder / name).is_file()]
    if missing:
        raise ValueError(f"Faltan en ramas/{platform_id}/: {', '.join(missing)}.")
    raw = {name: (folder / name).read_bytes() for name in FILES}
    format_ = ShortFormat.model_validate_json(raw["formato.json"])
    if format_.platform_id != platform_id:
        raise ValueError("formato.json declara otra plataforma.")
    rules = raw["reglas.md"].decode("utf-8").strip()
    if not rules:
        raise ValueError(f"ramas/{platform_id}/reglas.md está vacío.")
    return Platform(
        platform_id=platform_id,
        format=format_,
        rules=rules,
        limits=ConsumptionLimits.model_validate_json(raw["limites.json"]),
        sha256={name: hashlib.sha256(data).hexdigest() for name, data in raw.items()},
    )
