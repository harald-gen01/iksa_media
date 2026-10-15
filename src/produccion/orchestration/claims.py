"""Auditoría independiente de afirmaciones contra brief y fuentes aprobadas."""

import json

from produccion.agents.contracts import ResearchOutput
from produccion.domain.claims import ClaimAudit, ClaimAuditInput
from produccion.domain.output_rejection import OutputRejected, raise_first
from produccion.domain.states import WorkflowState as S
from produccion.orchestration.claim_coverage import (
    has_literal_excerpt,
    sentences,
    uncovered_numbers,
    uncovered_sentences,
)
from produccion.orchestration.departments import read_input, reference_date


class ClaimAuditViolation(OutputRejected):
    """Rechazo del mapa de afirmaciones con las afirmaciones u oraciones que lo causan."""


class ClaimAuditCoordinator:
    agent_id = "claim_auditor"

    def validate_retrievals(self, state, result):
        if state is not None:
            from produccion.orchestration.document_evidence import load_evidence

            load_evidence(state)
        audit = self.validate(state, result.output)
        brief = json.loads(self.payload(state)["brief"]["content"])["output"]
        allowed = {s["url"] for s in brief["fuentes"]}
        records = result.source_retrievals
        if any(r.url not in allowed for r in records):
            raise ClaimAuditViolation("claim_retrieval_not_in_brief")
        failed = {r.url for r in records if r.status not in ("retrieved", "cited")}
        observed = {r.url for r in records if r.status in ("retrieved", "cited")} - failed
        claims = list(enumerate(audit.claims, 1))
        raise_first([
            ("claim_source_not_retrieved", [
                f"claim_{n:03d}" for n, c in claims
                if c.verdict == "RESPALDADA" and not set(c.source_urls).issubset(observed)
            ]),
            ("claim_inaccessible_without_retrieval_failure", [
                f"claim_{n:03d}" for n, c in claims
                if c.verdict == "FUENTE_INACCESIBLE" and not set(c.source_urls) & failed
            ]),
        ], ClaimAuditViolation)

    def payload(self, state):
        from produccion.orchestration.document_evidence import load_evidence

        script = read_input(state, state.active_script_id)
        text = json.loads(script.content)["output"]["script"]
        return ClaimAuditInput(
            brief=read_input(state, state.active_brief_id, approved=True),
            script=script,
            sentences=[{"sentence_id": s[0], "text": s[3]} for s in sentences(text)],
            reference_date=reference_date(state),
            evidence=load_evidence(state),
        ).model_dump(mode="json")

    def validate(self, state, raw):
        audit = ClaimAudit.model_validate(raw)
        payload = self.payload(state)
        brief = ResearchOutput.model_validate(json.loads(payload["brief"]["content"])["output"])
        script = json.loads(payload["script"]["content"])["output"]["script"]
        sources = {source.source_id: str(source.url) for source in brief.fuentes}
        claims = [(f"claim_{n:03d}", c) for n, c in enumerate(audit.claims, 1)]
        excerpts = [claim.script_excerpt for claim in audit.claims]
        known = {s[0] for s in sentences(script)}

        def urls(claim):
            return sorted({sources[i] for i in claim.source_ids if i in sources})

        raise_first([
            ("claim_ids_not_consecutive", [i for i, c in claims if c.claim_id != i]),
            ("claim_excerpt_not_literal", [
                i for i, c in claims if not has_literal_excerpt(script, c.script_excerpt)
            ]),
            ("claim_source_not_in_brief", [
                i for i, c in claims if not set(c.source_ids).issubset(sources)
            ]),
            ("claim_url_mismatch", [
                i for i, c in claims if sorted(set(c.source_urls)) != urls(c)
            ]),
            ("numeric_claim_not_mapped", uncovered_numbers(script, excerpts)),
            ("narrative_sentence_unknown", [
                i for i in audit.narrative_sentence_ids if i not in known
            ]),
            ("sentence_not_classified", uncovered_sentences(
                script, excerpts, audit.narrative_sentence_ids
            )),
        ], ClaimAuditViolation)
        return audit

    def accept(self, state, audit, artifact_id):
        state.active_claim_audit_id = artifact_id
        if state.stage != S.AUDITING_CLAIMS:
            return
        if audit.overall_verdict == "APROBADO":
            state.stage = S.AWAITING_SCRIPT_APPROVAL
        elif state.validator_round < 3:
            state.stage = S.WRITING
        else:
            state.active_diagnosis_id = artifact_id
            state.stage = S.RESEARCH


def simulated_audit(payload):
    data = ClaimAuditInput.model_validate(payload)
    brief = ResearchOutput.model_validate(json.loads(data.brief.content)["output"])
    script = json.loads(data.script.content)["output"]["script"]
    source = brief.fuentes[0]
    return ClaimAudit(
        claims=[
            dict(
                claim_id="claim_001",
                script_excerpt=script,
                assertion="SIMULACIÓN: guion completo cubierto para probar el contrato.",
                category="escenario",
                materiality="otra",
                source_ids=[source.source_id],
                source_urls=[str(source.url)],
                verdict="RESPALDADA",
                rationale="SIMULACIÓN: no constituye verificación editorial real.",
            )
        ],
        unmapped_material_claims=[],
        narrative_sentence_ids=[],
        overall_verdict="APROBADO",
    )


def audit_markdown(audit):
    lines = [f"# {audit.overall_verdict}", ""]
    for claim in audit.claims:
        lines.extend(
            [
                f"## {claim.claim_id} — {claim.verdict}",
                "",
                f"> {claim.script_excerpt}",
                "",
                f"{claim.assertion} — {claim.rationale}",
                "",
                "Fuentes: " + ", ".join(claim.source_urls),
                "",
            ]
        )
    if audit.unmapped_material_claims:
        lines.extend(["## Sin mapa", "", *audit.unmapped_material_claims])
    return "\n".join(lines).rstrip() + "\n"
