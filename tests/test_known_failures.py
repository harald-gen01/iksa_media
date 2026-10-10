"""Una falla conocida del proveedor se cobra y se repite sin intervención."""

from autonomous_helpers import real_editorial

from produccion.orchestration.automation import AutomationRunner
from produccion.orchestration.known_failures import known_failure
from produccion.storage.consumption_documents import load_ledger


class Failed(ValueError):
    diagnostic = "ModelBehaviorError"


def failing(executor, times):
    original, calls = executor.run, []

    def run(request):
        calls.append(request)
        if len(calls) <= times:
            raise Failed("PRIVATE_REMOTE_BODY")
        return original(request)

    executor.run = run
    return calls


def test_only_known_failures_are_classified():
    assert known_failure(Failed("x"))
    assert known_failure(TimeoutError()) is None


def test_known_failure_is_charged_and_retried(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    executor = router.for_role(engine.store.load(root), "writer")
    calls = failing(executor, 1)
    state = AutomationRunner(engine, lambda _: executor).run(root, execution="real", max_actions=1)
    statuses = [a.status for a in load_ledger(state).attempts if a.agent_id == "writer"]
    assert state.stage == "VALIDATING" and len(calls) == 2
    assert statuses == ["consumed", "received"]


def test_known_failure_stops_at_the_attempt_limit(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    executor = router.for_role(engine.store.load(root), "writer")
    calls = failing(executor, 99)
    state = AutomationRunner(engine, lambda _: executor).run(root, execution="real")
    block = state.automation.block
    assert len(calls) == 3 and block.code == "UNKNOWN_EXTERNAL_RESULT"
    assert block.diagnostic == "ModelBehaviorError"
    assert "PRIVATE" not in state.model_dump_json()
