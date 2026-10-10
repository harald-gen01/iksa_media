"""Recuperar el original íntegro de una miniatura previamente recibida."""

from produccion.domain.layout import contained_path
from produccion.storage.authorization import artifact_document
from produccion.storage.project_store import ProjectStore


def prior_thumbnail_receipt(state, target_id, review):
    if not review["checks"]["alignment"]:
        return None
    output_sha256 = state.artifacts[target_id].sha256
    for artifact_id, artifact in reversed(state.artifacts.items()):
        if artifact.kind != "asset_response":
            continue
        document = artifact_document(state, artifact_id)
        specification = document["specification"]
        if (
            specification.get("target_id") == target_id
            and document["output_sha256"] == output_sha256
        ):
            return artifact_id
    return None


def reusable(state, target_id, review):
    """Recibo cuyo fondo puede recomponerse: tras un rechazo de layout o una revisión humana."""
    receipt = prior_thumbnail_receipt(state, target_id, review) if review else None
    return receipt or inherited_thumbnail_receipt(state)


def original_from_receipt(state, receipt_id):
    document = artifact_document(state, receipt_id)
    original_id = receipt_id.removesuffix("_recibo") + "_origen"
    artifact = state.artifacts[original_id]
    path = contained_path(state.root, artifact.path)
    if (
        artifact.status != "approved"
        or artifact.sha256 != document["source_sha256"]
        or ProjectStore.file_digest(path) != artifact.sha256
    ):
        raise ValueError("El original de la miniatura no conserva su integridad.")
    return path.read_bytes(), document


def _scene(packaging):
    primary = packaging["output"]["primary"]
    return [e for e in primary["thumbnail_elements"] if not e.casefold().startswith("texto")]


def inherited_thumbnail_receipt(state):
    """Fondo ya producido que una revisión humana de título o copy puede recomponer."""
    task = next(
        (
            t
            for t in state.tasks.values()
            if t.executor == "local" and state.active_packaging_id in t.output_artifacts
        ),
        None,
    )
    if task is None or not task.input_artifacts:
        return None
    source_id = task.input_artifacts[0]
    target_id = f"miniatura_youtube_v{state.artifacts[source_id].version:03d}"
    target = state.artifacts.get(target_id)
    current = artifact_document(state, state.active_packaging_id)
    if target is None or target.status == "pending" or not target.sha256:
        return None
    if _scene(artifact_document(state, source_id)) != _scene(current):
        return None
    for artifact_id, artifact in reversed(state.artifacts.items()):
        if artifact.kind != "asset_response":
            continue
        document = artifact_document(state, artifact_id)
        if (
            document["specification"].get("target_id") == target_id
            and document["output_sha256"] == target.sha256
        ):
            return artifact_id
    return None
