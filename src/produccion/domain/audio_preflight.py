from typing import Literal

from pydantic import Field

from produccion.domain.audio import VoiceConfig
from produccion.domain.models import Digest, Record, Text


class AudioPreflight(Record):
    batch_sha256: Digest
    backend: Literal["simulated", "elevenlabs"]
    voice: VoiceConfig | None
    total_cuts: int
    total_characters: int
    pending_files: list[Text]
    pending_characters: int
    call_files: list[Text] = Field(default_factory=list)
    call_characters: int = 0
    complete_cuts: list[Text]
    unknown_cuts: list[Text]
    recoverable_cuts: list[Text]
    authorized: bool
    blockers: list[Text]
