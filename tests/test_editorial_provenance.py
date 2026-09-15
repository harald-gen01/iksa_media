"""Una promoción no acepta jueces del autor ni fuentes sin recuperación."""

import json

import pytest
from autonomous_helpers import real_editorial
from gemini_helpers import request_for

from produccion.domain.source_retrieval import SourceRetrieval
from produccion.orchestration.claims import ClaimAuditCoordinator, simulated_audit
from produccion.storage.project_store import digest
from produccion.storage.promotion_checks import validate_promotion


@pytest.mark.parametrize("change", ["provider", "profile", "cycle", "round", "retrieval"])
def test_promotion_rechecks_evidence_even_with_consistent_file_hash(tmp_path, monkeypatch, change):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    state = engine.advance(root, router)
    key = state.active_claim_audit_id if change == "retrieval" else state.active_diagnosis_id
    ref = state.artifacts[key]
    doc = json.loads((root / ref.path).read_text())
    candidate = state.model_copy(deep=True)
    if change == "provider":
        doc["executor"] = "openai"
        candidate.tasks[doc["request_id"]].executor = "openai"
    elif change == "profile":
        doc.pop("execution_profile_id")
    elif change == "cycle":
        doc["editorial_cycle"] += 1
    elif change == "round":
        doc["validator_round"] += 1
    else:
        doc["source_retrievals"] = []
    content = json.dumps(doc)
    candidate.artifacts[key].sha256 = digest(content.encode())
    with pytest.raises(ValueError):
        validate_promotion(candidate, {ref.path: content})


def test_inaccessible_source_requires_transport_failure(monkeypatch):
    from produccion.agents.contracts import AgentResult

    _, request, _ = request_for("claim_auditor")
    audit = simulated_audit(request.input).model_dump(mode="json")
    audit["claims"][0]["verdict"] = "FUENTE_INACCESIBLE"
    audit["overall_verdict"] = "RECHAZADO"
    result = AgentResult(
        request_id=request.request_id,
        agent_id="claim_auditor",
        executor="gemini",
        model="test",
        output=audit,
    )
    coordinator = ClaimAuditCoordinator()
    monkeypatch.setattr(coordinator, "payload", lambda _: request.input)
    with pytest.raises(ValueError, match="without_retrieval_failure"):
        coordinator.validate_retrievals(None, result)
    result.source_retrievals = [
        SourceRetrieval(url=audit["claims"][0]["source_urls"][0], status="failed")
    ]
    coordinator.validate_retrievals(None, result)
