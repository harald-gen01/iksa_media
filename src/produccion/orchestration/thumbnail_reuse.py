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
