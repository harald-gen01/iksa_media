"""El auditor no puede saltarse ninguna oración del guion."""

from autonomous_helpers import real_editorial

from produccion.orchestration.automation import AutomationRunner
from produccion.orchestration.claim_coverage import sentences, uncovered_sentences
from produccion.orchestration.known_failures import retryable_output
from produccion.storage.consumption_documents import load_ledger

SCRIPT = (
    "SpaceX es una empresa privada y no revela sus costos.\n\n"
    "En 2026 registró 31.5 millones. ¿Qué significa eso? Veamos."
)


def test_script_is_split_into_stable_sentences_keeping_decimals():
    assert [(s[0], s[3]) for s in sentences(SCRIPT)] == [
        ("o001", "SpaceX es una empresa privada y no revela sus costos."),
        ("o002", "En 2026 registró 31.5 millones."),
        ("o003", "¿Qué significa eso?"),
        ("o004", "Veamos."),
    ]
    assert all(SCRIPT[start:end] == text for _, start, end, text in sentences(SCRIPT))


def test_a_sentence_is_covered_only_when_quoted_whole_or_declared_narrative():
    first = "SpaceX es una empresa privada y no revela sus costos"
    whole = [first, "En 2026 registró 31.5 millones."]
    assert uncovered_sentences(SCRIPT, whole, ["o003", "o004"]) == []
    assert uncovered_sentences(SCRIPT, whole, []) == ["o003", "o004"]
    partial = ["no revela sus costos", "En 2026 registró 31.5 millones."]
    assert uncovered_sentences(SCRIPT, partial, ["o003", "o004"]) == ["o001"]
    assert uncovered_sentences(SCRIPT, [SCRIPT], []) == []


def test_only_correctable_violations_are_retryable():
    error = ValueError("x")
    assert retryable_output(error) is None
    error.diagnostic_code = "sentence_not_classified"
    assert "sentence_not_classified" in retryable_output(error)
    # Una fuente entregada que no está en el brief es falla del motor, no del modelo.
    error.diagnostic_code = "claim_retrieval_not_in_brief"
    assert retryable_output(error) is None


def careless_auditor(router, failures):
    original = router.for_role

    def for_role(state, role):
        executor = original(state, role)
        run = executor.run

        def execute(request):
            result = run(request)
            if role == "claim_auditor" and failures[0] > 0:
                failures[0] -= 1
                first = request.input["sentences"][0]["text"]
                result.output["claims"][0]["script_excerpt"] = first
            return result

        executor.run = execute
        return executor

    router.for_role = for_role


def test_an_incomplete_audit_is_charged_and_repeated_without_blocking(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    failures = [1]
    careless_auditor(router, failures)
    state = AutomationRunner(engine, lambda _: router).run(root, execution="real")
    assert state.stage == "PRODUCTION" and state.active_promotion_id
    audits = [a for a in load_ledger(state).attempts if a.agent_id == "claim_auditor"]
    assert [a.status for a in audits] == ["consumed", "received"]
    assert "no cubre lo exigido" in audits[0].resolution_reason


def test_an_audit_that_stays_incomplete_blocks_after_the_allowed_attempts(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    careless_auditor(router, [99])
    state = AutomationRunner(engine, lambda _: router).run(root, execution="real")
    assert state.stage == "AUDITING_CLAIMS"
    assert state.automation.block.code == "OUTPUT_REJECTED"
    assert state.active_promotion_id is None
