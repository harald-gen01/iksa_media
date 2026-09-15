"""Perfil persistente, independencia y compatibilidad del recorrido supervisado."""

import pytest
from profile_helpers import PAYLOAD, RoutedFake, approve_brief, profiled_project

from produccion.agents.executor import SimulatedExecutor
from produccion.orchestration.engine import WorkflowEngine
from produccion.storage.execution_profiles import ensure_profile, load_profile


def test_multiprovider_resume_and_checkpoint(tmp_path):
    engine, state, _, profile = profiled_project(tmp_path)
    router = RoutedFake(engine.registry, profile)
    engine.run(state.root, "idea_producer", PAYLOAD, router)
    state = engine.advance(state.root, router)
    assert state.stage == "AWAITING_BRIEF_APPROVAL"
    approve_brief(engine, state)
    resumed = WorkflowEngine(engine.registry)
    state = resumed.advance(state.root, RoutedFake(engine.registry, load_profile(state)))
    assert state.stage == "AWAITING_SCRIPT_APPROVAL"
    assert {task.executor for task in state.tasks.values()} == {"openai", "gemini"}
    assert [a.checkpoint for a in state.approvals] == ["brief"]
    assert resumed.store.verify(state.root)[1] == []


def test_profile_cannot_be_removed_or_edited(tmp_path):
    engine, state, _, profile = profiled_project(tmp_path)
    with pytest.raises(ValueError, match="eliminar"):
        engine.store.save(state.model_copy(update={"execution_profile_id": None}), state.revision)
    changed = profile.model_copy(deep=True)
    changed.roles["writer"].model = "different"
    with pytest.raises(ValueError, match="revisión explícita"):
        ensure_profile(state, changed, engine.store)
    ref = state.artifacts[state.execution_profile_id]
    (state.root / ref.path).write_text("{}")
    with pytest.raises(ValueError, match="modificado"):
        load_profile(state)


@pytest.mark.parametrize("change", ["simulated", "model", "instructions", "provider"])
def test_role_mismatch_fails_before_call(tmp_path, change, monkeypatch):
    engine, state, _, profile = profiled_project(tmp_path)
    executor = RoutedFake(engine.registry, profile).for_role(state, "idea_producer")
    if change == "simulated":
        executor = SimulatedExecutor(engine.registry)
    elif change == "model":
        executor.model = "other"
    elif change == "provider":
        executor.name = "gemini"
    else:
        monkeypatch.setattr(engine.registry, "instruction_hash", lambda _: "f" * 64)
    executor.run = lambda _: pytest.fail("No consumir")
    with pytest.raises(ValueError, match="perfil"):
        engine.run(state.root, "idea_producer", PAYLOAD, executor)


def test_profile_adoption_rejects_simulated_history(tmp_path):
    engine, state, _, profile = profiled_project(tmp_path, simulated=True)
    before = (state.root / "project.json").read_bytes()
    profile.execution = "real"
    with pytest.raises(ValueError):
        ensure_profile(state, profile, engine.store)
    assert before == (state.root / "project.json").read_bytes()
