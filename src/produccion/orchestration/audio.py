"""Orquestador departamental: conecta cortes, autorización y producción de audio."""

from contextlib import contextmanager

from produccion.agents.audio_producer import AudioProducer
from produccion.agents.contracts import CoordinationOutput
from produccion.agents.script_cutter import ScriptCutter
from produccion.domain.audio import AudioManifest, AudioRecord
from produccion.domain.fingerprints import fingerprint
from produccion.domain.layout import contained_path
from produccion.orchestration.audio_consumption import AudioConsumption
from produccion.orchestration.audio_inputs import AudioInputs
from produccion.storage.audio_attempts import AudioAttempts
from produccion.storage.audio_store import AudioStore
from produccion.storage.cut_store import CutStore
from produccion.storage.files import file_lock
from produccion.storage.project_store import ProjectStore


class AudioCoordinator:
    agent_id = "coordinador_audio"

    def __init__(self, registry, store=None):
        self.registry = registry
        self.store = store or ProjectStore()
        self.inputs = AudioInputs(registry, self.store)
        self.records = AudioStore(self.store)
        self.attempts = AudioAttempts()
        self.consumption = AudioConsumption(self.records, self.attempts, self.inputs)
        self.cutter = ScriptCutter()
        self.producer = AudioProducer(self.records, self.attempts)

    @contextmanager
    def project(self, root):
        state = self.inputs.project(root)
        with file_lock(contained_path(state.root, ".execution.lock")):
            yield self.inputs.project(state.root)

    def cut(self, root, *, target_words=48, acts=()):
        with self.project(root) as state:
            source = self.inputs.source(state, target_words, acts)
            if state.active_cuts_id:
                if self.inputs.cuts(state).input_sha256 != fingerprint(source):
                    raise ValueError("Ya existen cortes con otras fronteras; no se sobrescriben.")
                return state
            manifest = self.cutter.run(source, self.registry.instruction_hash("script_cutter"))
            return CutStore(self.store).save(state, manifest)

    def prepare(self, root, synth):
        with self.project(root) as state:
            batch = self.inputs.batch(state, synth)
            if state.active_audio_id:
                old = self.records.load(state)
                if old.batch == batch:
                    return state
                if old.approvals or any(r.attempts for r in old.records.values()):
                    raise ValueError(
                        "Lote fijado con otra configuración; restaura la voz original."
                    )
            manifest = AudioManifest(
                batch=batch, records={i.cut_id: AudioRecord() for i in batch.items}
            )
            return self.records.save(state, manifest)

    def preflight(self, root, synth, *, retry_cuts=()):
        with self.project(root) as state:
            return self.consumption.view(state, synth, retry_cuts)[1]

    def authorize(self, root, synth, revision, reviewed_hash, actor, *, retry_cuts=()):
        with self.project(root) as state:
            return self.consumption.authorize(
                state, synth, revision, reviewed_hash, actor, retry_cuts
            )

    def run(self, root, synth, *, retry_cuts=(), automatic=False, max_cuts=None):
        with self.project(root) as state:
            manifest, preflight, eligible = self.consumption.view(
                state, synth, retry_cuts, automatic=automatic
            )
            return self.producer.run(state, manifest, preflight, eligible, synth, max_cuts=max_cuts)

    def report(self, root):
        with self.project(root) as state:
            cuts = self.inputs.cuts(state)
            pending = [p for p in state.pending if p.startswith("Audio:")]
            return CoordinationOutput(
                department_status="READY_FOR_SYNTHESIS" if pending else "AUDIO_COMPLETE",
                artifact_ids=[key for key in (state.active_cuts_id, state.active_audio_id) if key],
                contract_checks=["Guion aprobado vigente", "Cortes continuos y texto íntegro"],
                pending=pending + cuts.pending,
                requested_transition=state.stage.value,
            )
