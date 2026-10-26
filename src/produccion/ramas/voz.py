"""Voz de las ramas con ElevenLabs: solo los ajustes que el modelo de la rama reconoce."""

from produccion.ramas.ejecutor_openai import BranchCallError
from produccion.ramas.perfil import BranchVoiceSettings


class BranchVoice:
    provider = "elevenlabs"

    def __init__(self, api_key, model, voice: BranchVoiceSettings, client=None):
        self.model, self.voice = model, voice
        self._api_key, self._client = api_key, client

    def synthesize(self, text) -> bytes:
        # Sin reintentos del SDK: cada intento pasa por la reserva de la rama.
        try:
            if self._client is None:
                from elevenlabs.client import ElevenLabs

                self._client = ElevenLabs(api_key=self._api_key, timeout=180)
            chunks = self._client.text_to_speech.convert(
                voice_id=self.voice.voice_id,
                model_id=self.model,
                text=text,
                language_code=self.voice.language_code,
                apply_text_normalization="on",
                output_format=self.voice.output_format,
                voice_settings={
                    "stability": self.voice.stability,
                    "similarity_boost": self.voice.similarity_boost,
                },
                request_options={"max_retries": 0, "timeout_in_seconds": 180},
            )
            data = b"".join(chunks)
        except Exception:
            raise BranchCallError("elevenlabs_call_failed") from None
        if not data:
            raise BranchCallError("elevenlabs_empty_audio")
        return data
