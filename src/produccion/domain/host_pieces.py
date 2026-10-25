"""Recibos de las piezas del conductor: la voz y la imagen del intro y del outro."""

from typing import Literal
from uuid import UUID

from pydantic import Field, JsonValue

from produccion.domain.models import Digest, Record, Text
from produccion.domain.youtube_brand import HostVoiceSettings

FOLDER = "08_conductor/generado"
VOICE_AGENT, IMAGE_AGENT = "host_voice_producer", "host_image_producer"
VOICE_KIND, IMAGE_KIND = "host_voice_receipt", "host_image_receipt"
REVIEW_KIND = "host_image_review"
Segment = Literal["intro_001", "outro_001"]


class HostVoiceReceipt(Record):
    contract_version: Literal[1] = 1
    segment_id: Segment
    host_segments_id: Text
    text: Text
    model: Text
    voice: HostVoiceSettings
    path: Text
    sha256: Digest
    duration_seconds: float = Field(gt=0)
    inspection: dict[str, JsonValue]
    attempt_id: UUID


class HostImageReceipt(Record):
    contract_version: Literal[1] = 1
    segment_id: Segment
    host_segments_id: Text
    prompt: Text
    model: Text
    path: Text
    sha256: Digest
    attempt_id: UUID
