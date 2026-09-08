import pytest

from produccion.config import Settings
from produccion.domain.fingerprints import fingerprint
from produccion.integrations.elevenlabs import ElevenLabsSynthesizer


def authorize(coordinator, root, synth, retry=()):
    state = coordinator.store.load(root)
    view = coordinator.preflight(root, synth, retry_cuts=retry)
    return coordinator.authorize(
        root, synth, state.revision, fingerprint(view), "Usuario de prueba", retry_cuts=retry
    )


def test_paid_batch_needs_exact_approval_and_retries_need_new_decision(audio_project):
    coordinator, root, synth = audio_project(real=True)
    coordinator.prepare(root, synth)
    preflight = coordinator.preflight(root, synth)
    assert preflight.total_cuts == 3
    assert preflight.call_characters == len("Primera frase. Segunda frase. Tercera frase.\n")
    with pytest.raises(ValueError, match="aprobación"):
        coordinator.run(root, synth)
    assert synth.calls == []
    authorize(coordinator, root, synth)
    synth.fail = {"corte_002"}
    coordinator.run(root, synth)
    with pytest.raises(ValueError, match="aprobación"):
        coordinator.run(root, synth, retry_cuts=["corte_002"])
    assert len(synth.calls) == 3
    authorize(coordinator, root, synth, ["corte_002"])
    synth.fail.clear()
    done = coordinator.run(root, synth, retry_cuts=["corte_002"])
    manifest = coordinator.records.load(done)
    assert len(manifest.approvals) == 2
    assert manifest.approvals[-1].characters == len("Segunda frase. ")
    assert len(synth.calls) == 4


def test_unused_authorization_survives_interruption(audio_project, monkeypatch):
    coordinator, root, synth = audio_project(real=True)
    coordinator.prepare(root, synth)
    authorize(coordinator, root, synth)
    original = synth.synthesize

    def interrupted(item, key):
        if item.cut_id == "corte_002":
            raise KeyboardInterrupt()
        return original(item, key)

    monkeypatch.setattr(synth, "synthesize", interrupted)
    with pytest.raises(KeyboardInterrupt):
        coordinator.run(root, synth)
    monkeypatch.setattr(synth, "synthesize", original)
    view = coordinator.preflight(root, synth)
    assert view.authorized
    assert view.call_files == ["04_audio/corte_003.mp3"]
    assert view.unknown_cuts == ["corte_002"]
    coordinator.run(root, synth)
    assert [c[0] for c in synth.calls] == ["corte_001", "corte_003"]


@pytest.mark.parametrize("change", ["hash", "revision"])
def test_stale_consumption_approval_is_rejected(audio_project, change):
    coordinator, root, synth = audio_project(real=True)
    state = coordinator.prepare(root, synth)
    view = coordinator.preflight(root, synth)
    revision = state.revision + (change == "revision")
    reviewed = "0" * 64 if change == "hash" else fingerprint(view)
    with pytest.raises(ValueError, match="cambió"):
        coordinator.authorize(root, synth, revision, reviewed, "Usuario")
    assert not coordinator.records.load(coordinator.store.load(root)).approvals


def test_missing_credentials_delivers_pending_manifest_without_calls(audio_project):
    coordinator, root, _ = audio_project(real=True)
    synth = ElevenLabsSynthesizer(Settings())
    state = coordinator.prepare(root, synth)
    view = coordinator.preflight(root, synth)
    assert len(view.blockers) == 2 and state.active_audio_id
    assert len(view.pending_files) == 3
    assert not list((root / "04_audio").glob("*.mp3"))
    with pytest.raises(ValueError, match="READY_FOR_SYNTHESIS"):
        coordinator.run(root, synth)


def test_simulated_project_cannot_consume_real_service(audio_project):
    coordinator, root, _ = audio_project()
    with pytest.raises(ValueError, match="mezclan"):
        coordinator.prepare(root, ElevenLabsSynthesizer(Settings()))
