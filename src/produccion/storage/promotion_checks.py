"""Verificación de la cadena que autoriza técnicamente un guion comercial."""

from produccion.agents.contracts import ScriptOutput, ValidationOutput
from produccion.domain.promotion import AutomaticPromotion
from produccion.domain.workflow_mode import WorkflowMode
from produccion.storage.authorization import (
    artifact_document,
    artifact_text,
    require_brief_authorization,
)
from produccion.storage.editorial_evidence import reference, script_lineage
from produccion.storage.editorial_independence import promotion_context
from produccion.storage.promotion_profile import promotion_profile_metadata

PROMOTION_ROLES = {
    "brief": ("active_brief_id", "research_producer"),
    "script": ("active_script_id", "writer"),
    "diagnosis": ("active_diagnosis_id", "validator"),
    "claim_audit": ("active_claim_audit_id", "claim_auditor"),
}


def promotion_inputs(state, files=None):
    inputs, documents = {}, {}
    for name, (field, role) in PROMOTION_ROLES.items():
        key = getattr(state, field)
        ref, doc = reference(state, key, files)
        if ref.agent_id != role and not (name == "script" and ref.agent_id == "usuario_checkpoint"):
            raise ValueError("Procedencia de promoción incompatible con el especialista.")
        inputs[name] = ref
        documents[name] = doc
    require_brief_authorization(state, state.active_brief_id, files)
    lineage = script_lineage(state, files)
    if inputs["brief"].version != state.brief_version or any(
        inputs[name].version != state.script_version for name in ("script", "claim_audit")
    ):
        raise ValueError("Versiones de promoción incompatibles.")
    for name in ("script", "diagnosis", "claim_audit"):
        if name == "script" and len(lineage) > 1:
            continue
        required = ("brief",) if name == "script" else ("brief", "script")
        refs = documents[name].get("input_refs", {})
        for source in required:
            ref = inputs[source]
            if name == "diagnosis" and source == "script":
                target = refs.get("script", {}).get("artifact_id")
                ref = next((r for r, _ in lineage if r.artifact_id == target), None)
                if ref is None or ref.version != inputs["diagnosis"].version:
                    raise ValueError("Validator no corresponde al guion o su enmienda.")
            if refs.get(source) != {
                "artifact_id": ref.artifact_id,
                "version": ref.version,
                "sha256": ref.sha256,
            }:
                raise ValueError("La revisión no corresponde al brief y guion vigentes.")
    verdict = ValidationOutput.model_validate(documents["diagnosis"]["output"]).verdict
    if verdict not in ("APROBADO", "APROBADO CON OBSERVACIONES") or state.last_verdict != verdict:
        raise ValueError("La promoción requiere Validator aprobatorio vigente.")
    if verdict == "APROBADO CON OBSERVACIONES" and state.validator_round != 3:
        raise ValueError("Las observaciones aprobatorias requieren tercera ronda.")
    # Usa las mismas barreras factuales que el coordinador antes de persistir.
    from produccion.orchestration.claims import ClaimAuditCoordinator

    audit = ClaimAuditCoordinator().validate(state, documents["claim_audit"]["output"])
    if audit.overall_verdict != "APROBADO":
        raise ValueError("La promoción requiere auditoría factual aprobada.")
    promotion_context(state, inputs, documents, lineage, files)
    script = ScriptOutput.model_validate(documents["script"]["output"]).script
    if artifact_text(state, state.active_script_id + "_lectura", files) != script + "\n":
        raise ValueError("El TXT de lectura difiere del guion canónico.")
    return inputs, script + "\n"


def promotion_metadata(state, files=None):
    pairs = {
        name: reference(state, getattr(state, field), files)
        for name, (field, _) in PROMOTION_ROLES.items()
    }
    return promotion_context(
        state,
        {name: pair[0] for name, pair in pairs.items()},
        {name: pair[1] for name, pair in pairs.items()},
        script_lineage(state, files),
        files,
    )


def validate_promotion(state, files=None):
    if state.workflow_mode != WorkflowMode.COMMERCIAL or not state.active_promotion_id:
        raise ValueError("Falta promoción automática vigente.")
    record = state.artifacts.get(state.active_promotion_id)
    if (
        record is None
        or record.kind != "automatic_promotion"
        or record.status != "approved"
        or record.producer != "orchestrator_general"
        or record.version != state.script_version
    ):
        raise ValueError("Registro de promoción inválido.")
    promotion = AutomaticPromotion.model_validate(
        artifact_document(state, state.active_promotion_id, files)
    )
    if (
        promotion.promotion_id != state.active_promotion_id
        or promotion.project_id != state.project_id
        or promotion.editorial_cycle != state.editorial_cycle
        or promotion.validator_round != state.validator_round
    ):
        raise ValueError("La promoción no corresponde al proyecto o ciclo vigente.")
    inputs, text = promotion_inputs(state, files)
    metadata = promotion_metadata(state, files)
    metadata = promotion_profile_metadata(state, promotion, metadata, files)
    for field, expected in {
        "schema_version": 1,
        "policy_id": "editorial-commercial-v1",
        "execution": "simulated",
        "execution_profile_id": None,
        "execution_profile_sha256": None,
        "writer_origin": None,
        **metadata,
    }.items():
        if getattr(promotion, field) != expected:
            raise ValueError("Perfil, política o autoría de promoción incompatibles.")
    if any(state.artifacts[ref.artifact_id].status != "approved" for ref in inputs.values()):
        raise ValueError("La evidencia de la promoción debe conservarse inmutable.")
    if any(getattr(promotion, name) != ref for name, ref in inputs.items()):
        raise ValueError("Hashes o versiones de promoción obsoletos.")
    key = f"guion_aprobado_v{state.script_version:03d}"
    artifact = state.artifacts.get(key)
    if (
        promotion.production_text_id != key
        or artifact is None
        or artifact.status != "approved"
        or artifact.kind != "approved_script_text"
        or promotion.production_text_sha256 != artifact.sha256
        or artifact_text(state, key, files) != text
    ):
        raise ValueError("El texto autorizado difiere de la promoción.")
    return promotion
