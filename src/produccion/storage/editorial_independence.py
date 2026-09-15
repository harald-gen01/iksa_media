"""Independencia de proveedores y procedencia factual para la promoción v2."""

from produccion.agents.contracts import AgentResult
from produccion.storage.execution_profiles import load_profile


def promotion_context(state, inputs, documents, lineage, files=None):
    origin, origin_doc = lineage[-1]
    roles = {**inputs, "script": origin}
    providers = {ref.executor for ref in roles.values()}
    if providers == {"simulated"}:
        if len(lineage) == 1:
            return {}
        return dict(schema_version=2, policy_id="editorial-commercial-v2", writer_origin=origin)
    profile = load_profile(state, files)
    if not profile or profile.execution != "real":
        raise ValueError("La promoción real requiere un perfil multiproveedor válido.")
    expected = {
        "brief": "openai",
        "script": "openai",
        "diagnosis": "gemini",
        "claim_audit": "gemini",
    }
    docs = {**documents, "script": origin_doc}
    for name, provider in expected.items():
        ref, doc = roles[name], docs[name]
        selected = profile.roles.get(ref.agent_id)
        historical = load_profile(
            state.model_copy(update={"execution_profile_id": doc.get("execution_profile_id")}),
            files,
        )
        if (
            not selected
            or ref.executor != provider
            or selected.provider != provider
            or ref.model != selected.model
            or ref.instruction_sha256 != selected.instruction_sha256
            or not historical
            or historical.roles.get(ref.agent_id) != selected
        ):
            raise ValueError("La promoción exige autor OpenAI y jueces Gemini del perfil vigente.")
    for name in ("script", "diagnosis", "claim_audit"):
        if docs[name].get("editorial_cycle") != state.editorial_cycle:
            raise ValueError("Evidencia de otro ciclo editorial.")
    for name in ("diagnosis", "claim_audit"):
        if docs[name].get("validator_round") != state.validator_round:
            raise ValueError("Evidencia de otra ronda editorial.")
    from produccion.orchestration.claims import ClaimAuditCoordinator

    doc = documents["claim_audit"]
    result = AgentResult(
        request_id=doc["request_id"],
        agent_id="claim_auditor",
        executor="gemini",
        model=doc["model"],
        output=doc["output"],
        source_retrievals=doc.get("source_retrievals", []),
    )
    ClaimAuditCoordinator().validate_retrievals(state, result)
    return dict(
        schema_version=2,
        policy_id="editorial-commercial-v2",
        execution="real",
        execution_profile_id=state.execution_profile_id,
        execution_profile_sha256=state.artifacts[state.execution_profile_id].sha256,
        writer_origin=origin if len(lineage) > 1 else None,
    )
