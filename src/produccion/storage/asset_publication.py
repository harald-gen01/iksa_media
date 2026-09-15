"""Publicar copias de trabajo conservando originales y destinos ajenos."""

from produccion.domain.layout import contained_path
from produccion.domain.models import ArtifactRecord
from produccion.storage.asset_responses import AssetResponses
from produccion.storage.files import atomic_write
from produccion.storage.project_store import digest


def known_image_response(state, sha256):
    for artifact in state.artifacts.values():
        if artifact.kind != "image_response" or artifact.sha256 != sha256:
            continue
        path = contained_path(state.root, artifact.path)
        if path.is_file() and digest(path.read_bytes()) == sha256:
            return True
    return False


def publish_asset(store, state, target_id, response_key, response):
    ref = state.artifacts[target_id]
    path = contained_path(state.root, ref.path)
    source = AssetResponses().paths(state.root, response_key)[1]
    desired = response["output_sha256"]
    if path.exists() and digest(path.read_bytes()) != desired:
        old = digest(path.read_bytes())
        historical = ref.sha256 != old and known_image_response(state, old)
        if ref.sha256 != old and not historical:
            raise ValueError("El destino contiene un archivo ajeno o modificado; se conserva.")
        prefix = "original_historico" if historical else "original_rechazado"
        backup_id = f"{prefix}_{old}"
        backup = contained_path(state.root, f"10_manifiestos/{backup_id}.png")
        if not backup.exists():
            atomic_write(backup, path.read_bytes())
        state.artifacts[backup_id] = ArtifactRecord(
            path=str(backup.relative_to(state.root)),
            kind="historical_asset" if historical else "rejected_asset",
            status="approved",
            sha256=old,
            producer="visual_asset_producer",
        )
        if ref.status == "approved":
            raise ValueError("No se sustituye un recurso inmutable aprobado.")
        ref.status = "pending"
        state = store.save(state, state.revision)
    if not path.exists() or digest(path.read_bytes()) != desired:
        atomic_write(path, source.read_bytes())
    return state
