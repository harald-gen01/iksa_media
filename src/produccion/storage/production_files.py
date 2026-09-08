"""Registrar textos nuevos dentro de la transacción existente del proyecto."""

from produccion.domain.models import ArtifactRecord
from produccion.storage.project_store import digest


def add_text(state, files, key, path, kind, producer, content):
    files[path] = content
    state.artifacts[key] = ArtifactRecord(
        path=path, kind=kind, status="produced", sha256=digest(content.encode()), producer=producer
    )
