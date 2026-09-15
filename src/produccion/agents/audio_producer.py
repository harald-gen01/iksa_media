"""Especialista de síntesis: produce los cortes autorizados sin cambiar su texto."""

from produccion.orchestration.audio_budget import AudioBudget


class AudioProducer:
    agent_id = "audio_producer"

    def __init__(self, records, attempts):
        self.records = records
        self.attempts = attempts

    def run(self, state, manifest, preflight, eligible, synth, *, max_cuts=None):
        budget = AudioBudget(self.records.projects, state, synth)
        for item in manifest.batch.items:
            if manifest.records[item.cut_id].status == "complete":
                state = budget.finish(state, manifest, item)
        for item in manifest.batch.items:
            if item.cut_id in preflight.recoverable_cuts:
                attempt = self.attempts.load(state, manifest, item)
                self.attempts.publish(state, manifest, item, attempt)
                state = self.records.save(state, manifest)
                state = budget.finish(state, manifest, item)
        if eligible and preflight.blockers:
            raise ValueError(" ".join(preflight.blockers))
        if eligible and not preflight.authorized:
            raise ValueError("Falta aprobación explícita de consumo para este lote/intento.")
        calls = 0
        for item in manifest.batch.items:
            key = manifest.batch.item_key(item)
            if key not in eligible:
                continue
            if max_cuts is not None and calls >= max_cuts:
                break
            calls += 1
            state = budget.reserve(state, manifest, item)
            record = manifest.records[item.cut_id]
            record.attempts = eligible[key]
            record.status = "UNKNOWN_EXTERNAL_RESULT"
            # Persistir antes de llamar: una caída nunca habilita un reintento automático.
            state = self.records.save(state, manifest)
            attempt = self.attempts.start(state, manifest, item)
            try:
                audio = synth.synthesize(item, key)
                if not audio.data:
                    raise ValueError("Respuesta vacía.")
            except Exception:
                # No guardar ni mostrar mensajes del proveedor que puedan contener secretos.
                state = budget.finish(state, manifest, item, failed=True)
                continue
            self.attempts.received(state, manifest, item, attempt, audio)
            self.attempts.publish(state, manifest, item, attempt)
            state = self.records.save(state, manifest)
            state = budget.finish(state, manifest, item)
        return state
