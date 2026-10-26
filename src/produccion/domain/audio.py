"""Contratos de síntesis y registro por lote."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field, model_validator

from produccion.domain.cuts import LiteralText
from produccion.domain.fingerprints import content_hash, fingerprint
from produccion.domain.models import Digest, Record, Text, utc_now


class VoiceConfig(Record):
    voice_id: Text
    model_id: Text
    output_format: Literal["mp3_44100_192"] = "mp3_44100_192"
    stability: float = Field(default=0.30, ge=0, le=1)
    similarity_boost: float = Field(default=0.75, ge=0, le=1)
    style: float = Field(default=0.04, ge=0, le=1)
    use_speaker_boost: bool = True
    speed: float = Field(default=1.0, ge=0.7, le=1.2)
    # Con el idioma, ElevenLabs lee las cifras con las reglas del español («ciento cuatro»).
    language_code: str = Field(default="es", pattern=r"^[a-z]{2}$")

    def voice_settings(self) -> dict:
        return self.model_dump(exclude={"voice_id", "model_id", "output_format", "language_code"})


class AudioItem(LiteralText):
    cut_id: str = Field(pattern=r"^corte_[0-9]{3}$")
    text: Text
    text_sha256: Digest
    path: Text

    @model_validator(mode="after")
    def valid_input(self):
        if (
            not self.text.strip()
            or content_hash(self.text) != self.text_sha256
            or not self.path.startswith("04_audio/")
            or not self.path.endswith(f"{self.cut_id}.mp3")
        ):
            raise ValueError("Entrada de audio inválida.")
        return self


class AudioBatch(Record):
    contract_version: Literal[2, 3] = 2
    project_id: UUID
    cuts_id: Text
    cuts_sha256: Digest
    instruction_sha256: Digest
    backend: Literal["simulated", "elevenlabs"]
    voice: VoiceConfig | None
    items: list[AudioItem] = Field(min_length=1, max_length=999)

    @model_validator(mode="after")
    def sequence(self):
        if [i.cut_id for i in self.items] != [
            f"corte_{n:03d}" for n in range(1, len(self.items) + 1)
        ]:
            raise ValueError("El lote requiere todos los cortes en orden continuo.")
        version = self.cuts_id.removeprefix("cortes_v")
        expected = [
            (
                f"04_audio/{item.cut_id}.mp3"
                if self.contract_version == 2
                else f"04_audio/v{version}_{item.cut_id}.mp3"
            )
            for item in self.items
        ]
        if [item.path for item in self.items] != expected:
            raise ValueError("Las rutas de audio no corresponden al guion vigente.")
        return self

    def item_key(self, item: AudioItem) -> str:
        return fingerprint({"batch": fingerprint(self), "item": item.model_dump()})


class AudioRecord(Record):
    status: Literal["pending", "complete", "UNKNOWN_EXTERNAL_RESULT", "rejected"] = "pending"
    attempts: int = Field(default=0, ge=0)
    sha256: Digest | None = None
    duration_seconds: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def complete_has_output(self):
        if self.status == "complete" and self.sha256 is None:
            raise ValueError("Audio completo requiere hash del archivo recibido.")
        return self


class ConsumptionApproval(Record):
    batch_sha256: Digest
    # Clave de trabajo -> número de intento autorizado, no autorización ilimitada.
    attempts: dict[str, int]
    characters: int = Field(ge=1)
    approved_by: Text
    approved_at: datetime = Field(default_factory=utc_now)


class AudioManifest(Record):
    batch: AudioBatch
    records: dict[str, AudioRecord]
    approvals: list[ConsumptionApproval] = Field(default_factory=list)

    @model_validator(mode="after")
    def coverage(self):
        if set(self.records) != {i.cut_id for i in self.batch.items}:
            raise ValueError("El manifiesto de audio debe cubrir todos los cortes.")
        if any(a.batch_sha256 != fingerprint(self.batch) for a in self.approvals):
            raise ValueError("Autorización de otro lote.")
        return self
