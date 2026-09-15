"""Resolver exclusivamente entradas aprobadas y vigentes del Departamento de Audio."""

from produccion.domain.audio import AudioBatch, AudioItem
from produccion.domain.cuts import CutManifest, CutterInput
from produccion.domain.layout import contained_path
from produccion.domain.production_keys import audio_path
from produccion.domain.states import WorkflowState
from produccion.orchestration.departments import read_input
from produccion.storage.execution_profiles import check_execution


class AudioInputs:
    def __init__(self, registry, projects):
        self.registry = registry
        self.projects = projects

    def project(self, root):
        state, issues = self.projects.verify(root)
        if issues:
            raise ValueError("Audio: hay artefactos ausentes o modificados; ejecuta verificar.")
        if state.stage != WorkflowState.PRODUCTION:
            raise ValueError("Audio requiere el guion aprobado en PRODUCTION.")
        read_input(state, state.active_script_id, approved=True)
        return state

    def source(self, state, target_words=48, acts=()):
        key = f"guion_aprobado_v{state.script_version:03d}"
        artifact = state.artifacts.get(key)
        if artifact is None or artifact.status != "approved":
            raise ValueError("Falta el TXT aprobado para producción.")
        return CutterInput(
            source_id=key,
            source_version=artifact.version,
            source_sha256=artifact.sha256,
            text=contained_path(state.root, artifact.path).read_bytes().decode("utf-8"),
            target_words=target_words,
            acts=list(acts),
        )

    def cuts(self, state):
        artifact = state.artifacts.get(state.active_cuts_id)
        if artifact is None:
            raise ValueError("Primero ejecuta cortes crear para el guion aprobado.")
        manifest = CutManifest.model_validate_json(
            contained_path(state.root, artifact.path).read_bytes()
        )
        source = self.source(state)
        if (manifest.source_id, manifest.source_sha256, manifest.source_version) != (
            source.source_id,
            source.source_sha256,
            source.source_version,
        ) or state.cut_ids != [c.cut_id for c in manifest.cuts]:
            raise ValueError("Los cortes no corresponden al guion vigente.")
        for cut in manifest.cuts:
            if contained_path(state.root, cut.path).read_bytes() != cut.text.encode():
                raise ValueError("El TXT de un corte difiere del manifiesto.")
        return manifest

    def batch(self, state, synth):
        cuts = self.cuts(state)
        check_execution(state, synth.name, synth.voice.model_id if synth.voice else None,
                        "audio_producer", self.registry.instruction_hash("audio_producer"))
        modes = {t.executor for t in state.tasks.values()} - {None, "local"}
        if (synth.name == "simulated" and modes & {"openai", "gemini", "elevenlabs"}) or (
            synth.name == "elevenlabs" and "simulated" in modes
        ):
            raise ValueError("No se mezclan producción real y simulada en el mismo proyecto.")
        return AudioBatch(
            contract_version=2 if state.script_version == 1 else 3,
            project_id=state.project_id,
            cuts_id=state.active_cuts_id,
            cuts_sha256=state.artifacts[state.active_cuts_id].sha256,
            instruction_sha256=self.registry.instruction_hash("audio_producer"),
            backend=synth.name,
            voice=synth.voice,
            items=[
                AudioItem(
                    cut_id=c.cut_id,
                    text=c.text,
                    text_sha256=c.sha256,
                    path=audio_path(state.script_version, c.cut_id),
                )
                for c in cuts.cuts
            ],
        )
