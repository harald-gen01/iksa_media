"""Fuentes observadas, citas y fallos de recuperación separados del texto del modelo."""

import pytest
from gemini_helpers import request_for, response_body
from google.genai import types

from produccion.agents.contracts import AgentResult
from produccion.agents.gemini_sources import retrieve_sources
from produccion.orchestration.claims import ClaimAuditCoordinator, simulated_audit

URL = "https://example.invalid/demo"


@pytest.mark.parametrize("status", ["SUCCESS", "PAYWALL", "UNSAFE", "ERROR"])
def test_audit_uses_tools_and_checks_observed_sources(status, monkeypatch):
    _, request, _ = request_for("claim_auditor")
    output = simulated_audit(request.input).model_dump(mode="json")
    body = response_body(
        output,
        sources=[{"retrievedUrl": URL, "urlRetrievalStatus": f"URL_RETRIEVAL_STATUS_{status}"}],
    )
    candidate = types.Candidate.model_validate(body["candidates"][0])
    sources = retrieve_sources(candidate, {URL})
    result = AgentResult(
        request_id=request.request_id,
        agent_id="claim_auditor",
        executor="gemini",
        model=request.model,
        output=output,
        source_retrievals=sources,
        web_sources=[s.url for s in sources if s.status == "retrieved"],
    )
    coordinator = ClaimAuditCoordinator()
    monkeypatch.setattr(coordinator, "payload", lambda _: request.input)
    if status == "SUCCESS":
        coordinator.validate_retrievals(None, result)
        assert result.web_sources == [URL]
    else:
        with pytest.raises(ValueError, match="claim_source_not_retrieved"):
            coordinator.validate_retrievals(None, result)
        assert result.web_sources == []


def test_grounding_requires_support_and_cannot_hide_retrieval_failure():
    candidate = types.Candidate.model_validate(
        {
            "grounding_metadata": {
                "grounding_chunks": [{"web": {"uri": URL}}, {"web": {"uri": "https://other.test"}}],
                "grounding_supports": [{"grounding_chunk_indices": [0, 1, 99]}],
            },
        }
    )
    assert retrieve_sources(candidate, {URL})[0].status == "cited"
    candidate.url_context_metadata = types.UrlContextMetadata(
        url_metadata=[
            types.UrlMetadata(retrieved_url=URL, url_retrieval_status="URL_RETRIEVAL_STATUS_ERROR")
        ]
    )
    assert retrieve_sources(candidate, {URL})[0].status == "failed"
    candidate.grounding_metadata.grounding_supports = []
    candidate.url_context_metadata = None
    assert retrieve_sources(candidate, {URL}) == []


def test_model_claiming_url_without_transport_evidence_is_rejected(monkeypatch):
    _, request, _ = request_for("claim_auditor")
    from produccion.agents.contracts import AgentResult

    result = AgentResult(
        request_id=request.request_id,
        agent_id=request.agent_id,
        executor="gemini",
        model=request.model,
        output=simulated_audit(request.input).model_dump(mode="json"),
        web_sources=[URL],
    )
    coordinator = ClaimAuditCoordinator()
    monkeypatch.setattr(coordinator, "payload", lambda _: request.input)
    with pytest.raises(ValueError, match="claim_source_not_retrieved"):
        coordinator.validate_retrievals(None, result)


def test_valid_audit_without_metadata_does_not_prove_retrieval(monkeypatch):
    _, request, _ = request_for("claim_auditor")
    output = simulated_audit(request.input).model_dump(mode="json")
    result = AgentResult(
        request_id=request.request_id,
        agent_id="claim_auditor",
        executor="gemini",
        model=request.model,
        output=output,
    )
    assert result.output["overall_verdict"] == "APROBADO"
    assert result.web_sources == [] and result.source_retrievals == []
    coordinator = ClaimAuditCoordinator()
    monkeypatch.setattr(coordinator, "payload", lambda _: request.input)
    with pytest.raises(ValueError, match="claim_source_not_retrieved"):
        coordinator.validate_retrievals(None, result)
