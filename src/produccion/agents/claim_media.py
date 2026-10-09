"""Adjuntar derivados verificados; nunca atribuir la descarga local a URL Context."""

import json

from google.genai import types

from produccion.domain.document_evidence import SOURCE_INPUT_LIMIT, DocumentEvidence
from produccion.domain.source_retrieval import SourceRetrieval
from produccion.orchestration.document_evidence import load_evidence
from produccion.storage.authorization import require_brief_authorization
from produccion.storage.document_snapshots import read_verified
from produccion.storage.project_store import ProjectStore


def claim_contents(request, root, payload):
    if root is None or not request.input.get("evidence"):
        raise ValueError("SOURCE_SNAPSHOT_REQUIRED")
    state = ProjectStore().load(root)
    require_brief_authorization(state, state.active_brief_id)
    ref = load_evidence(state)
    if ref is None or ref.model_dump(mode="json") != request.input["evidence"]:
        raise ValueError("SOURCE_SNAPSHOT_MISMATCH")
    manifest = DocumentEvidence.model_validate_json(ref.content)
    if manifest.project_id != str(request.project_id):
        raise ValueError("SOURCE_PROJECT_MISMATCH")
    parts = [types.Part.from_text(text=json.dumps(payload, ensure_ascii=False))]
    records, total = [], 0
    for source in manifest.sources:
        parts.append(types.Part.from_text(text=f"Fuente {source.source_id}: {source.url}"))
        if source.acquisition == "manual":
            parts.append(
                types.Part.from_text(
                    text="Aporte manual: origen declarado por usuario, sin descarga comprobada."
                )
            )
        if source.acquisition == "browser":
            parts.append(
                types.Part.from_text(
                    text="Texto derivado del DOM renderizado en navegador; no es el original."
                )
            )
        for file in source.files:
            if file.kind == "original":
                continue
            data = read_verified(root, file)
            total += len(data)
            if total > SOURCE_INPUT_LIMIT:
                raise ValueError("SOURCE_INPUT_LIMIT")
            if file.kind == "markdown":
                parts.append(types.Part.from_text(text=data.decode("utf-8")))
            else:
                parts.append(
                    types.Part.from_text(text=f"Página {file.page}; SHA-256: {file.sha256}")
                )
                parts.append(types.Part.from_bytes(data=data, mime_type="image/png"))
        records.append(SourceRetrieval(url=source.url, status="retrieved"))
    return parts, records
