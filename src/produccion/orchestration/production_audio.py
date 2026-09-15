"""Elegir una acción técnica de audio sin llamadas de modelos de lenguaje."""

from produccion.domain.automation import AutomationFailure
from produccion.orchestration.audio import AudioCoordinator
from produccion.orchestration.audio_join import AudioJoiner
from produccion.orchestration.audio_quality import AudioQualityCoordinator
from produccion.storage.audio_store import AudioStore
from produccion.storage.authorization import artifact_document


class ProductionAudio:
    def __init__(self, engine, services):
        self.engine, self.services = engine, services
        self.audio = AudioCoordinator(engine.registry, engine.store)
        self.quality = AudioQualityCoordinator(engine.store, services.inspector)

    def next_action(self, state, mode, retry=False):
        if not state.active_audio_id:
            return "preparar_audio"
        manifest = AudioStore(self.engine.store).load(state)
        for item in manifest.batch.items:
            record = manifest.records[item.cut_id]
            if record.status == "UNKNOWN_EXTERNAL_RESULT" and not retry:
                attempt = self.audio.attempts.load(state, manifest, item)
                if not attempt or attempt.status != "result_ready":
                    raise AutomationFailure(
                        "UNKNOWN_EXTERNAL_RESULT",
                        "Resuelve el intento de audio antes de reintentar.",
                    )
        if any(r.status != "complete" for r in manifest.records.values()):
            self.quality.require_retry_budget(state)
            return "sintetizar_audio"
        if not self.quality.current(state):
            return "verificar_audio"
        for key, ref in state.artifacts.items():
            if ref.kind == "audio_join_manifest":
                if artifact_document(state, key)["audio_manifest_id"] == state.active_audio_id:
                    return None
        return "unir_audio"

    def run(self, root, action, mode, retry=False):
        if action == "verificar_audio":
            return self.quality.check(root)
        if action == "unir_audio":
            return AudioJoiner(self.engine.store).join(root)[0]
        synth = self.services.synth(mode)
        if action == "preparar_audio":
            return self.audio.prepare(root, synth)
        manifest = AudioStore(self.engine.store).load(self.engine.store.load(root))
        unknown = [
            key for key, r in manifest.records.items() if r.status == "UNKNOWN_EXTERNAL_RESULT"
        ]
        return self.audio.run(
            root, synth, automatic=True, max_cuts=1, retry_cuts=unknown if retry else ()
        )
