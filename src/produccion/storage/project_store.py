import hashlib
from pathlib import Path

from produccion.domain.layout import DIRECTORIES, absolute_root, contained_path
from produccion.domain.models import ProjectEvent, ProjectState, Transaction, utc_now
from produccion.domain.states import WorkflowState, allowed_transitions
from produccion.domain.workflow_mode import WorkflowMode
from produccion.storage.authorization import technical_brief_authorization
from produccion.storage.consumption_guards import validate_consumption_change
from produccion.storage.event_log import EventLog
from produccion.storage.execution_profiles import validate_profile_change
from produccion.storage.files import atomic_write, file_lock, sync_directory
from produccion.storage.workflow_guards import validate_workflow_change

MANIFEST = "project.json"
LOCK = ".project.lock"
JOURNAL = ".project.pending.json"
EVENTS = "10_manifiestos/events.jsonl"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def state_bytes(state: ProjectState) -> bytes:
    return (state.model_dump_json(indent=2) + "\n").encode()


class ProjectStore:
    """JSON canónico + journal recuperable. Soporta procesos locales macOS/Linux."""

    def _paths(self, root: Path) -> None:
        for relative in (*DIRECTORIES, MANIFEST, LOCK, JOURNAL, EVENTS):
            contained_path(root, relative)

    def _read_state(self, root: Path) -> ProjectState:
        state = ProjectState.model_validate_json(contained_path(root, MANIFEST).read_bytes())
        if state.root != root:
            raise ValueError(
                "La raíz registrada difiere de la carpeta; no se reubica automáticamente."
            )
        for artifact in state.artifacts.values():
            contained_path(root, artifact.path)
        return state

    def _check_log(self, root: Path, state: ProjectState) -> None:
        events = EventLog(contained_path(root, EVENTS)).read()
        if len(events) != state.revision + 1 or any(
            e.project_id != state.project_id or e.revision != i for i, e in enumerate(events)
        ):
            raise ValueError("El manifiesto y la bitácora no coinciden.")
        if events[-1].state_sha256 != digest(contained_path(root, MANIFEST).read_bytes()):
            raise ValueError("El manifiesto fue modificado fuera del almacén.")

    def _load(self, root: Path) -> ProjectState:
        self._paths(root)
        if (root / JOURNAL).exists():
            raise ValueError("Actualización interrumpida; ejecutar proyecto recuperar --ruta RUTA.")
        state = self._read_state(root)
        self._check_log(root, state)
        return state

    def load(self, root: Path) -> ProjectState:
        root = absolute_root(root)
        self._paths(root)
        with file_lock(root / LOCK, shared=True):
            return self._load(root)

    def _commit(self, root: Path, transaction: Transaction) -> None:
        self._paths(root)
        state = transaction.state
        data = state_bytes(state)
        event = transaction.event
        if state.root != root or (
            event.project_id,
            event.revision,
            event.stage,
            event.state_sha256,
        ) != (state.project_id, state.revision, state.stage, digest(data)):
            raise ValueError("Transacción inválida.")
        manifest = root / MANIFEST
        current_hash = digest(manifest.read_bytes()) if manifest.exists() else None
        if current_hash not in (transaction.previous_sha256, digest(data)):
            raise ValueError("Conflicto de recuperación; se conserva el manifiesto actual.")
        for artifact in state.artifacts.values():
            contained_path(root, artifact.path)
        for relative in DIRECTORIES:
            contained_path(root, relative).mkdir(exist_ok=True)
        artifacts = {a.path: a for a in state.artifacts.values()}
        for relative, content in transaction.files.items():
            path = contained_path(root, relative)
            artifact = artifacts.get(relative)
            if artifact is None or artifact.sha256 != digest(content.encode()):
                raise ValueError("Archivo de transacción sin contrato y hash correspondientes.")
            if path.exists() and path.read_bytes() != content.encode():
                raise ValueError(f"No se sobrescribe un archivo existente: {relative}")
        for relative, content in transaction.files.items():
            path = contained_path(root, relative)
            if not path.exists():
                atomic_write(path, content.encode())
        if current_hash != digest(data):
            atomic_write(manifest, data)
        EventLog(contained_path(root, EVENTS)).append(event)
        (root / JOURNAL).unlink()
        sync_directory(root)

    def _transaction(
        self,
        state: ProjectState,
        previous: bytes | None,
        files: dict[str, str] | None = None,
    ) -> None:
        event = ProjectEvent(
            project_id=state.project_id,
            revision=state.revision,
            stage=state.stage,
            kind="created" if previous is None else "updated",
            timestamp=state.updated_at,
            state_sha256=digest(state_bytes(state)),
        )
        tx = Transaction(
            previous_sha256=digest(previous) if previous is not None else None,
            state=state,
            event=event,
            files=files or {},
        )
        atomic_write(state.root / JOURNAL, tx.model_dump_json(indent=2).encode())
        self._commit(state.root, tx)

    def create(self, state: ProjectState, *, allow_nonempty: bool = False) -> ProjectState:
        state = ProjectState.model_validate(state.model_dump())
        root = absolute_root(state.root)
        state.root = root
        if state.stage != WorkflowState.IDEA or state.revision != 0:
            raise ValueError("Un proyecto nuevo inicia en IDEA, revisión 0.")
        if (
            state.artifacts or state.approvals or state.tasks or state.active_promotion_id
            or state.consumption_policy_id or state.consumption_ledger_id or state.automation
        ):
            raise ValueError("Un proyecto nuevo no contiene resultados previos.")
        root.mkdir(parents=True, exist_ok=True)
        self._paths(root)
        with file_lock(root / LOCK):
            if (root / MANIFEST).exists() or (root / JOURNAL).exists():
                return self._load(root)
            occupied = [p for p in root.iterdir() if p.name not in (LOCK, ".DS_Store")]
            if occupied and not allow_nonempty:
                raise ValueError(
                    "Carpeta no vacía; usar --permitir-no-vacia para conservar e incorporar."
                )
            for relative in DIRECTORIES:
                path = contained_path(root, relative)
                if path.exists() and not path.is_dir():
                    raise ValueError(
                        f"Una carpeta requerida está ocupada por un archivo: {relative}"
                    )
            if (root / EVENTS).exists():
                raise ValueError("Ya existe una bitácora sin manifiesto; requiere revisión manual.")
            self._transaction(state, None)
            return state

    def save(
        self,
        state: ProjectState,
        expected_revision: int,
        generated_files: dict[str, str] | None = None,
    ) -> ProjectState:
        candidate = ProjectState.model_validate(state.model_dump())
        generated_files = generated_files or {}
        root = absolute_root(candidate.root)
        self._paths(root)
        with file_lock(root / LOCK):
            old = self._load(root)
            if old.revision != expected_revision or candidate.revision != expected_revision:
                raise ValueError("Conflicto de revisión; vuelve a cargar el proyecto.")
            for field in ("project_id", "root", "channel_id", "channel_profile", "created_at"):
                if getattr(old, field) != getattr(candidate, field):
                    raise ValueError(f"No se puede cambiar la identidad o perfil fijado: {field}")
            for key, artifact in old.artifacts.items():
                if artifact.status == "approved" and candidate.artifacts.get(key) != artifact:
                    raise ValueError("No se puede sustituir un artefacto aprobado.")
            if candidate.approvals[: len(old.approvals)] != old.approvals:
                raise ValueError("No se pueden eliminar o cambiar aprobaciones registradas.")
            validate_profile_change(old, candidate, generated_files)
            validate_consumption_change(old, candidate, generated_files)
            profile_revision = bool(old.execution_profile_id) and (
                old.execution_profile_id != candidate.execution_profile_id
            )
            validate_workflow_change(old, candidate, generated_files)
            if candidate.stage != old.stage:
                if not profile_revision and candidate.stage not in allowed_transitions(
                    old.stage, commercial=old.workflow_mode == WorkflowMode.COMMERCIAL
                ):
                    raise ValueError("Transición de etapa no permitida.")
                if candidate.stage in (WorkflowState.WRITING, WorkflowState.VALIDATING):
                    if (
                        not profile_revision and old.stage != WorkflowState.AWAITING_BRIEF_APPROVAL
                        and old.validator_round >= 3
                    ):
                        raise ValueError("No existe una cuarta ronda editorial.")
                checkpoint = {
                    WorkflowState.AWAITING_BRIEF_APPROVAL: (WorkflowState.WRITING, "brief"),
                    WorkflowState.AWAITING_SCRIPT_APPROVAL: (WorkflowState.PRODUCTION, "guion"),
                }.get(old.stage)
                if checkpoint and candidate.stage == checkpoint[0]:
                    active_id = (
                        candidate.active_brief_id
                        if checkpoint[1] == "brief"
                        else candidate.active_script_id
                    )
                    version = (
                        candidate.brief_version
                        if checkpoint[1] == "brief"
                        else candidate.script_version
                    )
                    if not any(
                        a.checkpoint == checkpoint[1]
                        and a.version == version
                        and active_id is not None
                        and a.artifact_id == active_id
                        for a in candidate.approvals
                    ) and not (
                        checkpoint[1] == "brief"
                        and technical_brief_authorization(candidate, active_id, generated_files)
                    ):
                        raise ValueError("Falta aprobación de la versión actual.")
            if candidate.validator_round < old.validator_round and not (
                old.stage == WorkflowState.AWAITING_BRIEF_APPROVAL
                and candidate.stage == WorkflowState.WRITING
                and candidate.editorial_cycle == old.editorial_cycle + 1
            ):
                raise ValueError("Las rondas solo se reinician al aprobar un nuevo brief.")
            if not set(generated_files).issubset({a.path for a in candidate.artifacts.values()}):
                raise ValueError("Archivos generados sin registro de artefacto.")
            for artifact in candidate.artifacts.values():
                path = contained_path(root, artifact.path)
                if artifact.path in generated_files:
                    content = generated_files[artifact.path].encode()
                    if digest(content) != artifact.sha256:
                        raise ValueError("El hash no coincide con el archivo generado.")
                    if path.exists() and path.read_bytes() != content:
                        raise ValueError(f"No se sobrescribe un archivo existente: {artifact.path}")
                    if not path.parent.is_dir():
                        raise ValueError("La carpeta del artefacto no existe.")
                    continue
                if artifact.status != "pending":
                    if not path.is_file() or self.file_digest(path) != artifact.sha256:
                        raise ValueError(f"Artefacto ausente o modificado: {artifact.path}")
            if candidate == old:
                return old
            candidate.revision += 1
            candidate.updated_at = utc_now()
            self._transaction(candidate, (root / MANIFEST).read_bytes(), generated_files)
            return candidate

    def recover(self, root: Path) -> ProjectState:
        root = absolute_root(root)
        self._paths(root)
        with file_lock(root / LOCK):
            journal = root / JOURNAL
            if journal.exists():
                tx = Transaction.model_validate_json(journal.read_bytes())
                self._commit(root, tx)
            return self._load(root)

    def record_automation(self, root, operation):
        """Solo cambia el estado operativo; permite informar artefactos dañados."""
        from produccion.domain.automation import AutomationState

        operation = AutomationState.model_validate(operation)
        root = absolute_root(root)
        with file_lock(contained_path(root, LOCK)):
            state = self._load(root)
            if state.automation == operation:
                return state
            state.automation = operation
            state.revision += 1
            state.updated_at = utc_now()
            self._transaction(state, (root / MANIFEST).read_bytes())
            return state

    @staticmethod
    def file_digest(path: Path) -> str:
        with path.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    def verify(self, root: Path) -> tuple[ProjectState, list[str]]:
        root = absolute_root(root)
        self._paths(root)
        with file_lock(root / LOCK, shared=True):
            state = self._load(root)
            issues = [f"Falta carpeta: {p}" for p in DIRECTORIES if not (root / p).is_dir()]
            for artifact in state.artifacts.values():
                path = contained_path(root, artifact.path)
                if artifact.status == "pending":
                    continue
                if not path.is_file():
                    issues.append(f"Falta archivo: {artifact.path} ({artifact.producer})")
                elif self.file_digest(path) != artifact.sha256:
                    issues.append(f"Archivo modificado: {artifact.path} ({artifact.producer})")
            if state.workflow_mode == WorkflowMode.COMMERCIAL:
                try:
                    validate_workflow_change(state, state, {})
                except (ValueError, OSError, KeyError, TypeError) as error:
                    issues.append(f"Autorización comercial inválida: {error}")
            if state.execution_profile_id:
                try:
                    validate_profile_change(state, state, {})
                except (ValueError, OSError, KeyError, TypeError):
                    issues.append("Perfil de ejecución ausente o inválido.")
            if state.consumption_policy_id or state.consumption_ledger_id:
                try:
                    validate_consumption_change(state, state, {})
                except (ValueError, OSError, KeyError, TypeError):
                    issues.append("Política o registro de consumo ausente o inválido.")
            return state, issues
