"""Los tres modos de música: ninguna, pistas propias o pistas generadas."""

import pytest
from music_helpers import FakeLyria, allow, deliver

from produccion.orchestration.idea_production import ProductionDefaults
from produccion.video_cli import assemble_video


@pytest.fixture
def delivered(tmp_path):
    return deliver(tmp_path)


def test_default_mode_is_no_music():
    defaults = ProductionDefaults(projects_root="/x", channel_profile="/y", audience_context="z")
    assert defaults.music == "ninguna"
    with pytest.raises(ValueError):
        ProductionDefaults(
            projects_root="/x", channel_profile="/y", audience_context="z", music="radio"
        )


def test_without_music_only_the_base_video_is_delivered(delivered):
    _, _, root, manifest, voice, _ = delivered
    state, base, mix, notes = assemble_video(root)
    assert (mix, notes) == (None, []) and base.output_path == manifest.output_path
    (root / f"07_musica/{manifest.scenes[0].scene_id}_pista.mp3").write_bytes(voice)
    _, _, mix, notes = assemble_video(root, "ninguna")
    assert mix is None and "--musica propia" in notes[0]
    with pytest.raises(ValueError, match="ninguna"):
        assemble_video(root, "radio")


def test_own_tracks_are_mixed_and_marked_as_contributed(delivered):
    store, _, root, manifest, voice, _ = delivered
    (root / f"07_musica/{manifest.scenes[0].scene_id}_pista.mp3").write_bytes(voice)
    state, _, mix, notes = assemble_video(root, "propia")
    assert notes == [] and [t.origin for t in mix.tracks] == ["aportada"]
    assert (root / mix.output_path).name == "contenido_musica_v001.mp4"
    assert store.verify(root)[1] == []


def test_lyria_generates_then_mixes_and_marks_tracks_as_generated(delivered):
    store, _, root, manifest, voice, runner = delivered
    _, _, mix, notes = assemble_video(root, "lyria")
    assert mix is None and notes == ["Ejecución simulada: no se genera música."]
    allow(store, root, 16)
    lyria = FakeLyria(voice)
    _, base, mix, notes = assemble_video(root, "lyria", lyria)
    assert notes == [] and len(lyria.prompts) == len(manifest.scenes)
    assert {t.origin for t in mix.tracks} == {"generada"} and mix.silent_scenes == []
    assert (root / base.output_path).is_file() and (root / mix.output_path).is_file()
    again = assemble_video(root, "lyria", lyria)
    assert again[2] == mix and len(lyria.prompts) == len(manifest.scenes)
    assert store.verify(root)[1] == []
    assert runner.run(root, max_actions=100).automation.status == "complete"


def test_lyria_without_quota_reports_the_scene_and_keeps_the_base_video(delivered):
    _, _, root, manifest, voice, _ = delivered
    _, base, mix, notes = assemble_video(root, "lyria", FakeLyria(voice))
    assert mix is None and (root / base.output_path).is_file()
    assert notes == [f"{s.scene_id} quedó sin pista: POLICY_REQUIRED" for s in manifest.scenes]
