"""Contratos visibles: GeminiFlow, música pendiente y YouTube sin publicación."""

import json

import pytest
from pydantic import ValidationError

from produccion.agents.hito7_simulated import result
from produccion.domain.hito7 import HostOutput, MetadataOutput, MusicOutput, PackagingOutput
from produccion.domain.output_rejection import OutputRejected
from produccion.orchestration.engine import WorkflowEngine
from produccion.orchestration.hito7 import Hito7Coordinator


def output(root, state, key, model):
    document = json.loads((root / state.artifacts[key].path).read_text())
    return model.model_validate(document["output"])


def test_host_text_is_exact_geminiflow_source_and_videos_pending(hito7_project):
    _, root, engine, _ = hito7_project()
    state = engine.store.load(root)
    host = output(root, state, state.active_host_segments_id, HostOutput)
    view = (root / state.artifacts[state.active_host_segments_id + "_lectura"].path).read_text()
    for segment in (host.intro, *host.camera_segments, host.outro):
        assert view.count(segment.spoken_text) == 1
        assert segment.spoken_text in view
        assert state.artifacts[f"video_{segment.segment_id}"].status == "pending"
        assert not (root / state.artifacts[f"video_{segment.segment_id}"].path).exists()
    assert not host.intro.linked_cut_ids and not host.outro.linked_cut_ids
    assert host.camera_segments[0].linked_cut_ids == ["corte_002"]
    assert state.cut_ids == ["corte_001", "corte_002", "corte_003"]


@pytest.mark.parametrize("segment", ["intro", "outro"])
def test_host_blocks_follow_the_style_manual(hito7_project, segment):
    registry, root, engine, _ = hito7_project()
    assert registry.get("host_segments_writer").contract_version == 4
    state = engine.store.load(root)
    data = output(root, state, state.active_host_segments_id, HostOutput).model_dump()
    data[segment]["estimated_seconds"] = 20
    HostOutput.model_validate(data)
    data[segment]["estimated_seconds"] = 21
    with pytest.raises(ValueError):
        HostOutput.model_validate(data)
    data[segment]["estimated_seconds"] = 20
    coordinator = Hito7Coordinator(registry, engine.store)
    closing = data[segment]["spoken_text"].split()[-1]
    for text, code in ((" ".join(["palabra"] * 55 + [closing]), "host_too_many_words"),
                       ("Un bloque sin su cierre fijo.", "host_closing_missing")):
        data[segment]["spoken_text"] = text
        with pytest.raises(OutputRejected, match=code):
            coordinator.validate(state, "host_segments_writer", data)


def test_intro_without_image_prompt_is_rejected(hito7_project):
    _, root, engine, _ = hito7_project()
    state = engine.store.load(root)
    data = output(root, state, state.active_host_segments_id, HostOutput).model_dump()
    data["intro"]["image_prompt"] = None
    with pytest.raises(ValidationError, match="image_prompt"):
        HostOutput.model_validate(data)


def test_music_partitions_cuts_and_selection_is_empty(hito7_project):
    _, root, engine, _ = hito7_project()
    state = engine.store.load(root)
    music = output(root, state, state.active_music_id, MusicOutput)
    assert [cut for scene in music.scenes for cut in scene.cut_ids] == state.cut_ids
    assert [scene.scene_id for scene in music.scenes] == ["escena_001", "escena_002"]
    view = (root / state.artifacts[state.active_music_id + "_lectura"].path).read_text()
    assert "| escena_001 |  |  |  |  |" in view
    assert "Biblioteca de audio de YouTube" in view
    assert not any(
        a.kind == "music_track" and a.status != "pending" for a in state.artifacts.values()
    )


def test_packaging_feeds_metadata_without_third_approval(hito7_project):
    _, root, engine, _ = hito7_project()
    state = engine.store.load(root)
    packaging = output(root, state, state.active_packaging_id, PackagingOutput)
    metadata = output(root, state, state.active_metadata_id, MetadataOutput)
    assert packaging.primary.title != packaging.primary.thumbnail_text
    assert metadata.chapters == []
    assert 200 <= len(metadata.description) <= 400
    data = metadata.model_dump()
    for length in (199, 401):
        with pytest.raises(ValidationError):
            MetadataOutput.model_validate({**data, "description": "x" * length})
    assert state.artifacts["miniatura_youtube_v001"].status == "pending"
    assert not (root / "09_empaque_youtube/miniatura_v001.png").exists()
    assert len(state.approvals) == 2
    assert state.stage.value == "PRODUCTION"
    assert engine.store.verify(root)[1] == []
    assert all(task.agent_id != "production_packager" for task in state.tasks.values())


@pytest.mark.parametrize("field", ["title", "thumbnail_text", "thumbnail_elements"])
def test_packaging_enforces_mobile_limits(field):
    data = result("packaging_producer", {}).model_dump()
    data["primary"][field] = {
        "title": "x" * 61,
        "thumbnail_text": "uno dos tres cuatro cinco",
        "thumbnail_elements": ["uno", "dos", "tres", "cuatro"],
    }[field]
    with pytest.raises(ValueError):
        PackagingOutput.model_validate(data)


def test_changed_packaging_instructions_create_v2(hito7_project, monkeypatch):
    registry, root, engine, executor = hito7_project(complete=False)
    first = engine.run(root, "packaging_producer", None, executor)
    original = registry.instruction_hash
    monkeypatch.setattr(
        registry,
        "instruction_hash",
        lambda role: "f" * 64 if role == "packaging_producer" else original(role),
    )
    second = engine.run(root, "packaging_producer", None, executor)
    assert first.active_packaging_id == "empaque_youtube_v001"
    assert second.active_packaging_id == "empaque_youtube_v002"
    assert (root / "09_empaque_youtube/empaque_v001.json").is_file()


def test_each_output_has_provenance_and_readable_view(hito7_project):
    _, root, engine, _ = hito7_project()
    state = engine.store.load(root)
    for key in (
        state.active_host_segments_id,
        state.active_music_id,
        state.active_packaging_id,
        state.active_metadata_id,
    ):
        document = json.loads((root / state.artifacts[key].path).read_text())
        assert document["request_id"] in state.tasks
        assert document["agent_id"] == state.artifacts[key].producer
        assert document["executor"] == "simulated" and document["model"] is None
        assert len(document["instruction_sha256"]) == 64
        assert (root / state.artifacts[key + "_lectura"].path).is_file()


def test_simulation_outputs_do_not_claim_external_work(audio_project):
    audio, root, _ = audio_project()
    engine = WorkflowEngine(audio.registry)
    state = engine.store.load(root)
    for role, model in (
        ("host_segments_writer", HostOutput),
        ("music_producer", MusicOutput),
        ("packaging_producer", PackagingOutput),
    ):
        payload = engine.build_payload(state, role)
        model.model_validate(result(role, payload).model_dump())
