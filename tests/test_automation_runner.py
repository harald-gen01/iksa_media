"""Reanudación desde manifiestos nuevos, checkpoint y bloqueos económicos."""

from autonomous_helpers import real_editorial
from commercial_helpers import commercial_flow
from consumption_helpers import policy

from produccion.orchestration.automation import AutomationRunner
from produccion.orchestration.engine import WorkflowEngine
from produccion.storage.consumption_documents import load_ledger


def test_simulated_brief_authorization_and_action_limit_resume(tmp_path):
    engine, root, executor = commercial_flow(tmp_path)
    runner = AutomationRunner(engine, lambda _: executor)
    state = runner.run(root, max_actions=1)
    assert state.automation.reason == "ACTION_LIMIT" and state.stage == "WRITING"
    authorization = state.artifacts["autorizacion_" + state.active_brief_id]
    assert authorization.kind == "automatic_brief_authorization"
    for _ in range(4):
        runner = AutomationRunner(WorkflowEngine(engine.registry), lambda _: executor)
        state = runner.run(root, max_actions=1)
        assert state.automation.reason == "ACTION_LIMIT"
    state = runner.run(root, max_actions=100)
    assert state.stage == "READY_FOR_EDIT" and state.active_cuts_id
    assert state.automation.status == "complete"
    assert not state.approvals
    assert not state.consumption_ledger_id


def test_real_budget_block_resumes_after_explicit_increase(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    policy(root, openai_calls=4)
    runner = AutomationRunner(engine, lambda _: router)
    state = runner.run(root, execution="real")
    assert state.automation.block.code == "BUDGET_EXHAUSTED"
    assert state.automation.action == "writer" and state.stage == "WRITING"
    policy(root, openai_calls=5)
    runner = AutomationRunner(WorkflowEngine(engine.registry), lambda _: router)
    state = runner.run(root, execution="real")
    assert state.stage == "PRODUCTION" and state.active_cuts_id
    assert load_ledger(state).spent("openai_calls") == 5
    assert load_ledger(state).spent("gemini_calls") == 2
    assert [r.agent_id for r in router.requests] == [
        "idea_producer",
        "research_producer",
        "writer",
        "validator",
        "claim_auditor",
    ]


def test_missing_credentials_blocks_without_reservation_and_recovers(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)

    def missing(_):
        raise ValueError("SECRET_CREDENTIAL_SHOULD_NOT_APPEAR")

    state = AutomationRunner(engine, missing).run(root, execution="real")
    assert state.automation.block.code == "CONFIGURATION_REQUIRED"
    assert "SECRET" not in state.model_dump_json()
    assert len(load_ledger(state).attempts) == 2
    state = AutomationRunner(engine, lambda _: router).run(root, execution="real", max_actions=1)
    assert state.stage == "VALIDATING"


def test_execution_switch_does_not_consume(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    state = AutomationRunner(engine, lambda _: router).run(root, execution="simulada")
    assert state.automation.block.code == "EXECUTION_MISMATCH"
    assert len(router.requests) == 2
