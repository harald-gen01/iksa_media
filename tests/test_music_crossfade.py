"""El fundido entre pistas: la que sale se encima con la que entra."""

from types import SimpleNamespace

from produccion.domain.video_assembly import MUSIC_FADE_IN, MUSIC_FADE_OUT
from produccion.integrations.video_render import VideoRenderer


def scene(start, end):
    return SimpleNamespace(start_seconds=start, end_seconds=end)


def filters(tracks):
    renderer, calls = VideoRenderer(), []
    renderer._run = calls.append
    renderer.mix("base.mp4", tracks, "salida.mp4")
    command = calls[0]
    return command[command.index("-filter_complex") + 1].split(";")


def test_consecutive_tracks_overlap_and_the_last_one_ends_with_its_scene():
    first, second, _ = filters(
        [(scene(0, 60), "a.mp3", -3.0), (scene(60, 100), "b.mp3", 0.0)]
    )
    length = 60 + MUSIC_FADE_IN
    assert f"atrim=0:{length:.3f}" in first
    assert f"afade=t=out:st={length - MUSIC_FADE_OUT:.3f}:d={MUSIC_FADE_OUT:.3f}" in first
    assert f"afade=t=in:d={MUSIC_FADE_IN:.3f}" in second and "adelay=60000" in second
    assert "atrim=0:40.000" in second and f"st={40 - MUSIC_FADE_OUT:.3f}" in second


def test_a_track_before_a_silent_scene_is_not_extended():
    first, second, _ = filters(
        [(scene(0, 60), "a.mp3", 0.0), (scene(90, 120), "b.mp3", 0.0)]
    )
    assert "atrim=0:60.000" in first and "atrim=0:30.000" in second


def test_fades_never_exceed_half_of_a_short_scene():
    only, _ = filters([(scene(0, 4), "a.mp3", 0.0)])
    assert "afade=t=in:d=2.000" in only and "afade=t=out:st=2.000:d=2.000" in only
