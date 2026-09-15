"""Procedencia de recibos y bloqueos factuales antes de la promoción."""

import pytest
from autonomous_helpers import real_editorial

from produccion.domain.automation import AutomationFailure
from produccion.domain.source_retrieval import SourceRetrieval
from produccion.orchestration.automation import AutomationRunner
from produccion.storage.consumption_documents import load_ledger


def test_direct_result_cannot_bypass_consumption_receipt(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    state = engine.store.load(root)
    executor = router.for_role(state, "writer")
    request = engine.prepare(state, "writer", engine.build_payload(state, "writer"), executor)
    result = executor.run(request)
    with pytest.raises(AutomationFailure) as error:
        engine.apply_result(state, request, result)
    assert error.value.block.code == "RECEIPT_REQUIRED"


def test_source_failure_blocks_audit_then_retries_within_policy(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    original = router.for_role
    inaccessible = [True]

    def for_role(state, role):
        executor = original(state, role)
        run = executor.run

        def execute(request):
            result = run(request)
            if role == "claim_auditor" and inaccessible[0]:
                result.output["claims"][0]["verdict"] = "FUENTE_INACCESIBLE"
                result.output["overall_verdict"] = "RECHAZADO"
                result.source_retrievals = [
                    SourceRetrieval(url="https://example.invalid/demo", status="failed")
                ]
            return result

        executor.run = execute
        return executor

    router.for_role = for_role
    runner = AutomationRunner(engine, lambda _: router)
    state = runner.run(root, execution="real")
    assert state.stage == "AUDITING_CLAIMS" and state.validator_round == 1
    assert state.automation.block.code == "SOURCE_INACCESSIBLE"
    assert state.automation.block.attempt_id
    assert state.active_promotion_id is None
    inaccessible[0] = False
    state = runner.run(root, execution="real")
    assert state.stage == "PRODUCTION" and state.active_promotion_id
    assert load_ledger(state).spent("gemini_calls") == 3
    assert len([r for r in router.requests if r.agent_id == "writer"]) == 1


def test_modified_artifact_records_block_without_rewriting_it(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    state = engine.store.load(root)
    path = root / state.artifacts[state.active_brief_id + "_lectura"].path
    edited = path.read_text() + "Edición externa.\n"
    path.write_text(edited)
    state = AutomationRunner(engine, lambda _: router).run(root, execution="real")
    assert state.automation.block.code == "INTEGRITY_ERROR"
    assert path.read_text() == edited
    assert len(router.requests) == 2
