"""Conservar respuestas recibidas para publicarlas sin repetir la llamada externa."""

import os
from typing import Literal

from pydantic import Field

from produccion.domain.layout import contained_path
from produccion.domain.models import ArtifactRecord, Digest, Record
from produccion.domain.production_keys import audio_artifact_id
from produccion.storage.files import atomic_write, sync_directory
from produccion.storage.project_store import digest


class AudioAttempt(Record):
    item_key: Digest
    number: int = Field(ge=1)
    status: Literal["started", "result_ready"]
    sha256: Digest | None = None
    duration_seconds: float | None = Field(default=None, gt=0)


class AudioAttempts:
    def path(self, state, batch, item, number, suffix="json"):
        return contained_path(
            state.root,
            f"10_manifiestos/sintesis/{batch.item_key(item)}.{number:04d}.{suffix}",
        )

    def load(self, state, manifest, item):
        number = manifest.records[item.cut_id].attempts
        path = self.path(state, manifest.batch, item, number)
        if not number or not path.exists():
            return None
        attempt = AudioAttempt.model_validate_json(path.read_bytes())
        if (attempt.item_key, attempt.number) != (manifest.batch.item_key(item), number):
            raise ValueError("Intento de síntesis ajeno al corte o lote.")
        return attempt

    def start(self, state, manifest, item):
        attempt = AudioAttempt(
            item_key=manifest.batch.item_key(item),
            number=manifest.records[item.cut_id].attempts,
            status="started",
        )
        path = self.path(state, manifest.batch, item, attempt.number)
        path.parent.mkdir(exist_ok=True)
        if path.exists():
            raise ValueError("Ya existe este intento; no se repite ni sobrescribe.")
        atomic_write(path, attempt.model_dump_json().encode())
        return attempt

    def received(self, state, manifest, item, attempt, audio):
        if not audio.data:
            raise ValueError("El sintetizador entregó una respuesta vacía.")
        staged = self.path(state, manifest.batch, item, attempt.number, "mp3")
        atomic_write(staged, audio.data)
        attempt.status = "result_ready"
        attempt.sha256 = digest(audio.data)
        attempt.duration_seconds = audio.duration_seconds
        atomic_write(
            self.path(state, manifest.batch, item, attempt.number),
            attempt.model_dump_json().encode(),
        )

    def response(self, state, manifest, item, attempt):
        target = contained_path(state.root, item.path)
        staged = self.path(state, manifest.batch, item, attempt.number, "mp3")
        path = staged if staged.exists() else target
        if not path.is_file() or digest(path.read_bytes()) != attempt.sha256:
            raise ValueError("La respuesta de audio guardada falta o cambió; requiere revisión.")
        return path

    def publish(self, state, manifest, item, attempt):
        source = self.response(state, manifest, item, attempt)
        target = contained_path(state.root, item.path)
        if source != target:
            if getattr(state, "production_e_started", False):
                if target.exists() and digest(target.read_bytes()) not in {
                    attempt.sha256,
                    state.artifacts[audio_artifact_id(state.script_version, item.cut_id)].sha256,
                }:
                    raise ValueError("El audio de destino cambió; se conserva para revisión.")
                key = f"respuesta_audio_{attempt.item_key}_{attempt.number:04d}"
                state.artifacts[key] = ArtifactRecord(
                    path=str(source.relative_to(state.root)),
                    kind="audio_response",
                    status="approved",
                    sha256=attempt.sha256,
                    producer="audio_producer",
                )
                atomic_write(target, source.read_bytes())
            else:
                os.replace(source, target)
            sync_directory(target.parent)
            sync_directory(source.parent)
        record = manifest.records[item.cut_id]
        record.status = "complete"
        record.sha256 = attempt.sha256
        record.duration_seconds = attempt.duration_seconds
