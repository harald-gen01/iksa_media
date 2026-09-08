from pathlib import Path
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from produccion.cli import app
from produccion.integrations.ffmpeg import FFmpeg
from produccion.orchestration.audio_join import AudioJoiner
from produccion.storage.audio_review_store import AudioReviewStore
from produccion.storage.audio_store import AudioStore


class FakeMedia:
    def __init__(self):
        self.calls = 0

    def concat(self, audio_dir, sources, destination):
        self.calls += 1
        assert all((audio_dir / Path(source).name).is_file() for source in sources)
        destination.write_bytes(b"MP3 unido de prueba")

    def duration(self, path):
        assert path.read_bytes() == b"MP3 unido de prueba"
        return 12.5

    def version(self):
        return "ffmpeg version test"


def completed_audio(audio_project):
    coordinator, root, synth = audio_project()
    coordinator.prepare(root, synth)
    coordinator.run(root, synth)
    return coordinator, root


def test_join_preserves_cuts_registers_output_and_is_idempotent(audio_project, monkeypatch):
    coordinator, root = completed_audio(audio_project)
    originals = {path.name: path.read_bytes() for path in (root / "04_audio").glob("corte_*.mp3")}
    media = FakeMedia()
    joiner = AudioJoiner(coordinator.store, media=media)
    monkeypatch.setattr("produccion.audio_cli.AudioJoiner", lambda: joiner)
    result = CliRunner().invoke(app, ["audio", "unir", "--ruta", str(root)])
    assert result.exit_code == 0, result.output
    assert "12.500 s" in result.output and "stream_copy" in result.output
    state = coordinator.store.load(root)
    artifact = state.artifacts["narracion_completa_v001"]
    assert artifact.kind == "audio" and artifact.status == "produced"
    assert (root / artifact.path).read_bytes() == b"MP3 unido de prueba"
    assert originals == {
        path.name: path.read_bytes() for path in (root / "04_audio").glob("corte_*.mp3")
    }
    assert coordinator.store.verify(root)[1] == []
    repeated, _ = joiner.join(root)
    assert repeated == state and media.calls == 1


def test_join_requires_complete_audio_and_refuses_unregistered_output(audio_project):
    coordinator, root, synth = audio_project()
    coordinator.prepare(root, synth)
    with pytest.raises(ValueError, match="completos"):
        AudioJoiner(coordinator.store, media=FakeMedia()).join(root)
    coordinator.run(root, synth)
    target = root / "04_audio/narracion_completa_v001.mp3"
    target.write_bytes(b"archivo ajeno")
    with pytest.raises(ValueError, match="sin registro"):
        AudioJoiner(coordinator.store, media=FakeMedia()).join(root)
    assert target.read_bytes() == b"archivo ajeno"


def test_join_recovers_published_output_without_running_ffmpeg_again(audio_project, monkeypatch):
    coordinator, root = completed_audio(audio_project)
    media = FakeMedia()
    original_save = coordinator.store.save
    monkeypatch.setattr(coordinator.store, "save", lambda *args, **kwargs: (_ for _ in ()).throw(
        OSError("interrupción después de publicar")
    ))
    with pytest.raises(OSError):
        AudioJoiner(coordinator.store, media=media).join(root)
    assert media.calls == 1 and (root / "04_audio/narracion_completa_v001.mp3").is_file()
    monkeypatch.setattr(coordinator.store, "save", original_save)
    state, _ = AudioJoiner(coordinator.store, media=media).join(root)
    assert media.calls == 1 and state.artifacts["narracion_completa_v001"].status == "produced"


def test_ffmpeg_adapter_requests_concat_stream_copy(tmp_path):
    calls = []

    def runner(arguments, **kwargs):
        calls.append(arguments)
        Path(arguments[-1]).write_bytes(b"resultado")
        return SimpleNamespace(stdout="", stderr="")

    media = FFmpeg(executable="ffmpeg-test", runner=runner)
    destination = tmp_path / "salida.mp3"
    media.concat(tmp_path, ["corte_001.mp3", "corte_002.mp3"], destination)
    assert destination.read_bytes() == b"resultado"
    command = calls[0]
    assert command[command.index("-f") + 1] == "concat"
    assert command[command.index("-c") + 1] == "copy"


def test_join_uses_audio_ids_for_current_script_version(monkeypatch):
    item = SimpleNamespace(cut_id="corte_001")
    manifest = SimpleNamespace(
        batch=SimpleNamespace(items=[item]),
        records={"corte_001": SimpleNamespace(status="complete")},
    )
    artifact = SimpleNamespace(path="04_audio/v008_corte_001.mp3")
    state = SimpleNamespace(script_version=8, artifacts={"audio_v008_corte_001": artifact})
    monkeypatch.setattr(AudioStore, "load", lambda self, current: manifest)
    keys, artifacts = AudioJoiner(SimpleNamespace())._sources(state)
    assert keys == ["audio_v008_corte_001"] and artifacts == [artifact]


def test_joined_audio_review_is_idempotent(audio_project):
    coordinator, root = completed_audio(audio_project)
    state, _ = AudioJoiner(coordinator.store, media=FakeMedia()).join(root)
    reviewed = AudioReviewStore(coordinator.store).approve(root)
    key = "revision_auditiva_narracion_completa_v001"
    assert reviewed.artifacts[key].kind == "audio_review"
    before = (root / "project.json").read_bytes()
    assert AudioReviewStore(coordinator.store).approve(root) == reviewed
    assert (root / "project.json").read_bytes() == before
