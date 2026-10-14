"""Contrato de Music Track Producer: solicitud instrumental y recibo de cada pista."""

from typing import Literal
from uuid import UUID

from pydantic import Field, ValidationError

from produccion.domain.models import Digest, Record, Text
from produccion.domain.music_request import (
    MAX_SECONDS,
    MIN_SECONDS,
    MusicRequest,
    invalid_fields,
)

AGENT = "music_track_producer"
MODEL = "lyria-3.5"
RECEIPT_KIND = "music_track_receipt"
# Lyria respeta la duración solo de forma aproximada: se pide de más para que no falte.
EXTRA_SECONDS = 15
MusicMode = Literal["ninguna", "propia", "lyria"]
INVALID = "solicitud_musical_invalida"


class MusicTrackInput(Record):
    """Lo que el Coordinador Musical entrega: una escena y su solicitud ya validada."""

    scene_id: Text
    seconds: float = Field(gt=0)
    request: MusicRequest


class MusicReceipt(Record):
    contract_version: Literal[2] = 2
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
    request: MusicRequest


def requested_seconds(seconds):
    wanted = round((seconds + EXTRA_SECONDS) / 5) * 5
    return int(min(MAX_SECONDS, max(MIN_SECONDS, wanted)))


def scene_request(guide, seconds):
    """Solicitud validada del bloque `lyria` de la escena, o el código de lo que falta."""
    criteria = guide.get("lyria")
    if not isinstance(criteria, dict):
        return None, f"{INVALID}:lyria"
    try:
        request = MusicRequest.model_validate(
            {**criteria, "length_seconds": requested_seconds(seconds)}
        )
    except ValidationError as error:
        return None, f"{INVALID}:{','.join(invalid_fields(error))}"
    return request, None
