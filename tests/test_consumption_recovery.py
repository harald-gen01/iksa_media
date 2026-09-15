"""Una caída o un cambio de revisión no debe duplicar llamadas pagadas."""

import pytest
from autonomous_helpers import real_editorial
from consumption_helpers import policy

from produccion.domain.automation import AutomationFailure
from produccion.orchestration.automation import AutomationRunner
from produccion.orchestration.consumption_resolution import resolve_consumption
from produccion.orchestration.engine import WorkflowEngine
from produccion.storage.consumption_documents import load_ledger


def test_received_result_survives_interruption_and_operational_revisions(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    with monkeypatch.context() as patch:
        patch.setattr(engine, "apply_result", lambda *_: (_ for _ in ()).throw(OSError("crash")))
        with pytest.raises(OSError):
            engine.run(root, "writer", None, router)
    state = engine.store.load(root)
    assert load_ledger(state).attempts[-1].status == "received"
    assert len(router.requests) == 3
    policy(root, openai_calls=5)
    runner = AutomationRunner(WorkflowEngine(engine.registry), lambda _: router)
    state = runner.run(root, execution="real", max_actions=1, retry=True)
    assert state.stage == "VALIDATING"
    assert len(router.requests) == 3
    assert load_ledger(state).spent("openai_calls") == 5


def test_unknown_cannot_retry_even_after_policy_change(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    executor = router.for_role(engine.store.load(root), "writer")
    calls = []

    def timeout(request):
        calls.append(request)
        raise TimeoutError("PRIVATE_REMOTE_BODY")

    executor.run = timeout
    runner = AutomationRunner(engine, lambda _: executor)
    state = runner.run(root, execution="real")
    attempt = load_ledger(state).attempts[-1]
    assert attempt.status == "uncertain"
    assert "PRIVATE" not in state.model_dump_json()
    policy(root, openai_calls=100)
    state = runner.run(root, execution="real", retry=True)
    assert state.automation.block.code == "UNKNOWN_EXTERNAL_RESULT" and len(calls) == 1
    resolve_consumption(
        root, attempt.attempt_id, "not_sent", "prueba", "Transporte local sin envío"
    )
    state = AutomationRunner(engine, lambda _: router).run(root, execution="real", max_actions=1)
    assert state.stage == "VALIDATING"
    assert load_ledger(state).spent("openai_calls") == 5


def test_reserved_crash_is_blocking_without_a_second_call(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    executor = router.for_role(engine.store.load(root), "writer")
    executor.run = lambda *_: (_ for _ in ()).throw(KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        engine.run(root, "writer", None, executor)
    state = engine.store.load(root)
    assert load_ledger(state).attempts[-1].status == "reserved"
    with pytest.raises(AutomationFailure) as error:
        engine.run(root, "writer", None, router, retry=True)
    assert error.value.block.code == "UNKNOWN_EXTERNAL_RESULT"
    assert len(router.requests) == 2


def test_received_journal_recovers_without_network(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    original = engine.store._commit

    def interrupt(root, transaction):
        if any(
            a.kind == "consumption_receipt" and a.path in transaction.files
            for a in transaction.state.artifacts.values()
        ):
            raise OSError("receipt interrupted")
        return original(root, transaction)

    with monkeypatch.context() as patch:
        patch.setattr(engine.store, "_commit", interrupt)
        with pytest.raises(OSError):
            engine.run(root, "writer", None, router)
    engine.store.recover(root)
    state = engine.run(root, "writer", None, router)
    assert state.stage == "VALIDATING" and len(router.requests) == 3
