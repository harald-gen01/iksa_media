"""Aplicar la política común al adaptador de audio y reconciliar respuestas."""

from produccion.domain.automation import AutomationFailure
from produccion.domain.fingerprints import fingerprint
from produccion.domain.production_keys import audio_artifact_id
from produccion.orchestration.consumption_budget import reserve, settle
from produccion.storage.consumption_documents import load_ledger


class AudioBudget:
    def __init__(self, store, state, synth):
        self.store = store
        self.enabled = state.workflow_mode == "comercial_automatico" and synth.name != "simulated"

    def reserve(self, state, manifest, item):
        if not self.enabled:
            return state
        state, _ = reserve(
            self.store,
            state,
            work_key=manifest.batch.item_key(item),
            resource_key=fingerprint({"script": state.script_version, "cut": item.cut_id}),
            agent_id="audio_producer",
            provider="elevenlabs",
            resource="elevenlabs_characters",
            quantity=len(item.text),
        )
        return state

    def finish(self, state, manifest, item, *, failed=False):
        if not self.enabled:
            return state
        ledger = load_ledger(state)
        attempt = next(
            (a for a in reversed(ledger.attempts) if a.work_key == manifest.batch.item_key(item)),
            None,
        )
        if not attempt or attempt.status not in ("reserved", "uncertain"):
            return state
        state = settle(
            self.store,
            state,
            attempt.attempt_id,
            "uncertain" if failed else "received",
            receipt_id=None if failed else audio_artifact_id(state.script_version, item.cut_id),
        )
        if failed:
            raise AutomationFailure(
                "UNKNOWN_EXTERNAL_RESULT",
                "ElevenLabs no entregó un resultado cierto; revisa la reserva.",
                agent_id="audio_producer",
                work_key=attempt.work_key,
                attempt_id=str(attempt.attempt_id),
            )
        return state
