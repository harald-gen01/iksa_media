"""Registra la escucha humana de la narración unida contra su hash exacto."""

import json

from produccion.domain.models import TaskRecord, utc_now
from produccion.orchestration.active_resources import active_resource_ids
from produccion.storage.production_files import add_text
from produccion.storage.project_store import ProjectStore


class AudioReviewStore:
    def __init__(self, projects=None):
        self.projects = projects or ProjectStore()

    def approve(self, root, approved_by="usuario"):
        state, issues = self.projects.verify(root)
        if issues:
            raise ValueError("Hay artefactos ausentes o modificados; ejecuta verificar.")
        joined = [
            key for key in active_resource_ids(state) if key.startswith("narracion_completa_")
        ]
        if len(joined) != 1:
            raise ValueError("Debe existir una única narración continua vigente.")
        audio_id = joined[0]
        audio = state.artifacts[audio_id]
        if audio.status != "produced" or not audio.sha256:
            raise ValueError("La narración continua debe estar producida y registrada.")
        review_id = f"revision_auditiva_{audio_id}"
        if review_id in state.artifacts:
            return state
        record = {
            "approved_by": approved_by,
            "artifact_id": audio_id,
            "audio_manifest_id": state.active_audio_id,
            "decision": "APROBADA",
            "reviewed_at": utc_now().isoformat().replace("+00:00", "Z"),
            "sha256": audio.sha256,
        }
        content = json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        path = f"10_manifiestos/{review_id}.json"
        candidate = state.model_copy(deep=True)
        files = {}
        add_text(candidate, files, review_id, path, "audio_review", "orchestrator_general", content)
        candidate.tasks[review_id] = TaskRecord(
            agent_id="orchestrator_general",
            status="completed",
            input_artifacts=[state.active_audio_id, audio_id],
            output_artifacts=[review_id],
            input_sha256=audio.sha256,
            executor="local",
        )
        return self.projects.save(candidate, state.revision, generated_files=files)
