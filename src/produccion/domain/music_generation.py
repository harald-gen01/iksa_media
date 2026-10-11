"""Contrato de Music Track Producer: solicitud instrumental y recibo de cada pista."""

from typing import Literal
from uuid import UUID

from pydantic import Field

from produccion.domain.models import Digest, Record, Text

AGENT = "music_track_producer"
MODEL = "lyria-3.5"
RECEIPT_KIND = "music_track_receipt"
# El modelo entrega piezas de un par de minutos; una escena más larga repite su pista.
MIN_SECONDS, MAX_SECONDS = 30, 180
MusicMode = Literal["ninguna", "propia", "lyria"]
FIELDS = (
    ("Atmosphere", "atmosphere"),
    ("Energy", "energy"),
    ("Tempo", "tempo"),
    ("Instrumentation", "instrumentation"),
    ("Intention", "intention"),
    ("Avoid", "avoid"),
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
    return int(min(MAX_SECONDS, max(MIN_SECONDS, round(seconds / 5) * 5)))


def criteria(scene):
    """Campos musicales de la escena, como texto plano y sin los vacíos."""
    values = {}
    for _, key in FIELDS:
        value = scene.get(key)
        text = "; ".join(value) if isinstance(value, list) else str(value or "")
        if text.strip():
            values[key] = text.strip()
    return values


def music_prompt(scene, seconds):
    """Solicitud de una pista instrumental que acompaña una narración."""
    length = requested_seconds(seconds)
    values = criteria(scene)
    lines = [
        "Background music for a documentary voice-over.",
        "Instrumental only: no vocals, no lyrics, no choir, no humming, no spoken words.",
        f"Length: about {length // 60}:{length % 60:02d}.",
        *[f"{label}: {values[key]}" for label, key in FIELDS if key in values],
        "Keep the melody restrained and the dynamics even so it stays under the narrator.",
        "Start gently and end without an abrupt stop.",
    ]
    return "\n".join(lines)
