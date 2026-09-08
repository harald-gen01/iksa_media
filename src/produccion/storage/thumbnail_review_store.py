"""Registra revisión humana de miniatura sin crear otro checkpoint editorial."""

import json

from produccion.domain.models import TaskRecord, utc_now
from produccion.storage.production_files import add_text
from produccion.storage.project_store import ProjectStore


class ThumbnailReviewStore:
    def __init__(self, projects=None):
        self.projects = projects or ProjectStore()

    def approve(self, root, approved_by="usuario"):
        state, issues = self.projects.verify(root)
        if issues:
            raise ValueError("Hay artefactos ausentes o modificados; ejecuta verificar.")
        packaging_id = state.active_packaging_id
        if not packaging_id:
            raise ValueError("No existe un empaque vigente.")
        version = state.artifacts[packaging_id].version
        thumbnail_id = f"miniatura_youtube_v{version:03d}"
        thumbnail = state.artifacts.get(thumbnail_id)
        if thumbnail is None or thumbnail.status != "produced" or not thumbnail.sha256:
            raise ValueError("La miniatura vigente debe estar producida y registrada.")
        review_id = f"revision_{thumbnail_id}"
        if review_id in state.artifacts:
            return state
        reviewed_at = utc_now().isoformat().replace("+00:00", "Z")
        record = {
            "artifact_id": thumbnail_id,
            "approved_by": approved_by,
            "decision": "APROBADA",
            "reviewed_at": reviewed_at,
            "sha256": thumbnail.sha256,
            "version": version,
        }
        content = json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        path = f"10_manifiestos/{review_id}.json"
        candidate = state.model_copy(deep=True)
        files = {}
        add_text(
            candidate,
            files,
            review_id,
            path,
            "thumbnail_review",
            "orchestrator_general",
            content,
        )
        candidate.tasks[review_id] = TaskRecord(
            agent_id="orchestrator_general",
            status="completed",
            input_artifacts=[thumbnail_id],
            output_artifacts=[review_id],
            input_sha256=thumbnail.sha256,
            executor="local",
        )
        candidate.pending = [
            item for item in candidate.pending if not item.startswith("YouTube empaque:")
        ]
        candidate.pending.append(
            f"YouTube empaque: miniatura v{version:03d} aprobada; falta Control y Entrega."
        )
        return self.projects.save(candidate, state.revision, generated_files=files)
