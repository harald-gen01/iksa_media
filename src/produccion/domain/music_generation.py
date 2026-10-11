"""Contrato de Music Track Producer: solicitud instrumental y recibo de cada pista."""

from typing import Literal
from uuid import UUID

from pydantic import Field

from produccion.domain.models import Digest, Record, Text

AGENT = "music_track_producer"
MODEL = "lyria-3.5"
RECEIPT_KIND = "music_track_receipt"
# El modelo entrega piezas de un par de minutos; una escena más larga repite su pista.
MIN_SECONDS, MAX_SECONDS = 30, 195
# Lyria respeta la duración solo de forma aproximada: se pide de más para que no falte.
EXTRA_SECONDS = 15
MusicMode = Literal["ninguna", "propia", "lyria"]
# Prefijos con que la guía declara género y ánimo dentro de sus filtros de búsqueda.
GENRE, MOOD = "género:", "estado de ánimo:"
ENGLISH = (
    (" o ", " or "),
    (" y ", " and "),
    ("con baja intensidad", "low intensity"),
    ("con intensidad moderada", "moderate intensity"),
    ("con alta intensidad", "high intensity"),
)


class MusicTrackInput(Record):
    scene_id: Text
    seconds: float = Field(gt=0)
    prompt: Text


class MusicReceipt(Record):
    contract_version: Literal[1] = 1
    agent_id: Literal["music_track_producer"] = AGENT
    scene_id: Text
    guide_id: Text
    model: Text
    prompt: Text
    scene_seconds: float = Field(gt=0)
    duration_seconds: float = Field(gt=0)
    path: Text
    sha256: Digest
    attempt_id: UUID
    criteria: dict[str, str]


def requested_seconds(seconds):
    wanted = round((seconds + EXTRA_SECONDS) / 5) * 5
    return int(min(MAX_SECONDS, max(MIN_SECONDS, wanted)))


def _filter(scene, prefix):
    """Valor que la guía declaró con ese prefijo, pasado a los conectores del inglés."""
    for item in scene.get("filters") or []:
        if str(item).strip().lower().startswith(prefix):
            value = str(item).split(":", 1)[1].strip()
            for spanish, english in ENGLISH:
                value = value.replace(spanish, english)
            return value
    return ""


def _joined(value):
    return "; ".join(value) if isinstance(value, list) else str(value or "").strip()


def criteria(scene):
    """Criterio musical de la escena, en el orden en que manda sobre la pista."""
    values = {
        "mood": _filter(scene, MOOD),
        "genre": _filter(scene, GENRE),
        "style": ", ".join(scene.get("search_terms") or []),
        "tempo": _joined(scene.get("tempo")),
        "instrumentation": _joined(scene.get("instrumentation")),
        "atmosphere": _joined(scene.get("atmosphere")),
        "energy": _joined(scene.get("energy")),
        "avoid": _joined(scene.get("avoid")),
    }
    return {key: value for key, value in values.items() if value}


def music_prompt(scene, seconds):
    """Solicitud instrumental: el ánimo y el género que pide la escena van primero."""
    length = requested_seconds(seconds)
    values = criteria(scene)
    labels = (
        ("Mood", "mood"),
        ("Genre", "genre"),
        ("Style", "style"),
        ("Tempo", "tempo"),
        ("Instrumentation", "instrumentation"),
        ("Atmosphere", "atmosphere"),
        ("Energy", "energy"),
        ("Avoid", "avoid"),
    )
    lead = " ".join(values[key] for key in ("mood", "genre") if key in values)
    lines = [
        f"{lead} instrumental track for a documentary." if lead else "Instrumental track.",
        *[f"{label}: {values[key]}" for label, key in labels if key in values],
        "Instrumental only: no vocals, no lyrics, no choir, no humming, no spoken words.",
        f"Length: about {length // 60}:{length % 60:02d}.",
    ]
    return "\n".join(lines)
