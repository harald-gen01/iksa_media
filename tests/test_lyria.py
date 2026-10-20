"""Adaptador de Lyria: una solicitud, bytes del MP3 y fallas con código cerrado."""

import base64
from types import SimpleNamespace

import pytest

from produccion.config import Settings
from produccion.integrations.lyria import LyriaFailure, LyriaMusic
from produccion.orchestration.known_failures import known_failure


class Client:
    def __init__(self, result):
        self.result, self.calls = result, []
        self.interactions = SimpleNamespace(create=self.create)

    def create(self, **request):
        self.calls.append(request)
        if isinstance(self.result, Exception):
            raise self.result
        return SimpleNamespace(output_audio=self.result)


def audio(data):
    return SimpleNamespace(data=base64.b64encode(data).decode())


def test_one_request_returns_the_audio_bytes():
    client = Client(audio(b"m" * 20_000))
    lyria = LyriaMusic(Settings(gemini_model_music="lyria-test"), client=client)
    assert lyria.generate("Instrumental only") == b"m" * 20_000
    assert client.calls == [{"model": "lyria-test", "input": "Instrumental only"}]
    # Sin modelo en .env_modelos no se adivina uno.
    with pytest.raises(ValueError, match="GEMINI_MODEL_MUSIC"):
        LyriaMusic(Settings(), client=client)


@pytest.mark.parametrize(
    ("result", "diagnostic"),
    [
        (None, "lyria_sin_audio_sin_estado"),
        (audio(b"corto"), "lyria_audio_demasiado_corto"),
        (SimpleNamespace(data="no es base64 !"), "lyria_audio_corrupt"),
        (TimeoutError(), "gemini_timeout"),
        (type("ServerError", (Exception,), {"code": 503})(), "gemini_http_503"),
        (KeyError("texto del proveedor"), "lyria_error_keyerror"),
    ],
)
def test_failures_say_why_without_copying_provider_text(result, diagnostic):
    with pytest.raises(LyriaFailure) as failure:
        LyriaMusic(Settings(gemini_model_music="lyria-test"), client=Client(result)).generate("x")
    assert failure.value.diagnostic == diagnostic
    assert "texto del proveedor" not in str(failure.value)


def test_an_empty_answer_reports_the_interaction_status():
    client = Client(None)
    client.create = lambda **_: SimpleNamespace(output_audio=None, status="BLOCKED: Safety!")
    client.interactions = SimpleNamespace(create=client.create)
    with pytest.raises(LyriaFailure) as failure:
        LyriaMusic(Settings(gemini_model_music="lyria-test"), client=client).generate("x")
    assert failure.value.diagnostic == "lyria_sin_audio_blocked_safety"
    assert known_failure(failure.value) and known_failure(TimeoutError()) is None


def test_a_real_client_requires_the_gemini_key():
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        LyriaMusic(Settings())
