"""El perfil de YouTube exige que existan las fotos del conductor."""

import json
from uuid import uuid4

import pytest

from produccion.domain.youtube_brand import FILES, load_youtube_brand


def test_missing_host_photo_is_rejected(tmp_path):
    channel = uuid4()
    for name in FILES:
        (tmp_path / name).write_bytes(b"marca")
    voice = {"voice_id": "VOZ", "stability": 0.5, "similarity_boost": 1.0}
    voice |= {"language_code": "es", "output_format": "mp3_44100_192"}
    profile = {"channel_id": str(channel), "version": 1, "host_voice_tempo": 1.1}
    profile |= {name: str(tmp_path / name) for name in FILES} | {"host_voice": voice}
    profile["host_photos"] = [{"path": str(tmp_path / "yo.jpg"), "gesture": "serio"}]
    (tmp_path / "canal.youtube.json").write_text(json.dumps(profile))
    with pytest.raises(ValueError, match="Falta la foto del conductor"):
        load_youtube_brand(tmp_path / "canal.json", channel)
    (tmp_path / "yo.jpg").write_bytes(b"foto")
    brand, hashes = load_youtube_brand(tmp_path / "canal.json", channel)
    assert brand.host_photos[0].gesture == "serio" and set(hashes) == set(FILES)
