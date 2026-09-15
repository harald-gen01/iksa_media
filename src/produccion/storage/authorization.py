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


def require_authorized_input(state, key):
    if key == state.active_script_id and state.workflow_mode == WorkflowMode.COMMERCIAL:
        from produccion.storage.promotion_checks import validate_promotion

        validate_promotion(state)
    else:
        checkpoint = "guion" if key == state.active_script_id else "brief"
        require_human_approval(state, key, checkpoint)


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
