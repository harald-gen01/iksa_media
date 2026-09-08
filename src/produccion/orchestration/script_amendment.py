"""Adoptar una edición humana del TXT sin destruir su versión canónica previa."""

import json

from produccion.agents.contracts import ScriptOutput
from produccion.domain.layout import contained_path
from produccion.domain.models import ArtifactRecord, TaskRecord
from produccion.domain.states import WorkflowState
from produccion.storage.files import atomic_write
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
                "output": {"script": script},
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        + "\n"
    )


def adopt_manual_script(root, store=None):
    store = store or ProjectStore()
    state, issues = store.verify(root)
    allowed_stages = {WorkflowState.VALIDATING, WorkflowState.AWAITING_SCRIPT_APPROVAL}
    if state.stage not in allowed_stages:
        raise ValueError("La edición humana sólo se incorpora antes de validar o aprobar.")
    source_id = state.active_script_id
    display_id = source_id + "_lectura"
    display = state.artifacts[display_id]
    expected_issue = f"Archivo modificado: {display.path} ({display.producer})"
    if issues != [expected_issue]:
        if not issues:
            raise ValueError("El TXT vigente no contiene cambios por incorporar.")
        raise ValueError("Hay cambios adicionales; sólo se admite el TXT vigente.")
    path = contained_path(state.root, display.path)
    edited = path.read_bytes()
    script = ScriptOutput(script=edited.decode("utf-8").removesuffix("\n")).script
    source_doc = json.loads(
        contained_path(state.root, state.artifacts[source_id].path).read_text(encoding="utf-8")
    )
    original = ScriptOutput.model_validate(source_doc["output"]).script.encode() + b"\n"
    if digest(original) != display.sha256:
        raise ValueError("La versión canónica previa no permite restaurar el TXT.")
    version = state.script_version + 1
    artifact_id = f"guion_v{version:03d}"
    json_path = f"02_guion/versiones/{artifact_id}.json"
    text_path = f"02_guion/versiones/{artifact_id}.txt"
    json_content = _json_content(state, artifact_id, version, source_id, script)
    text_content = script + "\n"
    candidate = state.model_copy(deep=True)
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
    task_id = "enmienda_" + digest(edited)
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
        return store.save(candidate, state.revision, generated_files=files)
    except Exception:
        atomic_write(path, edited)
        raise
