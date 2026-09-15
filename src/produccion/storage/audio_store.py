"""Versiones del manifiesto de audio y referencias en project.json."""

from produccion.domain.audio import AudioManifest
from produccion.domain.layout import contained_path
from produccion.domain.models import TaskRecord
from produccion.domain.production_keys import audio_artifact_id
from produccion.storage.production_files import add_text


class AudioStore:
    def __init__(self, projects):
        self.projects = projects

    def load(self, state) -> AudioManifest:
        if not state.active_audio_id:
            raise ValueError("Primero prepara el manifiesto con audio preflight.")
        artifact = state.artifacts[state.active_audio_id]
        return AudioManifest.model_validate_json(
            contained_path(state.root, artifact.path).read_bytes()
        )

    def save(self, state, manifest: AudioManifest):
        manifest = AudioManifest.model_validate(manifest.model_dump())
        files = {}
        key = f"audio_v{state.revision + 1:06d}"
        add_text(
            state,
            files,
            key,
            f"10_manifiestos/{key}.json",
            "audio_manifest",
            "audio_producer",
            manifest.model_dump_json(indent=2) + "\n",
        )
        state.active_audio_id = key
        if state.production_e_started:
            state.active_audio_quality_id = None
        pending = []
        for item in manifest.batch.items:
            record = manifest.records[item.cut_id]
            artifact_key = audio_artifact_id(state.script_version, item.cut_id)
            if record.status == "complete":
                state.artifacts[artifact_key].status = "produced"
                state.artifacts[artifact_key].sha256 = record.sha256
            else:
                if record.status == "rejected":
                    state.artifacts[artifact_key].status = "pending"
                pending.append(f"Audio: {item.cut_id} — {record.status}")
            item_key = manifest.batch.item_key(item)
            state.tasks[f"audio_{item_key}"] = TaskRecord(
                agent_id="audio_producer",
                status="completed"
                if record.status == "complete"
                else "failed"
                if record.status == "rejected"
                else record.status,
                input_artifacts=[manifest.batch.cuts_id, item.cut_id],
                output_artifacts=[artifact_key] if record.status == "complete" else [],
                request_id=item_key,
                input_sha256=item.text_sha256,
                instruction_sha256=manifest.batch.instruction_sha256,
                executor=manifest.batch.backend,
                model=manifest.batch.voice.model_id if manifest.batch.voice else None,
            )
        state.pending = [p for p in state.pending if not p.startswith("Audio:")] + pending
        return self.projects.save(state, state.revision, generated_files=files)
