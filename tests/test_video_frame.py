"""Línea de tiempo del video completo: orden, difuminados, duraciones y capítulos."""

from types import SimpleNamespace

import pytest

from produccion.domain.video_assembly import FPS, Scene
from produccion.domain.video_frame import layout, pieces, shifted_scenes


def test_opening_and_closing_follow_the_channel_timeline():
    brand = SimpleNamespace(
        banner="banner.jpg", opening_background="negro.png", closing_background="negro_final.png"
    )
    clips, frames = layout(
        pieces(brand, "portada.png", ("intro.png", 10.0), ("outro.png", 8.0)),
        content_frames=10 * FPS,
    )
    assert [c.name for c in clips] == [
        "banner",
        "negro",
        "portada",
        "negro",
        "intro",
        "negro",
        "contenido",
        "negro",
        "outro",
        "negro",
        "banner",
    ]
    # Del intro al negro el corte es directo; todo lo demás se difumina en 0.5 s.
    assert [c.fade_in for c in clips] == [0, 0.5, 0.5, 0.5, 0.5, 0, 0.5, 0.5, 0.5, 0.5, 0.5]
    assert [c.motion for c in clips if c.name in ("banner", "portada")] == [
        "zoom_in",
        "zoom_out",
        "zoom_in",
    ]
    content = clips[6]
    # Banner 1 + negro 0.7 + portada 2 + negro 0.7 + intro (0.5 + 10 + 0.3) + negro 0.7,
    # menos la mitad del difuminado de entrada al contenido.
    assert content.start_frame / FPS == pytest.approx(15.9 - 0.25, abs=1 / FPS)
    assert content.frames == 10 * FPS
    # El cierre: negro 0.7 + outro (0.5 + 8 + 0.3) + negro 0.7 + banner 1, más la mitad
    # del fundido final a negro.
    assert frames / FPS == pytest.approx(15.9 + 10 - 0.5 + 11.2 + 0.25, abs=2 / FPS)
    scenes = [
        Scene(number=1, scene_id="escena_001", cut_ids=["c1"], start_seconds=1, end_seconds=4),
        Scene(number=2, scene_id="escena_002", cut_ids=["c2"], start_seconds=4, end_seconds=9),
    ]
    moved = shifted_scenes(scenes, content.start_frame / FPS, frames / FPS)
    assert moved[0].start_seconds == 0
    assert moved[1].start_seconds == pytest.approx(4 + content.start_frame / FPS)
    assert moved[-1].end_seconds == frames / FPS
