"""Entradas y comprobaciones deterministas para los cuatro especialistas del Hito 7."""

import hashlib
import json
import re

from produccion.domain.hito7 import (
    HostOutput,
    MetadataInput,
    MetadataOutput,
    PackagingInput,
    PackagingOutput,
    ProductionInput,
)
from produccion.domain.output_rejection import OutputRejected, raise_first
from produccion.orchestration.audio_inputs import AudioInputs
from produccion.orchestration.departments import read_input
from produccion.orchestration.music_guide import MusicGuideCoordination

# Manual de estilo del conductor: bloques de máximo 55 palabras y cierres fijos.
MAX_WORDS = 55
CLOSINGS = {
    "intro": re.compile(r"Acompáñame[.!]?$"),
    "outro": re.compile(r"Seguimos[.!]?$"),
}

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
        if role == "music_producer":
            # El encargo de la guía pertenece al Coordinador Musical.
            return MusicGuideCoordination(self.registry, self.store).payload(state)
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
        if role == "host_segments_writer":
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
            segments = [output.intro, *output.camera_segments, output.outro]
            raise_first([
                ("host_too_many_words", [
                    s.segment_id for s in segments if len(s.spoken_text.split()) > MAX_WORDS
                ]),
                ("host_closing_missing", [
                    s.segment_id for s in (output.intro, output.outro)
                    if not CLOSINGS[s.kind].search(s.spoken_text)
                ]),
            ])
            segments = output.camera_segments
            raise_first([
                ("host_cuts_repeated", [
                    s.segment_id for s in segments
                    if len(s.linked_cut_ids) != len(set(s.linked_cut_ids))
                ]),
                ("host_cuts_unknown", [
                    s.segment_id for s in segments if not set(s.linked_cut_ids) <= known
                ]),
            ])
            return output
        if role == "packaging_producer":
            return PackagingOutput.model_validate(raw)
        if role == "metadata_producer":
            output = MetadataOutput.model_validate(raw)
            if output.chapters:
                raise OutputRejected(
                    "metadata_chapters_without_times",
                    message="Sin tiempos finales aportados, los capítulos deben quedar vacíos.",
                )
            return output
        raise ValueError("Especialista ajeno al Hito 7.")
