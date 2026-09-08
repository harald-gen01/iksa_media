from functools import partial
from types import SimpleNamespace

import pytest

from produccion.config import Settings
from produccion.diagnostics.audio_probe import MANIFEST, run_probe
from produccion.domain.audio import VoiceConfig
from produccion.integrations.elevenlabs import ElevenLabsSynthesizer


@pytest.fixture
def probe(tmp_path):
    source = tmp_path / "corte_025.txt"
    source.write_bytes("Texto literal.\r\n".encode())
    destination = tmp_path / "prueba"
    calls = []

    def convert(**kwargs):
        calls.append(kwargs)
        return iter([b"ID3-respuesta-controlada"])

    client = SimpleNamespace(text_to_speech=SimpleNamespace(convert=convert))
    synth = ElevenLabsSynthesizer(
        Settings(elevenlabs_api_key="SECRETO_DE_PRUEBA"),
        VoiceConfig(voice_id="voz-prueba", model_id="modelo-prueba"),
        client=client,
    )
    run = partial(run_probe, source, destination, synth, "a" * 64, "Usuario de prueba")
    return run, source, destination, calls, synth


def test_decline_does_not_call_or_create_manifest(probe):
    run, _, root, calls, _ = probe
    assert run(lambda _: False) == ("cancelado sin llamada", None)
    assert calls == [] and not (root / MANIFEST).exists()


def test_interrupted_real_adapter_response_recovers_and_repeat_preserves_bytes(probe):
    run, source, root, calls, synth = probe
    before_source = source.read_bytes()
    assert "interrupción" in run(lambda v: v.total_cuts == 1, interrupt=True)[0]
    assert len(calls) == 1 and calls[0]["text"].encode() == before_source
    assert not (root / "04_audio/corte_001.mp3").exists()

    def forbidden(**kwargs):
        pytest.fail("La recuperación no puede volver a llamar al proveedor")

    synth._client.text_to_speech.convert = forbidden
    assert run(lambda _: pytest.fail("No volver a pedir consumo"))[0] == "recuperado sin llamada"
    before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    assert run(lambda _: False)[0] == "conservado"
    assert before == {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    assert source.read_bytes() == before_source and not (root / "project.json").exists()
    assert b"SECRETO_DE_PRUEBA" not in b"".join(before.values())


def test_unknown_result_never_retries(probe):
    run, _, root, calls, synth = probe

    def interrupted(**kwargs):
        calls.append(kwargs)
        raise RuntimeError("SECRETO_DE_PRUEBA")

    synth._client.text_to_speech.convert = interrupted
    with pytest.raises(ValueError, match="audio completo"):
        run(lambda _: True)
    with pytest.raises(ValueError, match="UNKNOWN_EXTERNAL_RESULT"):
        run(lambda _: True)
    assert len(calls) == 1
    assert b"SECRETO_DE_PRUEBA" not in (root / MANIFEST).read_bytes()


@pytest.mark.parametrize("change", ["source", "voice", "audio"])
def test_changes_reject_reuse_and_never_overwrite(probe, change):
    run, source, root, calls, synth = probe
    run(lambda _: True)
    if change == "source":
        source.write_text("Otro texto.")
    elif change == "voice":
        synth.voice = synth.voice.model_copy(update={"speed": 0.9})
    else:
        (root / "04_audio/corte_001.mp3").write_bytes(b"modificado")
    with pytest.raises(ValueError):
        run(lambda _: True)
    assert len(calls) == 1


@pytest.mark.parametrize("text", ["", " " * 12, "x" * 501])
def test_empty_or_large_input_is_rejected(probe, text):
    run, source, root, calls, _ = probe
    source.write_text(text)
    with pytest.raises(ValueError, match="500"):
        run(lambda _: True)
    assert calls == [] and not root.exists()


def test_input_changed_during_confirmation_does_not_consume(probe):
    run, source, _, calls, _ = probe

    def confirm(view):
        source.write_text("Edición concurrente.")
        return True

    with pytest.raises(ValueError, match="confirmación"):
        run(confirm)
    assert calls == []


def test_occupied_output_preserves_user_files(probe):
    run, _, root, calls, _ = probe
    root.mkdir()
    original = root / "original.txt"
    original.write_text("Conservar")
    with pytest.raises(ValueError, match="vacía"):
        run(lambda _: True)
    assert calls == [] and original.read_text() == "Conservar"
