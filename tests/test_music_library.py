"""Biblioteca de audio: guarda cada pista generada una vez, con su metadata."""

import json

import pytest
from music_helpers import FakeLyria, allow, deliver

from produccion.config import system_root
from produccion.orchestration.idea_production import ProductionDefaults, save_defaults
from produccion.orchestration.music_library import library_root, sync_library
from produccion.video_cli import assemble_video


@pytest.fixture
def delivered(tmp_path):
    return deliver(tmp_path)


def test_generated_tracks_reach_the_library_once_with_metadata(delivered, tmp_path):
    store, _, root, manifest, voice, _ = delivered
    allow(store, root, 16)
    library = tmp_path / "biblioteca"
    state, _, mix, notes = assemble_video(root, "lyria", FakeLyria(voice), library)
    assert notes == [f"Biblioteca de audio: {len(manifest.scenes)} pista(s) nueva(s)."]
    sha = mix.tracks[0].sha256
    assert (library / f"pistas/{sha}.mp3").read_bytes() == voice
    meta = json.loads((library / f"pistas/{sha}.json").read_text())
    assert meta["origin"] == "generada" and meta["model"] == "lyria-prueba"
    assert meta["project_id"] == str(state.project_id) and meta["scene_id"] == "escena_001"
    assert "no vocals" in meta["prompt"] and meta["duration_seconds"] > 0
    assert meta["guide_id"] == state.active_music_id and meta["atmosphere"] and meta["energy"]
    assert assemble_video(root, "lyria", FakeLyria(voice), library)[3] == []
    assert sync_library(store, store.load(root), library) == []


def test_a_replaced_track_and_own_tracks_never_reach_the_library(delivered, tmp_path):
    store, _, root, manifest, voice, _ = delivered
    allow(store, root, 16)
    assemble_video(root, "lyria", FakeLyria(voice))
    track = root / f"07_musica/{manifest.scenes[0].scene_id}_pista.mp3"
    track.write_bytes(voice + b"otra pista del usuario")
    assert sync_library(store, store.load(root), tmp_path / "biblioteca") == []
    assert list((tmp_path / "biblioteca/pistas").iterdir()) == []


def test_the_library_cannot_live_inside_the_engine(tmp_path):
    with pytest.raises(ValueError, match="repositorio"):
        library_root(system_root() / "biblioteca")
    defaults = ProductionDefaults(
        projects_root=tmp_path, channel_profile=tmp_path / "canal.json", audience_context="z",
        audio_library=system_root() / "biblioteca",
    )
    with pytest.raises(ValueError, match="repositorio"):
        save_defaults(defaults, tmp_path / "config.json")
