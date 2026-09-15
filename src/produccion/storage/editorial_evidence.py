"""Comprobar autoría y cadena de enmiendas sin atribuirlas al Writer."""

from produccion.domain.promotion import PromotionInput
from produccion.storage.authorization import artifact_document


def reference(state, key, files=None):
    doc = artifact_document(state, key, files)
    artifact = state.artifacts[key]
    task = state.tasks.get(doc.get("request_id"))
    if (
        doc.get("project_id") != str(state.project_id)
        or doc.get("artifact_id") != key
        or doc.get("version") != artifact.version
        or artifact.producer != doc.get("agent_id")
        or task is None
        or task.status != "completed"
        or task.agent_id != artifact.producer
        or key not in task.output_artifacts
        or task.executor != doc.get("executor")
        or task.model != doc.get("model")
        or task.instruction_sha256 != doc.get("instruction_sha256")
    ):
        raise ValueError("Procedencia de promoción incompatible con el especialista.")
    return PromotionInput(
        artifact_id=key,
        version=artifact.version,
        sha256=artifact.sha256,
        agent_id=artifact.producer,
        executor=task.executor or "local",
        model=task.model,
        instruction_sha256=task.instruction_sha256,
    ), doc


def script_lineage(state, files=None):
    lineage = []
    key = state.active_script_id
    seen = set()
    while key not in seen:
        seen.add(key)
        ref, doc = reference(state, key, files)
        lineage.append((ref, doc))
        if ref.agent_id == "writer":
            return lineage
        if ref.agent_id != "usuario_checkpoint" or ref.executor != "local":
            raise ValueError("Autor de guion no reconocido.")
        source = state.artifacts.get(doc.get("source_artifact_id"))
        brief = state.artifacts[state.active_brief_id]
        if (
            source is None
            or source.version >= ref.version
            or source.sha256 != doc.get("source_sha256")
            or doc.get("editorial_cycle") != state.editorial_cycle
            or doc.get("brief_sha256") != brief.sha256
        ):
            raise ValueError("Enmienda sin cadena válida al guion y brief autorizados.")
        key = doc["source_artifact_id"]
    raise ValueError("Cadena de enmiendas circular.")
