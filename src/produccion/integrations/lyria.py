"""Generación musical con Lyria: una sola solicitud y salida binaria."""

import base64

import httpx
from google import genai
from google.genai import types

from produccion.domain.music_generation import MODEL

TIMEOUT_MS = 600_000


class LyriaFailure(ValueError):
    """Código cerrado; no conserva mensajes, claves ni solicitudes del proveedor."""

    def __init__(self, diagnostic):
        self.diagnostic = diagnostic
        super().__init__(f"Lyria no entregó la pista: {diagnostic}.")


def diagnostic(error):
    code = getattr(error, "code", None)
    if type(code) is int and 100 <= code <= 599:
        return f"gemini_http_{code}"
    if isinstance(error, (TimeoutError, httpx.TimeoutException)):
        return "gemini_timeout"
    if isinstance(error, httpx.ConnectError):
        return "gemini_connection_error"
    return "gemini_invalid_result"


class LyriaMusic:
    name = "gemini"

    def __init__(self, settings, *, client=None):
        if client is None and not settings.gemini_api_key:
            raise ValueError("Configura GEMINI_API_KEY para generar música.")
        self.model = settings.gemini_model_music or MODEL
        self.client = client or genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
            vertexai=False,
            http_options=types.HttpOptions(
                timeout=TIMEOUT_MS, retry_options=types.HttpRetryOptions(attempts=1)
            ),
        )

    def generate(self, prompt):
        """Devuelve los bytes del MP3; toda falla sale como LyriaFailure."""
        try:
            interaction = self.client.interactions.create(model=self.model, input=prompt)
            audio = interaction.output_audio
            if audio is None or not audio.data:
                raise ValueError("audio_missing")
            data = base64.b64decode(audio.data, validate=True)
        except Exception as error:
            raise LyriaFailure(diagnostic(error)) from None
        if len(data) < 10_000:
            raise LyriaFailure("gemini_invalid_result")
        return data
