"""Registra aportes existentes; recibir no equivale a verificar calidad o derechos."""

import json

from produccion.domain.contribution import ContributionReceipt
from produccion.domain.layout import contained_path
from produccion.domain.models import TaskRecord
from produccion.domain.states import WorkflowState
from produccion.storage.files import file_lock
from produccion.storage.production_files import add_text
from produccion.storage.project_store import ProjectStore

KINDS = {
    "host_video": "Contenido humano:",
    "music_track": "Música:",
    "youtube_thumbnail": "YouTube empaque:",
}


class ContributionStore:
    def __init__(self, projects=None):
        self.projects = projects or ProjectStore()

    def register(self, root, receipt: ContributionReceipt, expected_kind=None):
        state, issues = self.projects.verify(root)
        if issues:
            raise ValueError("Hay artefactos ausentes o modificados; ejecuta verificar.")
        if state.stage != WorkflowState.PRODUCTION:
            raise ValueError("Los aportes se registran durante PRODUCTION, antes del handoff.")
        with file_lock(contained_path(state.root, ".execution.lock")):
            state, issues = self.projects.verify(state.root)
            if issues:
                raise ValueError("El proyecto cambió durante el registro.")
            artifact = state.artifacts.get(receipt.artifact_id)
            if artifact is None or artifact.kind not in KINDS:
                raise ValueError("El aporte no corresponde a un pendiente del Hito 7.")
            if expected_kind and artifact.kind != expected_kind:
                raise ValueError("El recibo pertenece a otro departamento.")
            self._validate_receipt(artifact.kind, receipt)
            path = contained_path(state.root, artifact.path)
            if not path.is_file() or not path.stat().st_size:
                raise ValueError("El archivo aportado no existe o está vacío.")
            if self.projects.file_digest(path) != receipt.sha256:
                raise ValueError("El hash del archivo no corresponde al revisado.")
            receipt_id = f"recibo_{receipt.artifact_id}"
            content = (
                json.dumps(
                    {"target_path": artifact.path, "receipt": receipt.model_dump(mode="json")},
                    ensure_ascii=False,
                    sort_keys=True,
                    indent=2,
                )
                + "\n"
            )
            if artifact.status == "produced":
                saved = state.artifacts.get(receipt_id)
                if saved and contained_path(state.root, saved.path).read_text() == content:
                    return state
                raise ValueError("El archivo ya se registró con otro recibo; no se sustituye.")
            candidate = state.model_copy(deep=True)
            candidate.artifacts[receipt.artifact_id].status = "produced"
            candidate.artifacts[receipt.artifact_id].sha256 = receipt.sha256
            files = {}
            add_text(
                candidate,
                files,
                receipt_id,
                f"10_manifiestos/{receipt_id}.json",
                "contribution_receipt",
                "orchestrator_general",
                content,
            )
            candidate.tasks[receipt_id] = TaskRecord(
                agent_id="orchestrator_general",
                status="completed",
                input_artifacts=[receipt.artifact_id],
                output_artifacts=[receipt.artifact_id, receipt_id],
                input_sha256=receipt.sha256,
                executor="local",
            )
            self._pending(candidate, artifact.kind)
            return self.projects.save(candidate, state.revision, generated_files=files)

    @staticmethod
    def _validate_receipt(kind, receipt):
        if kind == "music_track" and (receipt.source_url is None or receipt.attribution is None):
            raise ValueError("Una pista exige enlace y atribución, incluso si no es requerida.")

    @staticmethod
    def _pending(state, kind):
        prefix = KINDS[kind]
        if any(a.kind == kind and a.status == "pending" for a in state.artifacts.values()):
            return
        state.pending = [p for p in state.pending if not p.startswith(prefix)]
        state.pending.append(f"{prefix} archivos recibidos; falta verificación de Control.")
