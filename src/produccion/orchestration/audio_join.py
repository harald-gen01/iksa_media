"""Unión local, recuperable y sin recodificación de los MP3 vigentes."""

import os

from produccion.domain.audio_join import AudioJoinManifest
from produccion.domain.fingerprints import fingerprint
from produccion.domain.layout import contained_path
from produccion.domain.models import ArtifactRecord, TaskRecord
from produccion.domain.production_keys import audio_artifact_id
from produccion.integrations.ffmpeg import FFmpeg
from produccion.storage.audio_store import AudioStore
from produccion.storage.files import atomic_write, file_lock, sync_directory
from produccion.storage.production_files import add_text
from produccion.storage.project_store import ProjectStore


class AudioJoiner:
    def __init__(self, projects=None, *, media=None):
        self.projects = projects or ProjectStore()
        self.media = media or FFmpeg()

    def _sources(self, state):
        manifest = AudioStore(self.projects).load(state)
        if any(record.status != "complete" for record in manifest.records.values()):
            raise ValueError("Todos los cortes de audio deben estar completos antes de unirlos.")
        keys = [
            audio_artifact_id(state.script_version, item.cut_id) for item in manifest.batch.items
        ]
        artifacts = [state.artifacts[key] for key in keys]
        return keys, artifacts

    def _produce(self, state, sources, hashes, input_sha, output_path):
        audio_dir = contained_path(state.root, "04_audio")
        attempt_dir = contained_path(state.root, "10_manifiestos/union_audio")
        attempt_dir.mkdir(exist_ok=True)
        attempt_json = attempt_dir / f"{input_sha}.json"
        staged = attempt_dir / f"{input_sha}.mp3"
        target = contained_path(state.root, output_path)
        if attempt_json.exists():
            result = AudioJoinManifest.model_validate_json(attempt_json.read_bytes())
            if (
                result.input_sha256,
                result.audio_manifest_id,
                result.source_files,
                result.source_sha256,
                result.output_path,
            ) != (input_sha, state.active_audio_id, sources, hashes, output_path):
                raise ValueError("El intento de unión pertenece a otras fuentes.")
        else:
            if target.exists():
                raise ValueError("La narración completa existe sin registro; se conserva intacta.")
            self.media.concat(audio_dir, sources, staged)
            output_sha = self.projects.file_digest(staged)
            result = AudioJoinManifest(
                audio_manifest_id=state.active_audio_id,
                source_files=sources,
                source_sha256=hashes,
                input_sha256=input_sha,
                output_path=output_path,
                output_sha256=output_sha,
                duration_seconds=self.media.duration(staged),
                ffmpeg_version=self.media.version(),
            )
            atomic_write(attempt_json, result.model_dump_json(indent=2).encode())
        source = target if target.exists() else staged
        if self.projects.file_digest(source) != result.output_sha256:
            raise ValueError("La narración unida guardada fue modificada.")
        if source != target:
            os.replace(source, target)
            sync_directory(target.parent)
        return result

    def join(self, root):
        initial = self.projects.load(root)
        with file_lock(contained_path(initial.root, ".execution.lock")):
            state, issues = self.projects.verify(initial.root)
            if issues:
                raise ValueError("Hay archivos producidos ausentes o modificados.")
            source_keys, artifacts = self._sources(state)
            source_paths = [artifact.path for artifact in artifacts]
            hashes = [artifact.sha256 for artifact in artifacts]
            input_sha = fingerprint(
                {"audio": state.active_audio_id, "sources": source_paths, "hashes": hashes}
            )
            key, manifest_key, saved = self._destination(state, input_sha)
            if saved:
                return state, saved
            output_path = f"04_audio/{key}.mp3"
            result = self._produce(state, source_paths, hashes, input_sha, output_path)
            candidate = state.model_copy(deep=True)
            candidate.artifacts[key] = ArtifactRecord(
                path=output_path, kind="audio", status="produced",
                sha256=result.output_sha256, producer="audio_producer"
            )
            files = {}
            add_text(candidate, files, manifest_key, f"10_manifiestos/{manifest_key}.json",
                     "audio_join_manifest", "audio_producer",
                     result.model_dump_json(indent=2) + "\n")
            candidate.tasks[manifest_key] = TaskRecord(
                agent_id="audio_producer", status="completed",
                input_artifacts=[state.active_audio_id, *source_keys],
                output_artifacts=[key, manifest_key], executor="local", input_sha256=input_sha
            )
            saved = self.projects.save(candidate, state.revision, generated_files=files)
            return saved, result

    def _destination(self, state, input_sha):
        base = f"v{state.script_version:03d}"
        for revision in range(1, 1000):
            suffix = "" if revision == 1 else f"_r{revision:03d}"
            key = f"narracion_completa_{base}{suffix}"
            manifest_key = f"union_audio_{base}{suffix}"
            present = key in state.artifacts, manifest_key in state.artifacts
            if not any(present):
                return key, manifest_key, None
            if not all(present):
                raise ValueError("La unión registrada está incompleta; se conserva para revisión.")
            saved = AudioJoinManifest.model_validate_json(
                contained_path(state.root, state.artifacts[manifest_key].path).read_bytes()
            )
            if saved.input_sha256 == input_sha:
                return key, manifest_key, saved
        raise ValueError("Se agotaron las revisiones disponibles de narración completa.")
