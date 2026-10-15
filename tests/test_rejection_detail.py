"""Cada rechazo corregible dice qué partes de la salida fallaron, sin texto libre del modelo."""

from types import SimpleNamespace

import pytest
from autonomous_helpers import real_editorial
from test_known_failures import Failed

from produccion.domain.output_rejection import OutputRejected, safe_ids
from produccion.domain.visual import VisualPlan
from produccion.orchestration.automation import AutomationRunner
from produccion.orchestration.known_failures import rejection_note
from produccion.storage.consumption_documents import load_ledger


class ServerDown(ValueError):
    diagnostic = "gemini_http_503"


def test_the_note_names_the_failing_parts_with_short_identifiers_only():
    ids = ["claim_002", "claim_002", "PRIVATE REMOTE BODY", "x" * 41, "4,5%"]
    assert safe_ids(ids) == ["claim_002", "4,5%"]
    assert rejection_note(Failed("PRIVATE_REMOTE_BODY")) == "output_schema_invalid"
    assert rejection_note(ServerDown("PRIVATE_REMOTE_BODY")) is None
    assert rejection_note(OutputRejected("claim_retrieval_not_in_brief", ["x"])) is None
    visuals = [SimpleNamespace(visual_id="v1", cut_ids=["c1", "c3"])]
    with pytest.raises(OutputRejected) as caught:
        VisualPlan.model_construct(visuals=visuals).coverage(["c1", "c2", "c3"])
    assert rejection_note(caught.value) == "visual_cuts_not_consecutive: v1"


def careless_auditor(router, failures, broken):
    original = router.for_role

    def for_role(state, role):
        executor = original(state, role)
        run = executor.run

        def execute(request):
            result = run(request)
            if role == "claim_auditor" and failures[0] > 0:
                failures[0] -= 1
                claims = result.output["claims"]
                claims.append({**claims[0], "claim_id": f"claim_{len(claims) + 1:03d}"})
                for claim in claims:
                    claim["script_excerpt"] = "Frase que no aparece en el guion."
                    broken.append(claim["claim_id"])
            return result

        executor.run = execute
        return executor

    router.for_role = for_role


def test_the_auditor_retry_names_every_failing_claim(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    broken = []
    careless_auditor(router, [1], broken)
    state = AutomationRunner(engine, lambda _: router).run(root, execution="real")
    assert state.stage == "PRODUCTION"
    audits = [a for a in load_ledger(state).attempts if a.agent_id == "claim_auditor"]
    assert [a.status for a in audits] == ["consumed", "received"]
    reason = audits[0].resolution_reason
    assert len(broken) > 1 and f"claim_excerpt_not_literal: {', '.join(broken)}." in reason
    assert "Frase" not in reason
