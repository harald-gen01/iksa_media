"""Elegir el aporte registrado más reciente para una fuente aprobada."""

from produccion.domain.document_evidence import DocumentSource
from produccion.domain.layout import contained_path
from produccion.storage.document_snapshots import read_verified


def latest_registered_document(state, source):
    snapshots = (
        artifact
        for artifact in reversed(state.artifacts.values())
        if artifact.kind == "document_snapshot"
    )
    for artifact in snapshots:
        metadata = contained_path(state.root, artifact.path)
        document = DocumentSource.model_validate_json(metadata.read_bytes())
        if (document.source_id, document.url) != (source.source_id, source.url):
            continue
        for item in document.files:
            read_verified(state.root, item)
        return document, metadata
    return None
