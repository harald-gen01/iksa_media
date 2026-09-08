import pytest

from produccion.orchestration.audio import AudioCoordinator


def test_partial_failure_resume_and_explicit_retry(audio_project):
    coordinator, root, synth = audio_project()
    synth.fail = {"corte_002"}
    coordinator.prepare(root, synth)
    state = coordinator.run(root, synth)
    manifest = coordinator.records.load(state)
    assert [r.status for r in manifest.records.values()] == [
        "complete",
        "UNKNOWN_EXTERNAL_RESULT",
        "complete",
    ]
    first_audio = (root / "04_audio/corte_001.mp3").read_bytes()
    assert not (root / "04_audio/corte_002.mp3").exists()
    assert coordinator.run(root, synth) == state
    assert len(synth.calls) == 3
    synth.fail.clear()
    resumed = AudioCoordinator(coordinator.registry)
    done = resumed.run(root, synth, retry_cuts=["corte_002"])
    assert len(synth.calls) == 4 and synth.calls[-1][0] == "corte_002"
    assert (root / "04_audio/corte_001.mp3").read_bytes() == first_audio
    assert resumed.store.verify(root)[1] == []
    assert resumed.report(root).department_status == "AUDIO_COMPLETE"
    before = (root / "project.json").read_bytes()
    assert resumed.run(root, synth) == done
    assert (root / "project.json").read_bytes() == before
    assert b"SECRETO_DE_PRUEBA" not in b"".join(p.read_bytes() for p in root.rglob("*.json"))


@pytest.mark.parametrize("failure_point", ["publish", "save"])
def test_received_audio_recovers_without_another_call(audio_project, monkeypatch, failure_point):
    coordinator, root, synth = audio_project(text="Un solo corte.")
    coordinator.prepare(root, synth)
    original_save = coordinator.records.save

    def fail_publish(*args):
        raise OSError("Disco no disponible después de recibir la respuesta")

    def fail_complete_save(state, manifest):
        if any(r.status == "complete" for r in manifest.records.values()):
            raise OSError("Interrupción después de publicar el MP3")
        return original_save(state, manifest)

    if failure_point == "publish":
        monkeypatch.setattr(coordinator.attempts, "publish", fail_publish)
    else:
        monkeypatch.setattr(coordinator.records, "save", fail_complete_save)
    with pytest.raises(OSError):
        coordinator.run(root, synth)
    assert len(synth.calls) == 1
    fresh = AudioCoordinator(coordinator.registry)
    assert fresh.preflight(root, synth).recoverable_cuts == ["corte_001"]
    fresh.run(root, synth)
    assert len(synth.calls) == 1
    assert fresh.store.verify(root)[1] == []
    assert fresh.report(root).department_status == "AUDIO_COMPLETE"


def test_interrupted_project_journal_recovers_audio(audio_project, monkeypatch):
    coordinator, root, synth = audio_project(text="Un solo corte.")
    coordinator.prepare(root, synth)
    original = coordinator.store._commit

    def interrupted(root, transaction):
        if transaction.state.artifacts["audio_corte_001"].status == "produced":
            raise OSError("Interrupción con journal escrito")
        return original(root, transaction)

    monkeypatch.setattr(coordinator.store, "_commit", interrupted)
    with pytest.raises(OSError):
        coordinator.run(root, synth)
    fresh = AudioCoordinator(coordinator.registry)
    with pytest.raises(ValueError, match="recuperar"):
        fresh.run(root, synth)
    fresh.store.recover(root)
    fresh.run(root, synth)
    assert len(synth.calls) == 1 and fresh.store.verify(root)[1] == []


def test_existing_or_modified_audio_never_gets_overwritten(audio_project):
    coordinator, root, synth = audio_project()
    coordinator.prepare(root, synth)
    path = root / "04_audio/corte_001.mp3"
    path.write_bytes(b"Archivo original del usuario")
    with pytest.raises(ValueError, match="sobrescribe"):
        coordinator.run(root, synth)
    assert synth.calls == []
    assert path.read_bytes() == b"Archivo original del usuario"


def test_completed_audio_requires_same_voice_and_hash(audio_project):
    coordinator, root, synth = audio_project(text="Un corte.")
    coordinator.prepare(root, synth)
    coordinator.run(root, synth)
    original = synth.voice
    synth.voice = original.model_copy(update={"speed": 0.9})
    with pytest.raises(ValueError, match="configuración"):
        coordinator.prepare(root, synth)
    synth.voice = original
    (root / "04_audio/corte_001.mp3").write_bytes(b"Audio cambiado")
    with pytest.raises(ValueError, match="modificados"):
        coordinator.run(root, synth)
    assert len(synth.calls) == 1
