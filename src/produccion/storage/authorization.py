"""Lectura íntegra y autorización común para consumidores y Control."""

import hashlib
import json

from produccion.domain.layout import contained_path
from produccion.domain.workflow_mode import WorkflowMode


def artifact_text(state, key, files=None):
    artifact = state.artifacts.get(key)
    if artifact is None or artifact.status == "pending":
        raise ValueError("Falta una entrada producida para la autorización.")
    path = contained_path(state.root, artifact.path)
    if files is not None and artifact.path in files:
        content = files[artifact.path]
    else:
        content = path.read_text(encoding="utf-8")
    if hashlib.sha256(content.encode()).hexdigest() != artifact.sha256:
        raise ValueError("Entrada modificada después de registrarse.")
    return content


def artifact_document(state, key, files=None):
    return json.loads(artifact_text(state, key, files))


def require_human_approval(state, key, checkpoint):
    artifact = state.artifacts.get(key)
    if artifact is None or not any(
        a.checkpoint == checkpoint
        and a.artifact_id == key
        and (a.version, a.sha256) == (artifact.version, artifact.sha256)
        for a in state.approvals
    ):
        raise ValueError(f"Falta aprobación humana de la entrada vigente: {checkpoint}.")


BRIEF_AUTHORIZATION_KIND = "automatic_brief_authorization"


def brief_authorization_id(brief_id):
    return f"autorizacion_{brief_id}"


def technical_brief_authorization(state, key, files=None):
    """Indica si la política comercial autorizó exactamente la versión vigente del brief."""
    from produccion.domain.promotion import BriefAuthorization

    record = state.artifacts.get(brief_authorization_id(key))
    brief = state.artifacts.get(key)
    if (
        state.workflow_mode != WorkflowMode.COMMERCIAL
        or brief is None
        or record is None
        or record.kind != BRIEF_AUTHORIZATION_KIND
        or record.status != "approved"
    ):
        return False
    authorization = BriefAuthorization.model_validate(
        artifact_document(state, brief_authorization_id(key), files)
    )
    return (
        authorization.authorization_id,
        authorization.project_id,
        authorization.brief_id,
        authorization.brief_version,
        authorization.brief_sha256,
    ) == (brief_authorization_id(key), state.project_id, key, brief.version, brief.sha256)


def require_brief_authorization(state, key, files=None):
    if key is None or not technical_brief_authorization(state, key, files):
        require_human_approval(state, key, "brief")


def require_authorized_input(state, key):
    if key == state.active_script_id and state.workflow_mode == WorkflowMode.COMMERCIAL:
        from produccion.storage.promotion_checks import validate_promotion

        validate_promotion(state)
    elif key == state.active_script_id:
        require_human_approval(state, key, "guion")
    else:
        require_brief_authorization(state, key)


def authorization_issues(state):
    from produccion.domain.delivery import ProductionIssue

    problems = []
    for key in (state.active_brief_id, state.active_script_id):
        try:
            require_authorized_input(state, key)
            artifact_text(state, key)
        except (ValueError, OSError, KeyError, TypeError) as error:
            problems.append(
                ProductionIssue(
                    severity="blocker",
                    problem=str(error),
                    artifact_id=key or "autorizacion",
                    responsible_agent="orchestrator_general",
                    acceptance="Restaurar la autorización vigente con sus hashes exactos.",
                )
            )
    return problems
