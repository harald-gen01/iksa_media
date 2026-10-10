"""Entradas y comprobaciones deterministas para los cuatro especialistas del Hito 7."""

import hashlib
import json

from produccion.domain.hito7 import (
    HostOutput,
    MetadataInput,
    MetadataOutput,
    MusicOutput,
    PackagingInput,
    PackagingOutput,
    ProductionInput,
)
from produccion.orchestration.audio_inputs import AudioInputs
from produccion.orchestration.departments import read_input

ROLES = (
    "host_segments_writer",
    "music_producer",
    "packaging_producer",
    "metadata_producer",
)

ACTIVE = {
    "host_segments_writer": "active_host_segments_id",
    "music_producer": "active_music_id",
    "packaging_producer": "active_packaging_id",
    "metadata_producer": "active_metadata_id",
}


class Hito7Coordinator:
    def __init__(self, registry, store):
        self.registry = registry
        self.store = store
        self.inputs = AudioInputs(registry, store)

    def base(self, state):
        self.inputs.cuts(state)
        return dict(
            script=read_input(state, state.active_script_id, approved=True),
            brief=read_input(state, state.active_brief_id, approved=True),
            cuts=read_input(state, state.active_cuts_id),
        )

    def payload(self, state, role):
        data = self.base(state)
        from produccion.orchestration.production_feedback import feedback

        data.update(feedback(state, role))
        if role == "packaging_producer":
            data.update(
                visual_plan=read_input(state, state.active_visual_plan_id)
                if state.active_visual_plan_id
                else None,
                visual_assets=read_input(state, state.active_visual_assets_id)
                if state.active_visual_assets_id
                else None,
            )
            return PackagingInput(**data).model_dump(mode="json")
        if role == "metadata_producer":
            data["packaging"] = read_input(state, state.active_packaging_id)
            return MetadataInput(**data).model_dump(mode="json")
        if role in ("host_segments_writer", "music_producer"):
            return ProductionInput(**data).model_dump(mode="json")
        raise ValueError("Especialista ajeno al Hito 7.")

    def requires_revision(self, state, role):
        active = getattr(state, ACTIVE[role])
        task = next(
            (item for item in state.tasks.values() if active in item.output_artifacts),
            None,
        )
        if task is not None and task.executor == "local":
            # Una revisión local es una decisión del usuario; el especialista no la sobrescribe.
            return False
        payload = json.dumps(
            self.payload(state, role), ensure_ascii=False, sort_keys=True, separators=(",", ":")
        )
        expected_input = hashlib.sha256(payload.encode()).hexdigest()
        return task is None or (
            task.instruction_sha256 != self.registry.instruction_hash(role)
            or task.input_sha256 != expected_input
        )

    def validate(self, state, role, raw):
        if role == "host_segments_writer":
            output = HostOutput.model_validate(raw)
            known = set(state.cut_ids)
            for segment in output.camera_segments:
                if len(segment.linked_cut_ids) != len(set(segment.linked_cut_ids)):
                    raise ValueError("Una aparición no puede repetir cortes.")
                if not set(segment.linked_cut_ids).issubset(known):
                    raise ValueError("Una aparición menciona cortes inexistentes.")
            return output
        if role == "music_producer":
            output = MusicOutput.model_validate(raw)
            ordered = [cut for scene in output.scenes for cut in scene.cut_ids]
            if ordered != state.cut_ids:
                raise ValueError("Las escenas deben cubrir una vez todos los cortes y en orden.")
            return output
        if role == "packaging_producer":
            return PackagingOutput.model_validate(raw)
        if role == "metadata_producer":
            output = MetadataOutput.model_validate(raw)
            if output.chapters:
                raise ValueError(
                    "Sin tiempos finales aportados, los capítulos deben quedar vacíos."
                )
            return output
        raise ValueError("Especialista ajeno al Hito 7.")
