"""Conceder un único replanteamiento automático tras tres rechazos de un recurso."""

import json

from produccion.domain.layout import contained_path
from produccion.domain.models import ArtifactRecord
from produccion.orchestration.production_targets import (
    TEXT_FIELDS,
    review_targets,
    visual_author_revision,
)
from produccion.storage.authorization import artifact_document
from produccion.storage.files import file_lock
from produccion.storage.production_reviews import REFRAMING, reframing_id
from produccion.storage.project_store import digest

RATIONALE = (
    "REPLANTEAR: tres correcciones consecutivas no resolvieron estos rechazos. No ajustes la "
    "versión anterior: propón un enfoque distinto para este recurso que elimine la causa de las "
    "fallas. Simplifica, cambia el tipo de recurso o retira el elemento en disputa, sin inventar "
    "datos ni exceder los límites del contrato. Es el último intento automático."
)


def reframable(state, resource_key):
    """Solo se replantea lo que vuelve a un autor; nunca dos veces el mismo recurso."""
    if reframing_id(state, resource_key) is not None:
        return False
    if resource_key in TEXT_FIELDS:
        return True
    return any(
        target.resource_key == resource_key
        and (target.kind == "text" or visual_author_revision(target))
        for target in review_targets(state).values()
    )


def open_reframing(store, root, resource_key):
    with file_lock(contained_path(root, ".execution.lock")):
        state = store.load(root)
        if not reframable(state, resource_key):
            raise ValueError("El recurso no admite otro replanteamiento automático.")
        rejected = [
            (key, document)
            for key, ref in state.artifacts.items()
            if ref.kind == "production_review"
            for document in [artifact_document(state, key)]
            if document["input"]["resource_key"] == resource_key
            and document["script_id"] == state.active_script_id
            and document["output"]["verdict"] == "CORREGIR"
        ]
        if not rejected:
            raise ValueError("No existen rechazos vigentes que justifiquen replantear.")
        last = rejected[-1][1]
        issues = {}
        for _, document in reversed(rejected):
            for issue in document["output"]["issues"]:
                issues.setdefault(issue["problem"], issue)
        document = {
            "project_id": str(state.project_id),
            "script_id": state.active_script_id,
            "reframing": True,
            "rejected_reviews": [key for key, _ in rejected],
            "input": last["input"],
            "output": {
                "verdict": "CORREGIR",
                "rationale": RATIONALE,
                "issues": list(issues.values())[:5],
                "checks": last["output"]["checks"],
            },
        }
        content = json.dumps(document, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        key = "replanteamiento_" + digest(f"{state.active_script_id}:{resource_key}".encode())[:16]
        path = f"10_manifiestos/{key}.json"
        candidate = state.model_copy(deep=True)
        candidate.artifacts[key] = ArtifactRecord(
            path=path,
            kind=REFRAMING,
            status="produced",
            sha256=digest(content.encode()),
            producer="orchestrator_general",
        )
        return store.save(candidate, state.revision, generated_files={path: content})
