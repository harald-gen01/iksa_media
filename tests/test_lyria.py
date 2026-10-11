"""Adaptador de Lyria: una solicitud, bytes del MP3 y fallas con código cerrado."""

import base64
from types import SimpleNamespace

import pytest

from produccion.config import Settings
from produccion.integrations.lyria import LyriaFailure, LyriaMusic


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
    lyria = LyriaMusic(Settings(), client=client)
    assert lyria.generate("Instrumental only") == b"m" * 20_000
    assert client.calls == [{"model": "lyria-3.5", "input": "Instrumental only"}]
    assert LyriaMusic(Settings(gemini_model_music="otro"), client=client).model == "otro"


@pytest.mark.parametrize(
    ("result", "diagnostic"),
    [
        (None, "gemini_invalid_result"),
        (audio(b"corto"), "gemini_invalid_result"),
        (SimpleNamespace(data="no es base64 !"), "gemini_invalid_result"),
        (TimeoutError(), "gemini_timeout"),
        (type("ServerError", (Exception,), {"code": 503})(), "gemini_http_503"),
    ],
)
def test_failures_carry_a_closed_diagnostic(result, diagnostic):
    with pytest.raises(LyriaFailure) as failure:
        LyriaMusic(Settings(), client=Client(result)).generate("x")
    assert failure.value.diagnostic == diagnostic


def test_a_real_client_requires_the_gemini_key():
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        LyriaMusic(Settings())
