"""Revisión explícita: invalidación selectiva y reanudación sin sobrescribir historia."""

import pytest
from profile_helpers import PAYLOAD, RoutedFake, approve_brief, profiled_project

from produccion.domain.models import ArtifactRecord
from produccion.domain.states import WorkflowState
from produccion.orchestration.profile_revision import invalidate_profile
from produccion.storage.execution_profiles import load_profile, stage_profile


def revise(engine, state, role):
    old = load_profile(state)
    profile = old.model_copy(deep=True)
    profile.roles[role].model = "revised-model"
    profile.version += 1
    profile.previous_id = state.execution_profile_id
    profile.revised_by, profile.reason = "usuario", "Revisión de modelo"
    candidate = state.model_copy(deep=True)
    invalidate_profile(state, candidate, old, profile)
    files = stage_profile(candidate, profile)
    return engine.store.save(candidate, state.revision, generated_files=files), profile


@pytest.mark.parametrize("role", ["writer", "validator", "claim_auditor"])
def test_editorial_revision_preserves_files_and_resumes(tmp_path, role):
    engine, state, _, profile = profiled_project(tmp_path)
    router = RoutedFake(engine.registry, profile)
    engine.run(state.root, "idea_producer", PAYLOAD, router)
    approve_brief(engine, engine.advance(state.root, router))
    state = engine.advance(state.root, router)
    before = {a.path: (state.root / a.path).read_bytes() for a in state.artifacts.values()}
    brief = state.active_brief_id
    revised, profile = revise(engine, state, role)
    assert revised.active_brief_id == brief
    assert revised.validator_round == state.validator_round
    resumed = engine.advance(state.root, RoutedFake(engine.registry, profile))
    assert resumed.stage == "AWAITING_SCRIPT_APPROVAL"
    assert all((state.root / path).read_bytes() == data for path, data in before.items())
    assert engine.store.verify(state.root)[1] == []


def test_future_role_revision_does_not_invalidate_completed_idea(tmp_path):
    engine, state, _, profile = profiled_project(tmp_path)
    state = engine.run(state.root, "idea_producer", PAYLOAD, RoutedFake(engine.registry, profile))
    revised, _ = revise(engine, state, "metadata_producer")
    assert revised.active_idea_id == state.active_idea_id
    assert revised.tasks == state.tasks and revised.stage == state.stage


def test_revision_cannot_keep_obsolete_diagnosis(tmp_path):
    engine, state, _, profile = profiled_project(tmp_path)
    router = RoutedFake(engine.registry, profile)
    engine.run(state.root, "idea_producer", PAYLOAD, router)
    approve_brief(engine, engine.advance(state.root, router))
    state = engine.advance(state.root, router)
    profile.version += 1
    profile.previous_id = state.execution_profile_id
    profile.roles["validator"].model = "different"
    candidate = state.model_copy(deep=True)
    files = stage_profile(candidate, profile)
    with pytest.raises(ValueError, match="invalidar exactamente"):
        engine.store.save(candidate, state.revision, generated_files=files)


def test_pending_visual_assets_do_not_rewind_script(tmp_path):
    _, state, _, old = profiled_project(tmp_path)
    state.stage = WorkflowState.PRODUCTION
    state.active_cuts_id = "cortes_v001"
    state.active_audio_id = "audio_v001"
    state.active_visual_plan_id = "plan_visual_v001"
    state.active_visual_assets_id = "visuales_v001"
    state.artifacts["visual_001"] = ArtifactRecord(
        kind="visual_asset",
        path="06_visuales/visual_001.png",
        version=1,
        status="pending",
        producer="visual_asset_producer",
    )
    profile = old.model_copy(deep=True)
    profile.roles["visual_producer"].instruction_sha256 = "b" * 64
    profile.roles["visual_asset_producer"].instruction_sha256 = "a" * 64
    candidate = state.model_copy(deep=True)

    invalidate_profile(state, candidate, old, profile)

    assert candidate.stage == WorkflowState.PRODUCTION
    assert candidate.active_cuts_id == "cortes_v001"
    assert candidate.active_audio_id == "audio_v001"
    assert candidate.active_visual_plan_id is None
    assert candidate.active_visual_assets_id is None
