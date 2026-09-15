"""Registrar archivos y procedencia de un snapshot sin aprobar su contenido."""

from produccion.domain.models import ArtifactRecord
from produccion.storage.project_store import digest


def register_document(state, document, metadata):
    for item in document.files:
        state.artifacts["fuente_" + digest(item.path.encode())] = ArtifactRecord(
            path=item.path,
            sha256=item.sha256,
            kind="document_" + item.kind,
            producer="coordinador_investigacion",
            status="produced",
        )
    path = str(metadata.relative_to(state.root))
    state.artifacts["fuente_" + digest(path.encode())] = ArtifactRecord(
        path=path,
        sha256=digest(metadata.read_bytes()),
        kind="document_snapshot",
        producer="coordinador_investigacion",
        status="produced",
    )
