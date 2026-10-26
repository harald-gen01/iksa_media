"""Archivos fijos de marca del video de YouTube, junto al perfil del canal."""

import hashlib
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator

from produccion.domain.layout import absolute_root
from produccion.domain.models import Record, Text

FILES = ("banner", "opening_background", "closing_background", "intro_music", "outro_music")


class HostVoiceSettings(Record):
    """Solo los ajustes que reconoce el modelo del conductor (`ELEVENLABS_MODEL_HOST`)."""

    provider: Literal["elevenlabs"] = "elevenlabs"
    voice_id: Text
    stability: float = Field(ge=0, le=1)
    similarity_boost: float = Field(ge=0, le=1)
    language_code: str = Field(pattern=r"^[a-z]{2}$")
    output_format: Literal["mp3_44100_192"]


class HostPhoto(Record):
    """Foto del conductor con fondo verde; la portada para YouTube parte de ella."""

    path: Text
    gesture: Text

    @field_validator("path")
    @classmethod
    def absolute_photo(cls, value: str) -> str:
        if not Path(value).is_absolute():
            raise ValueError("Las fotos del conductor se declaran con ruta absoluta.")
        return value


class YoutubeBrand(Record):
    schema_version: Literal[1] = 1
    channel_id: UUID
    version: int = Field(ge=1)
    # Banner de apertura y cierre, fondos de los negros de la apertura y del cierre, y la
    # música de marca de cada uno; viven fuera del motor y de los videos.
    banner: Text
    opening_background: Text
    closing_background: Text
    intro_music: Text
    outro_music: Text
    # ElevenLabs no ajusta la velocidad de esta voz; el armado acelera la del conductor
    # sin cambiar su tono.
    host_voice_tempo: float = Field(ge=1.0, le=1.5)
    host_voice: HostVoiceSettings
    # La portada para YouTube usa la primera; el orden lo decide el usuario.
    host_photos: list[HostPhoto] = Field(min_length=1)

    @field_validator(*FILES)
    @classmethod
    def absolute_file(cls, value: str) -> str:
        if not Path(value).is_absolute():
            raise ValueError("Los archivos de marca se declaran con ruta absoluta.")
        return value


def load_youtube_brand(channel_profile: Path, channel_id: UUID):
    """`canal.json` → `canal.youtube.json`; devuelve la marca y el hash de cada archivo."""
    path = absolute_root(channel_profile).with_suffix(".youtube.json")
    if not path.is_file():
        raise ValueError(f"Falta {path.name} junto al perfil del canal.")
    brand = YoutubeBrand.model_validate_json(path.read_bytes())
    if brand.channel_id != channel_id:
        raise ValueError("La marca de YouTube pertenece a otro canal.")
    hashes = {}
    for name in FILES:
        file = Path(getattr(brand, name))
        if not file.is_file():
            raise ValueError(f"Falta el archivo de marca {file}.")
        hashes[name] = hashlib.sha256(file.read_bytes()).hexdigest()
    # Las fotos no entran en los hashes del video: solo las usa la portada para YouTube.
    for photo in brand.host_photos:
        if not Path(photo.path).is_file():
            raise ValueError(f"Falta la foto del conductor {photo.path}.")
    return brand, hashes
