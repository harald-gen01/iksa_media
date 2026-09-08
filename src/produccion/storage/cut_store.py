"""Guardar juntos el manifiesto de cortes y sus textos, sin sobrescribirlos."""

from produccion.domain.cuts import CutManifest
from produccion.domain.models import ArtifactRecord, TaskRecord
from produccion.domain.production_keys import audio_artifact_id, audio_path, cut_artifact_id
from produccion.storage.production_files import add_text


class CutStore:
    def __init__(self, projects):
        self.projects = projects

    def save(self, state, manifest: CutManifest):
        manifest = CutManifest.model_validate(manifest.model_dump())
        files = {}
        key = f"cortes_v{state.script_version:03d}"
        add_text(
            state,
            files,
            key,
            f"10_manifiestos/{key}.json",
            "cuts",
            "script_cutter",
            manifest.model_dump_json(indent=2) + "\n",
        )
        state.active_cuts_id = key
        state.cut_ids = [c.cut_id for c in manifest.cuts]
        for cut in manifest.cuts:
            cut_key = cut_artifact_id(state.script_version, cut.cut_id)
            add_text(state, files, cut_key, cut.path, "cut_text", "script_cutter", cut.text)
            state.artifacts[audio_artifact_id(state.script_version, cut.cut_id)] = ArtifactRecord(
                path=audio_path(state.script_version, cut.cut_id),
                kind="audio",
                producer="audio_producer",
            )
        state.tasks[key] = TaskRecord(
            agent_id="script_cutter",
            status="completed",
            input_artifacts=[manifest.source_id],
            output_artifacts=[
                key,
                *[cut_artifact_id(state.script_version, cut_id) for cut_id in state.cut_ids],
            ],
            executor="local",
            input_sha256=manifest.input_sha256,
            instruction_sha256=manifest.instruction_sha256,
        )
        state.pending.append("Audio: READY_FOR_SYNTHESIS; preparar lote y configuración de voz.")
        return self.projects.save(state, state.revision, generated_files=files)
