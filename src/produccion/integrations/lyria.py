"""Generación musical con Lyria: una sola solicitud y salida binaria."""

import base64
import binascii
import re

import httpx
from google import genai
from google.genai import types

TIMEOUT_MS = 600_000


class LyriaFailure(ValueError):
    """Código cerrado con el motivo; no conserva mensajes, claves ni solicitudes."""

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
    if isinstance(error, LyriaFailure):
        return error.diagnostic
    if isinstance(error, (binascii.Error, ValueError)) and str(error) == "audio_corrupt":
        return "lyria_audio_corrupt"
    # Solo el nombre de la clase: dice qué falló sin copiar texto del proveedor.
    return "lyria_error_" + token(type(error).__name__)


def token(value):
    """Etiqueta segura y corta a partir de un estado o nombre del proveedor."""
    return re.sub(r"[^a-z0-9]+", "_", str(value).lower()).strip("_")[:40] or "desconocido"


class LyriaMusic:
    name = "gemini"

    def __init__(self, settings, *, client=None):
        if client is None and not settings.gemini_api_key:
            raise ValueError("Configura GEMINI_API_KEY para generar música.")
        if not settings.gemini_model_music:
            raise ValueError("Configura GEMINI_MODEL_MUSIC en .env_modelos para generar música.")
        self.model = settings.gemini_model_music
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
                # El estado de la interacción distingue un bloqueo de una respuesta vacía.
                status = token(getattr(interaction, "status", None) or "sin_estado")
                raise LyriaFailure(f"lyria_sin_audio_{status}")
            try:
                data = base64.b64decode(audio.data, validate=True)
            except (binascii.Error, ValueError):
                raise ValueError("audio_corrupt") from None
        except Exception as error:
            raise LyriaFailure(diagnostic(error)) from None
        if len(data) < 10_000:
            raise LyriaFailure("lyria_audio_demasiado_corto")
        return data
