"""La política común limita caracteres y conserva respuestas antes de publicar."""

import pytest
from autonomous_helpers import real_editorial
from consumption_helpers import policy

from produccion.domain.audio import VoiceConfig
from produccion.domain.automation import AutomationFailure
from produccion.domain.fingerprints import fingerprint
from produccion.integrations.elevenlabs import SimulatedSynthesizer
from produccion.orchestration.audio import AudioCoordinator
from produccion.storage.consumption_documents import load_ledger


class LocalSpeech(SimulatedSynthesizer):
    name = "elevenlabs"

    def __init__(self):
        super().__init__(VoiceConfig(voice_id="test-voice", model_id="test-audio"))
        self.calls = []

    def synthesize(self, item, key):
        self.calls.append(key)
        return super().synthesize(item, key)


def audio_project(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    for role in ("writer", "validator", "claim_auditor"):
        engine.run(root, role, None, router)
    audio, synth = AudioCoordinator(engine.registry), LocalSpeech()
    audio.cut(root, target_words=1)
    state = audio.prepare(root, synth)
    preflight = audio.preflight(root, synth)
    state = audio.authorize(root, synth, state.revision, fingerprint(preflight), "prueba")
    return engine, root, audio, synth, audio.records.load(state)


def test_characters_block_before_next_cut_and_resume(tmp_path, monkeypatch):
    engine, root, audio, synth, manifest = audio_project(tmp_path, monkeypatch)
    first = manifest.batch.items[0]
    assert len(manifest.batch.items) > 1
    policy(root, elevenlabs_characters=len(first.text))
    with pytest.raises(AutomationFailure) as error:
        audio.run(root, synth)
    assert error.value.block.code == "BUDGET_EXHAUSTED"
    assert len(synth.calls) == 1
    state = engine.store.load(root)
    assert load_ledger(state).spent("elevenlabs_characters") == len(first.text)
    assert audio.records.load(state).records[first.cut_id].status == "complete"
    policy(root, elevenlabs_characters=100000)
    state = audio.run(root, synth)
    assert len(synth.calls) == len(manifest.batch.items)
    assert all(r.status == "complete" for r in audio.records.load(state).records.values())
    assert load_ledger(state).spent("elevenlabs_characters") == sum(
        len(i.text) for i in manifest.batch.items
    )


def test_received_audio_reconciles_reservation_without_repeat(tmp_path, monkeypatch):
    engine, root, audio, synth, manifest = audio_project(tmp_path, monkeypatch)
    with monkeypatch.context() as patch:
        patch.setattr(audio.attempts, "publish", lambda *_: (_ for _ in ()).throw(OSError("crash")))
        with pytest.raises(OSError):
            audio.run(root, synth)
    assert len(synth.calls) == 1
    state = audio.run(root, synth)
    assert len(synth.calls) == len(set(synth.calls)) == len(manifest.batch.items)
    assert all(a.status == "received" for a in load_ledger(state).attempts)


def test_uncertain_audio_blocks_explicit_retry(tmp_path, monkeypatch):
    engine, root, audio, synth, manifest = audio_project(tmp_path, monkeypatch)
    synth.synthesize = lambda *_: (_ for _ in ()).throw(TimeoutError("SECRET_AUDIO_ERROR"))
    with pytest.raises(AutomationFailure):
        audio.run(root, synth)
    state = engine.store.load(root)
    assert load_ledger(state).attempts[-1].status == "uncertain"
    assert "SECRET_AUDIO_ERROR" not in state.model_dump_json()
    first = manifest.batch.items[0].cut_id
    preflight = audio.preflight(root, synth, retry_cuts=(first,))
    audio.authorize(
        root, synth, state.revision, fingerprint(preflight), "prueba", retry_cuts=(first,)
    )
    with pytest.raises(AutomationFailure) as error:
        audio.run(root, synth, retry_cuts=(first,))
    assert error.value.block.code == "UNKNOWN_EXTERNAL_RESULT"
