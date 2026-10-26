from types import SimpleNamespace

import pytest

from produccion.config import Settings
from produccion.domain.audio import AudioItem, VoiceConfig
from produccion.domain.fingerprints import content_hash
from produccion.integrations.elevenlabs import ElevenLabsSynthesizer


def test_adapter_preserves_original_settings_text_and_stream():
    calls = []

    def convert(**kwargs):
        calls.append(kwargs)
        return iter([b"primera parte", b"segunda parte"])

    voice = VoiceConfig(voice_id="voz-prueba", model_id="eleven_multilingual_v2")
    synth = ElevenLabsSynthesizer(
        Settings(elevenlabs_api_key="SECRETO"),
        voice,
        client=SimpleNamespace(text_to_speech=SimpleNamespace(convert=convert)),
    )
    text = "¿Qué pasó?  \r\n"
    item = AudioItem(
        cut_id="corte_001",
        text=text,
        text_sha256=content_hash(text),
        path="04_audio/corte_001.mp3",
    )
    response = synth.synthesize(item, "a" * 64)
    assert response.data == b"primera partesegunda parte"
    assert response.duration_seconds is None  # No inventar una medición.
    assert calls == [
        {
            "voice_id": "voz-prueba",
            "model_id": "eleven_multilingual_v2",
            "text": text,
            "language_code": "es",
            "apply_text_normalization": "on",
            "output_format": "mp3_44100_192",
            "voice_settings": {
                "stability": 0.30,
                "similarity_boost": 0.75,
                "style": 0.04,
                "use_speaker_boost": True,
                "speed": 1.0,
            },
            "request_options": {"max_retries": 0, "timeout_in_seconds": 180},
        }
    ]


@pytest.mark.parametrize("partial", [False, True])
def test_empty_or_interrupted_stream_never_returns_partial_audio(partial):
    def convert(**kwargs):
        if partial:
            yield b"respuesta parcial"
            raise RuntimeError("SECRETO: error del proveedor")

    synth = ElevenLabsSynthesizer(
        Settings(elevenlabs_api_key="SECRETO"),
        VoiceConfig(voice_id="voz", model_id="modelo"),
        client=SimpleNamespace(text_to_speech=SimpleNamespace(convert=convert)),
    )
    item = AudioItem(
        cut_id="corte_001",
        text="Texto",
        text_sha256=content_hash("Texto"),
        path="04_audio/corte_001.mp3",
    )
    with pytest.raises(ValueError) as error:
        synth.synthesize(item, "a" * 64)
    assert "SECRETO" not in str(error.value)


def test_legacy_script_still_accepts_manual_folder(tmp_path, monkeypatch):
    import runpy
    import sys

    from produccion.config import system_root

    monkeypatch.setenv("ELEVENLABS_API_KEY", "prueba-sin-red")
    monkeypatch.setenv("ELEVENLABS_VOICE_ID", "voz-prueba")
    path = system_root() / "herramientas/audio/7_audio_custom.py"
    monkeypatch.setattr(sys, "argv", [str(path), "--carpeta", str(tmp_path)])
    runpy.run_path(str(path), run_name="__main__")  # Carpeta vacía: ninguna llamada.
