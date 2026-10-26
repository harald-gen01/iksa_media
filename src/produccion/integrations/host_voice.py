"""Voz del intro y el outro del conductor con ElevenLabs y el modelo `ELEVENLABS_MODEL_HOST`."""

from produccion.domain.youtube_brand import HostVoiceSettings


class HostVoiceError(ValueError):
    def __init__(self, diagnostic):
        super().__init__("ElevenLabs no entregó un audio completo verificable.")
        self.diagnostic = diagnostic


class HostVoice:
    name = "elevenlabs"

    def __init__(self, settings, voice: HostVoiceSettings, *, client=None):
        if settings.elevenlabs_api_key is None or not settings.elevenlabs_model_host:
            raise ValueError("Configura ELEVENLABS_API_KEY y ELEVENLABS_MODEL_HOST.")
        self.model, self.voice = settings.elevenlabs_model_host, voice
        self._api_key, self._client = settings.elevenlabs_api_key, client

    def synthesize(self, text) -> bytes:
        # Sin reintentos del SDK: cada intento pasa por la reserva del proyecto.
        try:
            if self._client is None:
                from elevenlabs.client import ElevenLabs

                self._client = ElevenLabs(api_key=self._api_key.get_secret_value(), timeout=180)
            chunks = self._client.text_to_speech.convert(
                voice_id=self.voice.voice_id,
                model_id=self.model,
                text=text,
                language_code=self.voice.language_code,
                apply_text_normalization="on",
                output_format=self.voice.output_format,
                # El modelo del conductor solo reconoce estos dos ajustes.
                voice_settings={
                    "stability": self.voice.stability,
                    "similarity_boost": self.voice.similarity_boost,
                },
                request_options={"max_retries": 0, "timeout_in_seconds": 180},
            )
            data = b"".join(chunks)
        except Exception as error:
            status = getattr(error, "status_code", None)
            # «http=429» lo reconoce el corredor como límite de uso o saldo.
            raise HostVoiceError(
                f"elevenlabs_call_failed;http={status}"
                if type(status) is int
                else "elevenlabs_call_failed"
            ) from None
        if not data:
            raise HostVoiceError("elevenlabs_empty_audio")
        return data
