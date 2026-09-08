"""Ejercitar el SDK instalado contra HTTP local interceptado, sin red."""

import json

import httpx
import pytest
from elevenlabs.client import ElevenLabs

from produccion.config import Settings
from produccion.domain.audio import AudioItem, VoiceConfig
from produccion.domain.fingerprints import content_hash
from produccion.integrations.elevenlabs import ElevenLabsSynthesizer


@pytest.mark.parametrize("status", [200, 429])
def test_sdk_transport_and_no_automatic_retries(status):
    requests = []

    def handle(request):
        requests.append(request)
        return httpx.Response(status, content=b"audio de prueba", headers={"retry-after": "0"})

    with httpx.Client(transport=httpx.MockTransport(handle)) as http:
        client = ElevenLabs(api_key="secreto-falso", httpx_client=http)
        adapter = ElevenLabsSynthesizer(
            Settings(elevenlabs_api_key="secreto-falso"),
            VoiceConfig(voice_id="voz_prueba", model_id="eleven_multilingual_v2"),
            client=client,
        )
        item = AudioItem(
            cut_id="corte_001",
            text="Hola.\n",
            text_sha256=content_hash("Hola.\n"),
            path="04_audio/corte_001.mp3",
        )
        if status == 200:
            assert adapter.synthesize(item, "a" * 64).data == b"audio de prueba"
        else:
            with pytest.raises(ValueError):
                adapter.synthesize(item, "a" * 64)
    assert len(requests) == 1
    assert requests[0].url.path == "/v1/text-to-speech/voz_prueba"
    body = json.loads(requests[0].content)
    assert body["text"] == "Hola.\n" and body["voice_settings"]["stability"] == 0.30
    assert requests[0].url.params["output_format"] == "mp3_44100_192"
