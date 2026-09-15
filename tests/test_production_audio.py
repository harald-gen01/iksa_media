"""La calidad técnica regenera solo cortes fallidos y conserva respuestas."""

import pytest
from production_helpers import production_flow

from produccion.integrations.audio_quality import AudioInspector
from produccion.integrations.elevenlabs import SimulatedSynthesizer
from produccion.orchestration.production_services import ProductionServices
from produccion.storage.audio_store import AudioStore


class RejectInspector:
    policy = "controlled-test"

    def __init__(self, failures):
        self.failures, self.calls = failures, {}

    def inspect(self, path, text, *, simulated=False):
        self.calls[path.name] = self.calls.get(path.name, 0) + 1
        bad = "corte_001" in path.name and self.calls[path.name] <= self.failures
        return dict(passed=not bad, issues=["test_rejection"] if bad else [], duration_seconds=0.52)


def test_only_technically_failed_cut_is_regenerated(tmp_path):
    inspector = RejectInspector(1)
    services = ProductionServices(inspector=inspector)
    engine, root, _, runner = production_flow(tmp_path, services=services)
    state = runner.run(root, max_actions=100)
    assert state.automation.status == "complete"
    records = AudioStore(engine.store).load(state).records
    assert records["corte_001"].attempts == 2
    assert all(r.attempts == 1 for cut, r in records.items() if cut != "corte_001")
    assert (
        len([r for r in state.artifacts.values() if r.kind == "audio_response"]) == len(records) + 1
    )
    assert engine.store.verify(root)[1] == []


def test_three_technical_failures_block(tmp_path):
    services = ProductionServices(inspector=RejectInspector(9))
    _, root, _, runner = production_flow(tmp_path, services=services)
    state = runner.run(root, max_actions=100)
    assert state.automation.block.code == "AUDIO_QUALITY_LIMIT"
    assert runner.run(root).automation.block.code == "AUDIO_QUALITY_LIMIT"


def test_inspector_distinguishes_simulation_from_real_silence(tmp_path):
    path = tmp_path / "silence.mp3"
    path.write_bytes(SimulatedSynthesizer().synthesize(None, "unused").data)
    inspector = AudioInspector()
    assert inspector.inspect(path, "Prueba", simulated=True)["passed"]
    assert not inspector.inspect(path, "Prueba", simulated=False)["passed"]
    path.write_bytes(b"Not audio")
    assert inspector.inspect(path, "Prueba", simulated=True)["issues"] == ["audio_decode_failed"]


def test_audio_published_before_manifest_is_recovered_without_synthesis(tmp_path, monkeypatch):
    engine, root, _, runner = production_flow(tmp_path)
    original = AudioStore.save

    def crash_after_publish(store, state, manifest):
        if any(r.status == "complete" for r in manifest.records.values()):
            raise RuntimeError("Interrupción tras publicar audio")
        return original(store, state, manifest)

    monkeypatch.setattr(AudioStore, "save", crash_after_publish)
    with pytest.raises(RuntimeError):
        runner.run(root, max_actions=100)
    monkeypatch.setattr(AudioStore, "save", original)
    state = runner.run(root, max_actions=100)
    assert state.automation.status == "complete"
    assert all(r.attempts == 1 for r in AudioStore(engine.store).load(state).records.values())
    assert engine.store.verify(root)[1] == []


def test_uncertain_retry_keeps_previous_rejected_copy_until_explicit_retry(tmp_path):
    class InterruptedSynth(SimulatedSynthesizer):
        calls = 0

        def synthesize(self, item, key):
            if item.cut_id == "corte_001":
                self.calls += 1
                if self.calls == 2:
                    raise RuntimeError("Resultado incierto del reintento")
            return super().synthesize(item, key)

    synth = InterruptedSynth()
    services = ProductionServices(inspector=RejectInspector(1))
    services.synth = lambda _: synth
    engine, root, _, runner = production_flow(tmp_path, services=services)
    state = runner.run(root, max_actions=100)
    assert state.automation.block.code == "UNKNOWN_EXTERNAL_RESULT" and synth.calls == 2
    assert runner.run(root).automation.block.code == "UNKNOWN_EXTERNAL_RESULT"
    state = runner.run(root, max_actions=100, retry=True)
    assert state.automation.status == "complete" and synth.calls == 3
    assert engine.store.verify(root)[1] == []
