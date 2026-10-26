"""Síntesis por corte. La autorización y deduplicación son responsabilidad local."""

from dataclasses import dataclass
from typing import Protocol

from produccion.config import Settings
from produccion.domain.audio import AudioBatch, AudioItem, VoiceConfig
from produccion.domain.audio_preflight import AudioPreflight
from produccion.domain.fingerprints import fingerprint


@dataclass(frozen=True)
class ProducedAudio:
    data: bytes
    duration_seconds: float | None = None


def preflight_for(batch: AudioBatch) -> AudioPreflight:
    return AudioPreflight(
        batch_sha256=fingerprint(batch),
        backend=batch.backend,
        voice=batch.voice,
        total_cuts=len(batch.items),
        total_characters=sum(len(i.text) for i in batch.items),
        pending_files=[i.path for i in batch.items],
        pending_characters=sum(len(i.text) for i in batch.items),
        complete_cuts=[],
        unknown_cuts=[],
        recoverable_cuts=[],
        authorized=False,
        blockers=[],
    )


class SpeechSynthesizer(Protocol):
    name: str
    voice: VoiceConfig | None

    def preflight(self, batch: AudioBatch) -> AudioPreflight: ...

    def synthesize(self, item: AudioItem, idempotency_key: str) -> ProducedAudio: ...


class ElevenLabsSynthesizer:
    name = "elevenlabs"

    def __init__(self, settings: Settings, voice: VoiceConfig | None = None, *, client=None):
        self.settings = settings
        self.voice = voice
        if self.voice is None and settings.elevenlabs_voice_id and settings.elevenlabs_model_id:
            self.voice = VoiceConfig(
                voice_id=settings.elevenlabs_voice_id, model_id=settings.elevenlabs_model_id
            )
        self._client = client

    def preflight(self, batch: AudioBatch) -> AudioPreflight:
        result = preflight_for(batch)
        if self.settings.elevenlabs_api_key is None:
            result.blockers.append("Falta ELEVENLABS_API_KEY; READY_FOR_SYNTHESIS.")
        if self.voice is None:
            result.blockers.append("Faltan voz/modelo de ElevenLabs; READY_FOR_SYNTHESIS.")
        return result

    def synthesize(self, item: AudioItem, idempotency_key: str) -> ProducedAudio:
        if self.settings.elevenlabs_api_key is None or self.voice is None:
            raise ValueError("Falta configuración de ElevenLabs.")
        # No se asume soporte del proveedor para idempotencia. La clave se registra
        # en el intento local; no se envía un header con garantías no documentadas.
        try:
            if self._client is None:
                from elevenlabs.client import ElevenLabs

                self._client = ElevenLabs(
                    api_key=self.settings.elevenlabs_api_key.get_secret_value(), timeout=180
                )
            chunks = self._client.text_to_speech.convert(
                voice_id=self.voice.voice_id,
                model_id=self.voice.model_id,
                text=item.text,
                language_code=self.voice.language_code,
                # Siempre pasa las cifras a palabras; en automático a veces no lo hacía.
                apply_text_normalization="on",
                output_format=self.voice.output_format,
                voice_settings=self.voice.voice_settings(),
                request_options={"max_retries": 0, "timeout_in_seconds": 180},
            )
            data = b"".join(chunks)
            if not data:
                raise ValueError("Respuesta vacía de ElevenLabs.")
            return ProducedAudio(data=data)
        except Exception:
            raise ValueError("ElevenLabs no entregó un audio completo verificable.") from None


class SimulatedSynthesizer:
    """MP3 silencioso de prueba; nunca representa narración sintetizada."""

    name = "simulated"

    def __init__(self, voice: VoiceConfig | None = None):
        self.voice = voice or VoiceConfig(voice_id="SIMULACION", model_id="SIMULACION")

    def preflight(self, batch: AudioBatch) -> AudioPreflight:
        return preflight_for(batch)

    def synthesize(self, item: AudioItem, idempotency_key: str) -> ProducedAudio:
        # Frame MPEG-1 Layer III a 192 kb/s con información lateral y espectro cero.
        frame = b"\xff\xfb\xb0\x00" + bytes(626 - 4)
        data = frame * 20
        return ProducedAudio(data=data, duration_seconds=20 * 1152 / 44100)
