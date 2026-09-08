"""Production Packager local: publica una entrega ya validada."""

from produccion.domain.delivery import DeliveryManifest, ProductionValidation
from produccion.domain.layout import contained_path
from produccion.domain.models import TaskRecord
from produccion.domain.states import WorkflowState
from produccion.orchestration.control import ControlCoordinator
from produccion.storage.delivery_store import DeliveryStore
from produccion.storage.files import file_lock
from produccion.storage.production_files import add_text
from produccion.storage.project_store import ProjectStore


def handoff_pending(state, manifest):
    kinds = {item.kind for item in manifest.pending_human}
    messages = []
    if "host_video" in kinds:
        messages.append("Contenido humano: generar o grabar los videos usando los textos exactos.")
    if "music_track" in kinds:
        messages.append("Música: el usuario debe buscar y registrar una pista por escena.")
    messages.extend(
        item for item in state.pending if item.startswith("YouTube metadatos:")
    )
    return messages


class DeliveryCoordinator:
    def __init__(self, projects=None):
        self.projects = projects or ProjectStore()
        self.control = ControlCoordinator(self.projects)
        self.packages = DeliveryStore()

    @staticmethod
    def load_validation(state):
        artifact = state.artifacts[state.active_validation_id]
        return ProductionValidation.model_validate_json(
            contained_path(state.root, artifact.path).read_bytes()
        )

    def package(self, root):
        initial = self.projects.load(root)
        with file_lock(contained_path(initial.root, ".execution.lock")):
            state, validation = self.control.validate(initial.root)
            if validation.verdict != "READY_FOR_EDIT":
                raise ValueError(
                    f"Control dictaminó {validation.verdict}; corrige el diagnóstico primero."
                )
            if state.active_delivery_id:
                artifact = state.artifacts[state.active_delivery_id]
                manifest = DeliveryManifest.model_validate_json(
                    contained_path(state.root, artifact.path).read_bytes()
                )
                if manifest != self.packages.build(state, validation):
                    raise ValueError("El paquete registrado difiere de READY_FOR_EDIT.")
                pending = handoff_pending(state, manifest)
                if state.pending == pending:
                    return state, manifest
                candidate = state.model_copy(deep=True)
                candidate.pending = pending
                return self.projects.save(candidate, state.revision), manifest
            manifest = self.packages.build(state, validation)
            candidate = state.model_copy(deep=True)
            key = f"entrega_{state.active_validation_id}"
            files = {}
            content = manifest.model_dump_json(indent=2) + "\n"
            add_text(
                candidate,
                files,
                key,
                f"10_manifiestos/{key}.json",
                "delivery_manifest",
                "production_packager",
                content,
            )
            candidate.active_delivery_id = key
            candidate.tasks[key] = TaskRecord(
                agent_id="production_packager",
                status="completed",
                input_artifacts=[state.active_validation_id, *validation.checked_artifact_ids],
                output_artifacts=[key],
                executor="local",
            )
            candidate.stage = WorkflowState.READY_FOR_EDIT
            candidate.pending = handoff_pending(candidate, manifest)
            saved = self.projects.save(candidate, state.revision, generated_files=files)
            return saved, manifest
