"""Edición humana versionada en el checkpoint final."""

from produccion.agents.executor import SimulatedExecutor
from produccion.domain.states import WorkflowState
from produccion.orchestration.engine import WorkflowEngine
from produccion.orchestration.script_amendment import adopt_manual_script


def test_manual_edit_is_adopted_and_previous_script_restored(audio_project):
    audio, root, _ = audio_project()
    engine = WorkflowEngine(audio.registry)
    production = engine.store.load(root)
    reopened = production.model_copy(deep=True)
    reopened.stage = WorkflowState.WRITING
    engine.store.save(reopened, production.revision)
    executor = SimulatedExecutor(audio.registry)
    engine.run(root, "writer", None, executor)
    engine.run(root, "validator", None, executor)
    checkpoint = engine.run(root, "claim_auditor", None, executor)
    old_id = checkpoint.active_script_id
    old_display = checkpoint.artifacts[old_id + "_lectura"]
    path = root / old_display.path
    original = path.read_bytes()
    path.write_text(path.read_text() + "Ajuste humano.\n", encoding="utf-8")

    amended = adopt_manual_script(root)

    assert amended.stage == WorkflowState.AUDITING_CLAIMS
    assert amended.script_version == checkpoint.script_version + 1
    assert amended.validator_round == checkpoint.validator_round
    assert amended.active_claim_audit_id is None
    assert path.read_bytes() == original
    new_path = root / amended.artifacts[amended.active_script_id + "_lectura"].path
    assert new_path.read_text(encoding="utf-8").endswith("Ajuste humano.\n")
    assert engine.store.verify(root)[1] == []


def test_manual_edit_before_validator_remains_in_validation(audio_project):
    audio, root, _ = audio_project()
    engine = WorkflowEngine(audio.registry)
    production = engine.store.load(root)
    reopened = production.model_copy(deep=True)
    reopened.stage = WorkflowState.WRITING
    engine.store.save(reopened, production.revision)
    executor = SimulatedExecutor(audio.registry)
    writing = engine.run(root, "writer", None, executor)
    path = root / writing.artifacts[writing.active_script_id + "_lectura"].path
    path.write_text(path.read_text() + "Precisión humana.\n", encoding="utf-8")
    amended = adopt_manual_script(root)
    assert amended.stage == WorkflowState.VALIDATING
    assert engine.next_actions(amended)[0].agent_id == "validator"
