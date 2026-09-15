"""Conservar una entrega registrada e íntegra antes de publicar su nueva versión."""

import os

from produccion.domain.delivery import DeliveryManifest
from produccion.domain.layout import contained_path
from produccion.storage.authorization import artifact_document
from produccion.storage.files import sync_directory


def archive_previous_delivery(state, final):
    from produccion.storage.delivery_store import expected_files, verify_directory

    if state.workflow_mode != "comercial_automatico" or state.active_delivery_id:
        return False
    for key, ref in reversed(list(state.artifacts.items())):
        if ref.kind != "delivery_manifest":
            continue
        manifest = DeliveryManifest.model_validate(artifact_document(state, key))
        expected, _ = expected_files(manifest)
        if not verify_directory(final, expected):
            continue
        destination = contained_path(state.root, f"10_manifiestos/entregas_anteriores/{key}")
        if destination.exists():
            raise ValueError("El archivo de entrega anterior ya existe; se conserva para revisión.")
        destination.parent.mkdir(exist_ok=True)
        os.replace(final, destination)
        sync_directory(destination.parent)
        sync_directory(state.root)
        return True
    return False
