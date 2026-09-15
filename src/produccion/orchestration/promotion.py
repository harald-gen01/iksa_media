"""Promover guion y evidencia editorial dentro de la misma transacción."""

from produccion.domain.models import ArtifactRecord
from produccion.domain.promotion import AutomaticPromotion
from produccion.domain.states import WorkflowState
from produccion.orchestration.invalidation import invalidate_script_derivatives
from produccion.storage.editorial_evidence import script_lineage
from produccion.storage.project_store import digest
from produccion.storage.promotion_checks import promotion_inputs, promotion_metadata


def promote_script(state, files):
    inputs, text = promotion_inputs(state, files)
    metadata = promotion_metadata(state, files)
    invalidate_script_derivatives(state)
    version = state.script_version
    text_id = f"guion_aprobado_v{version:03d}"
    text_path = f"02_guion/aprobado/guion_v{version:03d}.txt"
    promotion_id = f"promocion_guion_v{version:03d}"
    promotion = AutomaticPromotion(
        promotion_id=promotion_id,
        project_id=state.project_id,
        editorial_cycle=state.editorial_cycle,
        validator_round=state.validator_round,
        production_text_id=text_id,
        production_text_sha256=digest(text.encode()),
        **metadata,
        **inputs,
    )
    content = promotion.model_dump_json(indent=2) + "\n"
    path = f"10_manifiestos/{promotion_id}.json"
    for key, relative, body, kind, producer in (
        (text_id, text_path, text, "approved_script_text", "writer"),
        (promotion_id, path, content, "automatic_promotion", "orchestrator_general"),
    ):
        state.artifacts[key] = ArtifactRecord(
            path=relative,
            kind=kind,
            version=version,
            status="approved",
            sha256=digest(body.encode()),
            producer=producer,
        )
        files[relative] = body
    for key in (*[ref.artifact_id for ref in inputs.values()], state.active_script_id + "_lectura"):
        state.artifacts[key].status = "approved"
    for ref, _ in script_lineage(state, files):
        state.artifacts[ref.artifact_id].status = "approved"
        state.artifacts[ref.artifact_id + "_lectura"].status = "approved"
    state.active_promotion_id = promotion_id
    state.stage = WorkflowState.PRODUCTION
