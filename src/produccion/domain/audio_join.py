"""Contrato de la narración continua derivada de cortes ya verificados."""

from typing import Literal

from pydantic import Field

from produccion.domain.models import Digest, Record, Text


class AudioJoinManifest(Record):
    contract_version: Literal[1] = 1
    audio_manifest_id: Text
    source_files: list[Text] = Field(min_length=1, max_length=999)
    source_sha256: list[Digest] = Field(min_length=1, max_length=999)
    input_sha256: Digest
    output_path: Text
    output_sha256: Digest
    duration_seconds: float = Field(gt=0)
    ffmpeg_version: Text
    mode: Literal["stream_copy"] = "stream_copy"
