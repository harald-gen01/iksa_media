"""Revisiones independientes, correcciones, límite y reanudación sin duplicados."""

from types import SimpleNamespace

import pytest
from production_helpers import production_flow

from produccion.integrations.thumbnail_prompt import (
    thumbnail_background_prompt,
    thumbnail_highlight,
)
from produccion.orchestration.production_targets import (
    prompt_review_required,
    review_targets,
    text_review_resource_key,
    thumbnail_resource_key,
)
from produccion.storage.authorization import artifact_document
from produccion.storage.production_reviews import current_review, rejection_count


def test_complete_production_is_stable_without_human_script_or_thumbnail_approval(tmp_path):
    engine, root, executor, runner = production_flow(tmp_path)
    state = runner.run(root, max_actions=100)
    assert state.automation.status == "complete"
    assert [a.checkpoint for a in state.approvals] == ["brief"]
    assert all(
        current_review(state, t).verdict == "APROBADO" for t in review_targets(state).values()
    )
    report = artifact_document(state, state.active_audio_quality_id)
    assert report["passed"]
    assert any(r.kind == "audio_join_manifest" for r in state.artifacts.values())
    assert all(
        r["status"] == "verified"
        for r in artifact_document(state, state.active_visual_assets_id)["resources"]
    )
    before = len(executor.requests)
    reviews = state.production_reviews.copy()
    state = runner.run(root, max_actions=100)
    assert len(executor.requests) == before and state.production_reviews == reviews
    assert engine.store.verify(root)[1] == []


@pytest.mark.parametrize("resource", ["host_segments_writer", "visual_producer"])
def test_rejected_text_goes_back_to_original_author(tmp_path, resource):
    _, root, executor, runner = production_flow(tmp_path, resource=resource)
    state = runner.run(root, max_actions=100)
    assert state.automation.status == "complete"
    corrections = [
        r for r in executor.requests if r.agent_id == resource and r.input.get("production_review")
    ]
    assert corrections and rejection_count(state, resource) == 1
    assert executor.calls[resource] == 2


def test_three_rejections_block_across_restarts(tmp_path):
    _, root, executor, runner = production_flow(
        tmp_path, resource="host_segments_writer", rejections=9
    )
    state = runner.run(root, max_actions=100)
    assert state.automation.block.code == "REVIEW_LIMIT"
    assert executor.calls["host_segments_writer"] == 3
    count = len(executor.requests)
    state = runner.run(root, max_actions=100)
    assert state.automation.block.code == "REVIEW_LIMIT" and len(executor.requests) == count


def test_revised_author_instructions_start_a_new_review_lineage(tmp_path, monkeypatch):
    _, root, _, runner = production_flow(tmp_path, resource="visual_producer", rejections=9)
    state = runner.run(root, max_actions=100)
    assert rejection_count(state, "visual_producer") == 3
    role = SimpleNamespace(instruction_sha256="f" * 64)
    monkeypatch.setattr(
        "produccion.storage.production_reviews.load_profile",
        lambda _: SimpleNamespace(roles={"visual_producer": role}),
    )
    assert rejection_count(state, "visual_producer") == 0


def test_rejected_image_keeps_original_response_and_review(tmp_path):
    engine, root, executor, runner = production_flow(tmp_path, resource="image:visual_001")
    state = runner.run(root, max_actions=100)
    assert state.automation.status == "complete"
    assert executor.calls["image:visual_001"] == 2
    assert rejection_count(state, "image:visual_001") == 1
    assert any(
        request.agent_id == "visual_producer" and request.input.get("production_review")
        for request in executor.requests
    )
    plan_target = review_targets(state)[state.active_visual_plan_id]
    assert plan_target.resource_key == "visual_producer:image:visual_001"
    assert engine.store.verify(root)[1] == []


def test_only_generative_routes_require_preproduction_review():
    assert prompt_review_required({"acquisition": "narrative_generation"})
    assert prompt_review_required({"acquisition": "generation"})
    assert not prompt_review_required({"acquisition": "deterministic_render"})
    assert not prompt_review_required({"acquisition": "source_only"})


def test_three_thumbnail_rejections_create_packaging_v2(tmp_path):
    _, root, executor, runner = production_flow(
        tmp_path, resource="thumbnail:miniatura_youtube_v001", rejections=3
    )
    state = runner.run(root, max_actions=100)
    assert state.automation.status == "complete"
    assert state.active_packaging_id == "empaque_youtube_v002"
    assert executor.calls["thumbnail:miniatura_youtube_v001"] == 3
    assert executor.calls["thumbnail:miniatura_youtube_v002"] == 1


def test_thumbnail_prompt_never_forwards_copy_or_layout_commands():
    option = {
        "thumbnail_elements": ["padres mayores", "hijo adulto", "Texto: RESCATE"],
        "thumbnail_spec": 'Resaltar “RESCATE” en amarillo.',
    }
    prompt = thumbnail_background_prompt(option, ["Miniaturas: texto enorme y fondo oscuro."])
    assert "padres mayores" in prompt and "Sin texto" in prompt and "RESCATE" not in prompt
    assert "texto enorme y fondo oscuro" in prompt
    assert thumbnail_highlight(option) == "RESCATE"


def test_existing_thumbnail_keeps_legacy_review_lineage(monkeypatch):
    state = SimpleNamespace(production_reviews={"miniatura_v001": "revision_vieja"})
    monkeypatch.setattr(
        "produccion.orchestration.production_targets.artifact_document",
        lambda *_: {"input": {"resource_key": "thumbnail"}},
    )
    assert thumbnail_resource_key(state, "miniatura_v001") == "thumbnail"


def test_visual_plan_inherits_rejected_asset_review_lineage(monkeypatch):
    state = SimpleNamespace()
    documents = {
        "plan_visual_v005": {"production_feedback_id": "revision_visual_003"},
        "revision_visual_003": {"input": {"resource_key": "image:visual_003"}},
    }
    monkeypatch.setattr(
        "produccion.orchestration.production_targets.artifact_document",
        lambda _, key: documents[key],
    )
    assert (
        text_review_resource_key(state, "visual_producer", "plan_visual_v005")
        == "visual_producer:image:visual_003"
    )
