"""Adoptar una edición humana del TXT sin destruir su versión canónica previa."""

import json

from produccion.domain.layout import contained_path
from produccion.domain.models import ArtifactRecord, TaskRecord
from produccion.domain.states import WorkflowState
from produccion.orchestration.amendment_input import amendment_input
from produccion.orchestration.invalidation import invalidate_script_derivatives
from produccion.storage.files import atomic_write, file_lock
from produccion.storage.project_store import ProjectStore, digest


def _json_content(state, artifact_id, version, source_id, script):
    return (
        json.dumps(
            {
                "project_id": str(state.project_id),
                "agent_id": "usuario_checkpoint",
                "artifact_id": artifact_id,
                "version": version,
                "status": "produced",
                "source_artifact_id": source_id,
                "source_sha256": state.artifacts[source_id].sha256,
                "brief_sha256": state.artifacts[state.active_brief_id].sha256,
                "editorial_cycle": state.editorial_cycle,
                "request_id": "enmienda_" + digest((source_id + str(version) + script).encode()),
                "output": {"script": script},
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        + "\n"
    )


def _adopt(root, store):
    store = store or ProjectStore()
    state, issues = store.verify(root)
    allowed_stages = {WorkflowState.VALIDATING, WorkflowState.AWAITING_SCRIPT_APPROVAL}
    if state.workflow_mode == "comercial_automatico":
        allowed_stages.update({WorkflowState.AUDITING_CLAIMS, WorkflowState.PRODUCTION})
    if state.stage not in allowed_stages:
        raise ValueError("La edición humana sólo se incorpora antes de validar o aprobar.")
    source_id = state.active_script_id
    path, edited, script, original = amendment_input(state, issues)
    version = state.script_version + 1
    artifact_id = f"guion_v{version:03d}"
    json_path = f"02_guion/versiones/{artifact_id}.json"
    text_path = f"02_guion/versiones/{artifact_id}.txt"
    json_content = _json_content(state, artifact_id, version, source_id, script)
    text_content = script + "\n"
    candidate = state.model_copy(deep=True)
    if state.workflow_mode == "comercial_automatico":
        invalidate_script_derivatives(candidate)
    candidate.script_version = version
    candidate.active_script_id = artifact_id
    candidate.active_claim_audit_id = None
    candidate.stage = (
        WorkflowState.VALIDATING
        if state.stage == WorkflowState.VALIDATING
        else WorkflowState.AUDITING_CLAIMS
    )
    candidate.artifacts[artifact_id] = ArtifactRecord(
        path=json_path,
        kind="script",
        version=version,
        status="produced",
        sha256=digest(json_content.encode()),
        producer="usuario_checkpoint",
    )
    candidate.artifacts[artifact_id + "_lectura"] = ArtifactRecord(
        path=text_path,
        kind="script_display",
        version=version,
        status="produced",
        sha256=digest(text_content.encode()),
        producer="usuario_checkpoint",
    )
    task_id = "enmienda_" + digest((source_id + str(version) + script).encode())
    candidate.tasks[task_id] = TaskRecord(
        agent_id="usuario_checkpoint",
        status="completed",
        input_artifacts=[source_id],
        output_artifacts=[artifact_id, artifact_id + "_lectura"],
        input_sha256=digest(edited),
    )
    files = {json_path: json_content, text_path: text_content}
    atomic_write(path, original)
    try:
        if store.verify(root)[1]:
            raise ValueError("Persisten cambios adicionales después de restaurar el TXT.")
        return store.save(candidate, state.revision, generated_files=files)
    except Exception:
        if not (state.root / ".project.pending.json").exists():
            atomic_write(path, edited)
        raise


def adopt_manual_script(root, store=None):
    store = store or ProjectStore()
    state = store.load(root)
    with file_lock(contained_path(state.root, ".execution.lock")):
        return _adopt(root, store)
