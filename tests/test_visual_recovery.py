"""Interrupciones, obsolescencia y transporte explícito sin llamadas remotas."""

from types import SimpleNamespace

import pytest

from produccion.agents.executor import SimulatedExecutor
from produccion.orchestration.engine import WorkflowEngine
from produccion.orchestration.production_coordinator import ProductionCoordinator
from produccion.storage.project_store import ProjectStore


def test_commercial_coordinator_replans_after_instruction_change():
    coordinator = ProductionCoordinator.__new__(ProductionCoordinator)
    coordinator.audio = SimpleNamespace(next_action=lambda *_: None)
    coordinator.assets = SimpleNamespace(
        visual=SimpleNamespace(plan_requires_revision=lambda _: True)
    )
    state = SimpleNamespace(production_e_started=True, active_visual_plan_id="plan_visual_v001")
    assert coordinator.next_action(state, "real") == ("autor", "visual_producer")


def test_response_saved_before_commit_reused(audio_project, monkeypatch):
    audio, root, _ = audio_project()
    engine = WorkflowEngine(audio.registry)
    executor = SimulatedExecutor(audio.registry)
    attempts = root / "10_manifiestos/ejecuciones"
    previous_count = len(list(attempts.glob("*.json")))
    save = engine.store.save
    monkeypatch.setattr(engine.store, "save", lambda *a, **kw: (_ for _ in ()).throw(OSError()))
    with pytest.raises(OSError):
        engine.run(root, "visual_producer", None, executor)
    monkeypatch.setattr(engine.store, "save", save)
    monkeypatch.setattr(executor, "run", lambda _: pytest.fail("No repetir modelo"))
    state = WorkflowEngine(audio.registry).run(root, "visual_producer", None, executor)
    assert state.active_visual_plan_id
    assert len(list(attempts.glob("*.json"))) == previous_count + 1
    assert engine.store.verify(root)[1] == []


def test_preparation_journal_recovers(visual_project, monkeypatch):
    department, root, _, _ = visual_project()
    monkeypatch.setattr(department.store, "_commit", lambda *a: (_ for _ in ()).throw(OSError()))
    with pytest.raises(OSError):
        department.prepare(root)
    state = ProjectStore().recover(root)
    before = (root / "project.json").read_bytes()
    assert department.prepare(root) == state
    assert (root / "project.json").read_bytes() == before
    assert ProjectStore().verify(root)[1] == []


def test_changed_cuts_block_and_instructions_create_revision(visual_project, monkeypatch):
    department, root, engine, executor = visual_project()
    state = department.store.load(root)
    path = root / state.artifacts["corte_001"].path
    original = path.read_bytes()
    path.write_bytes(b"cambio manual")
    with pytest.raises(ValueError, match="modificados"):
        department.prepare(root)
    path.write_bytes(original)
    monkeypatch.setattr(department.registry, "instruction_hash", lambda _: "f" * 64)
    with pytest.raises(ValueError, match="instrucciones visuales"):
        department.prepare(root)
    revised = engine.run(root, "visual_producer", None, executor)
    assert revised.visual_plan_version == 2
    assert revised.active_visual_plan_id == "plan_visual_v002"
    assert "plan_visual_v001" in revised.artifacts
    assert (root / revised.artifacts["plan_visual_v001"].path).exists()


@pytest.mark.parametrize("real", [False, True])
def test_mixed_executor_rejected_before_call(audio_project, real, monkeypatch):
    audio, root, _ = audio_project(real=real)
    engine = WorkflowEngine(audio.registry)
    executor = SimulatedExecutor(audio.registry)
    if not real:
        executor.name, executor.model = "openai", "test-model"
    monkeypatch.setattr(executor, "run", lambda _: pytest.fail("No llamar proveedor"))
    with pytest.raises(ValueError, match="mezclan"):
        engine.run(root, "visual_producer", None, executor)


def test_unknown_result_requires_explicit_retry(audio_project, monkeypatch):
    audio, root, _ = audio_project(real=True)
    engine = WorkflowEngine(audio.registry)
    executor = SimulatedExecutor(audio.registry)
    executor.name, executor.model = "openai", "test-model"
    monkeypatch.setattr(executor, "run", lambda _: (_ for _ in ()).throw(RuntimeError("secret")))
    with pytest.raises(ValueError, match="sin resultado válido"):
        engine.run(root, "visual_producer", None, executor)
    monkeypatch.setattr(executor, "run", lambda _: pytest.fail("No reintentar sin autorización"))
    with pytest.raises(ValueError, match="reintentar"):
        engine.run(root, "visual_producer", None, executor)


def test_arbitrary_or_stale_input_cannot_open_visual(audio_project):
    audio, root, _ = audio_project(cut=False)
    engine = WorkflowEngine(audio.registry)
    executor = SimulatedExecutor(audio.registry)
    with pytest.raises(ValueError, match="cortes crear"):
        engine.run(root, "visual_producer", None, executor)
    audio.cut(root)
    state = engine.store.load(root)
    payload = engine.build_payload(state, "visual_producer")
    request = engine.prepare(state, "visual_producer", payload, executor)
    result = executor.run(request)
    saved = engine.store.save(state.model_copy(update={"title": "Revisión nueva"}), state.revision)
    with pytest.raises(ValueError, match="obsoleta"):
        engine.apply_result(saved, request, result)
    payload["script"]["content"] = "no aprobado"
    with pytest.raises(ValueError, match="artefactos vigentes"):
        engine.run(root, "visual_producer", payload, executor)
