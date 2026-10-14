"""Esquema exacto de lo que se manda a Lyria: si no cumple, no se manda.

Todo lo que va a Lyria se escribe en inglés. Ninguna de las dos guías oficiales lo
exige, pero sus ejemplos y su vocabulario están en inglés y así no se mezclan
idiomas en una solicitud. Género, ánimo e intensidad solo admiten valores de
`lyria_vocabulary`; los textos libres se rechazan si traen letras propias del
español (detección parcial del idioma, no perfecta).
"""

import re
from typing import Annotated, Literal

from pydantic import AfterValidator, Field

from produccion.domain.lyria_vocabulary import GENRES, INTENSITIES, MOODS
from produccion.domain.models import Record

# El modelo entrega piezas de un par de minutos; una escena más larga repite su pista.
MIN_SECONDS, MAX_SECONDS = 30, 195
SPANISH = re.compile(r"[áéíóúüñÁÉÍÓÚÜÑ¿¡]")
INSTRUMENTAL = "Instrumental only: no vocals, no lyrics, no choir, no humming, no spoken words."


def _english(value):
    if SPANISH.search(value):
        raise ValueError("Lo que va a Lyria se escribe en inglés.")
    return value


def _distinct(values):
    if len(values) != len(set(values)):
        raise ValueError("Los valores no se repiten.")
    return values


English = Annotated[str, Field(min_length=1), AfterValidator(_english)]
Genre = Literal[GENRES]
Mood = Literal[MOODS]
Intensity = Literal[INTENSITIES]


class MusicCriteria(Record):
    """Lo que Music Producer decide por escena para Lyria, en el orden en que manda."""

    genre: Annotated[list[Genre], Field(min_length=1, max_length=2), AfterValidator(_distinct)]
    mood: Annotated[list[Mood], Field(min_length=1, max_length=3), AfterValidator(_distinct)]
    intensity: Intensity
    instrumentation: Annotated[list[English], Field(min_length=1)]
    tempo: English
    style: English
    atmosphere: English
    energy: English
    # Puede ir vacía: lo que la pista no debe tener, además de voz.
    avoid: list[English]

    def lines(self):
        """Género, ánimo con intensidad, instrumentación, tempo y el resto, en ese orden."""
        lines = [
            f"Genre: {', '.join(self.genre)}",
            f"Mood: {', '.join(self.mood)} ({self.intensity} intensity)",
            f"Instrumentation: {', '.join(self.instrumentation)}",
            f"Tempo: {self.tempo}",
            f"Style: {self.style}",
            f"Atmosphere: {self.atmosphere}",
            f"Energy: {self.energy}",
        ]
        return [*lines, f"Avoid: {', '.join(self.avoid)}"] if self.avoid else lines


class MusicRequest(MusicCriteria):
    """Una pista instrumental: el criterio de la escena más su duración."""

    contract_version: Literal[1] = 1
    length_seconds: int = Field(ge=MIN_SECONDS, le=MAX_SECONDS)
    instrumental: Literal[True] = True

    def prompt(self):
        """Plantilla única: el criterio de la escena, instrumental y duración."""
        minutes, seconds = divmod(self.length_seconds, 60)
        return "\n".join([*self.lines(), INSTRUMENTAL, f"Length: about {minutes}:{seconds:02d}."])


def invalid_fields(error):
    """Campos que impidieron armar la solicitud, para reportar qué se debe corregir."""
    return sorted({str(item["loc"][0]) for item in error.errors() if item["loc"]})
