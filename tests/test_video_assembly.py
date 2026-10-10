"""El video base se arma solo con reglas fijas de movimiento, escenas y música."""

import shutil

import pytest
from production_helpers import production_flow

from produccion.domain.video_assembly import FPS, scene_marks, timecode, timeline
from produccion.integrations.video_render import VideoRenderer
from produccion.orchestration.video_assembly import VideoAssembler
from produccion.orchestration.video_music import mix_music

CUTS = [f"c{n}" for n in range(1, 8)]
PLAN = [
    {"visual_id": "v1", "cut_ids": ["c1"], "type": "Escena realista"},
    {"visual_id": "v2", "cut_ids": ["c2"], "type": "Visual explicativo"},
    {"visual_id": "v3", "cut_ids": ["c3"], "type": "Escena realista"},
    {"visual_id": "v4", "cut_ids": ["c4", "c5", "c6"], "type": "Escena realista"},
    {"visual_id": "v5", "cut_ids": ["c7"], "type": "Escena realista"},
]


def test_motion_rules_and_frame_counts_without_drift():
    durations = dict.fromkeys(CUTS, 1.0 / 3)
    rows = timeline(CUTS, durations, PLAN)
    assert [row["motion"] for row in rows] == [
        "zoom_in", "static", "zoom_out", "zoom_in", "zoom_out", "zoom_in", "zoom_out",
    ]
    assert sum(row["frames"] for row in rows) == round(len(CUTS) / 3 * FPS)
    with pytest.raises(ValueError, match="no cubre"):
        timeline(CUTS, durations, PLAN[:-1])
    with pytest.raises(ValueError, match="más de un visual"):
        timeline(CUTS, durations, [*PLAN, PLAN[0]])


def test_scene_marks_follow_the_narration_clock():
    durations = dict(zip(CUTS, [10, 5, 5, 20, 4, 6, 10], strict=True))
    scenes = [
        {"scene_id": "escena_001", "cut_ids": ["c1", "c2"], "atmosphere": "Sobria"},
        {"scene_id": "escena_002", "cut_ids": ["c3", "c4", "c5", "c6", "c7"]},
    ]
    first, second = scene_marks(CUTS, durations, scenes)
    assert (first.start_seconds, first.end_seconds) == (0, 15)
    assert (second.start_seconds, second.end_seconds) == (15, 60)
    assert timecode(75.5) == "01:15.500"


def test_base_video_is_assembled_once_and_music_is_mixed_when_present(tmp_path):
    engine, root, _, runner = production_flow(tmp_path)
    state = runner.run(root, max_actions=100)
    assert state.stage == "READY_FOR_EDIT"
    renderer = VideoRenderer()
    assembler = VideoAssembler(engine.store, renderer)
    state, manifest = assembler.assemble(root)
    video = root / manifest.output_path
    assert video.name == "video_base_v001.mp4" and video.stat().st_size > 1000
    assert len(manifest.segments) == len(state.cut_ids)
    assert renderer.media.duration(video) == pytest.approx(manifest.duration_seconds, abs=0.05)
    guide = (root / "video_final/escenas_v001.md").read_text()
    assert "07_musica/" in guide and "| Corte |" in guide
    again, same = assembler.assemble(root)
    assert again.revision == state.revision and same == manifest

    assert mix_music(engine.store, renderer, root)[1] is None
    scene = manifest.scenes[0]
    voice = root / manifest.segments[0].audio_path
    shutil.copy(voice, root / f"07_musica/{scene.scene_id}_pista.mp3")
    state, mix = mix_music(engine.store, renderer, root)
    assert (root / mix.output_path).name == "video_musica_v001.mp4"
    assert [t.scene_id for t in mix.tracks] == [scene.scene_id]
    assert mix.silent_scenes == [s.scene_id for s in manifest.scenes[1:]]
    assert mix_music(engine.store, renderer, root)[0].revision == state.revision
    assert engine.store.verify(root)[1] == []
    assert runner.run(root, max_actions=100).automation.status == "complete"
