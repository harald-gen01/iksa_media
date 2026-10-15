import json
from pathlib import Path
from typing import Literal
from uuid import uuid4

from pydantic import Field, JsonValue

from produccion.agents.contracts import AgentRequest, AgentResult, ResearchOutput, ValidationOutput
from produccion.agents.executor import AgentExecutor, validate_request
from produccion.agents.registry import AgentRegistry
from produccion.domain.layout import contained_path
from produccion.domain.models import (
    ApprovalRecord,
    ArtifactRecord,
    ProjectState,
    Record,
    TaskRecord,
)
from produccion.domain.states import WorkflowState
from produccion.domain.workflow_mode import WorkflowMode
from produccion.orchestration.claims import ClaimAuditCoordinator, audit_markdown
from produccion.orchestration.departments import (
    EditorialCoordinator,
    InvestigationCoordinator,
    coordinator_report,
    idea_id,
    read_input,
    research_markdown,
)
from produccion.orchestration.execution_authorization import require_execution_authorization
from produccion.orchestration.hito7 import ROLES as HITO7_ROLES
from produccion.orchestration.hito7 import Hito7Coordinator
from produccion.orchestration.invalidation import invalidate_script_derivatives
from produccion.orchestration.music_guide import MusicGuideCoordination
from produccion.orchestration.promotion import promote_script
from produccion.orchestration.visual import VisualCoordinator
from produccion.storage.execution_profiles import check_execution, ensure_profile
from produccion.storage.files import atomic_write, file_lock
from produccion.storage.hito7_store import Hito7Store
from produccion.storage.hito7_store import specification as hito7_specification
from produccion.storage.project_store import ProjectStore, digest
from produccion.storage.visual_store import VisualStore


class Action(Record):
    agent_id: str
    stage: WorkflowState
    revision: int = Field(ge=0)


class Attempt(Record):
    request: AgentRequest
    status: Literal["started", "result_ready", "rejected", "UNKNOWN_EXTERNAL_RESULT"]
    result: AgentResult | None = None
    diagnostic: str | None = None


class ContractViolation(ValueError):
    def __init__(self, message: str, diagnostic_code: str):
        super().__init__(message)
        self.diagnostic_code = diagnostic_code


def canonical(data: object) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class WorkflowEngine:
    def __init__(self, registry: AgentRegistry, store: ProjectStore | None = None):
        self.registry = registry
        self.store = store or ProjectStore()

    def validate_output(
        self, project: ProjectState, request: AgentRequest, result: AgentResult
    ) -> None:
        if request.agent_id == "music_producer":
            MusicGuideCoordination(self.registry, self.store).validate(project, result.output)
        elif request.agent_id in HITO7_ROLES:
            Hito7Coordinator(self.registry, self.store).validate(
                project, request.agent_id, result.output
            )
        if request.agent_id == "claim_auditor":
            ClaimAuditCoordinator().validate(project, result.output)
            if result.executor == "gemini":
                ClaimAuditCoordinator().validate_retrievals(project, result)
        if request.agent_id == "visual_producer":
            VisualCoordinator(self.registry, self.store).validate(project, result.output)
        if request.agent_id == "validator":
            EditorialCoordinator().accept_verdict(
                project.model_copy(deep=True),
                ValidationOutput.model_validate(result.output),
                "pending",
            )
        if request.agent_id == "research_producer" and result.executor == "openai":
            from produccion.orchestration.research_feedback import (
                allowed_source_urls,
                canonical,
            )

            output = ResearchOutput.model_validate(result.output)
            if not result.web_sources:
                raise ContractViolation(
                    "Las fuentes requieren una búsqueda web registrada.",
                    "research_sources_missing",
                )
            allowed = allowed_source_urls(project, request, result)
            if any(canonical(source.url) not in allowed for source in output.fuentes):
                raise ContractViolation(
                    "Las fuentes deben corresponder a la búsqueda web registrada.",
                    "research_source_not_observed",
                )

    def approval_target(self, project: ProjectState, checkpoint: str) -> str:
        if checkpoint == "guion" and project.workflow_mode == WorkflowMode.COMMERCIAL:
            raise ValueError("El modo comercial usa promoción automática; no aprobación humana.")
        if checkpoint == "brief" and project.stage == WorkflowState.AWAITING_BRIEF_APPROVAL:
            return project.active_brief_id
        if checkpoint == "guion" and project.stage == WorkflowState.AWAITING_SCRIPT_APPROVAL:
            if project.last_verdict not in ("APROBADO", "APROBADO CON OBSERVACIONES"):
                raise ValueError("El guion aún no tiene veredicto aprobatorio.")
            return project.active_script_id
        raise ValueError("El proyecto no está esperando esta aprobación.")

    def record_approval(
        self,
        root: Path,
        checkpoint: str,
        version: int,
        sha256: str,
        approved_by: str,
        expected_revision: int,
    ) -> ProjectState:
        project, issues = self.store.verify(root)
        if issues:
            raise ValueError("No se puede aprobar: hay archivos faltantes o modificados.")
        if project.revision != expected_revision:
            raise ValueError("La revisión cambió durante la aprobación.")
        key = self.approval_target(project, checkpoint)
        artifact = project.artifacts[key]
        if (artifact.version, artifact.sha256) != (version, sha256):
            raise ValueError("La versión o hash revisados no corresponden al artefacto vigente.")
        candidate = project.model_copy(deep=True)
        candidate.artifacts[key].status = "approved"
        display_id = key + "_lectura"
        candidate.artifacts[display_id].status = "approved"
        candidate.approvals.append(
            ApprovalRecord(
                checkpoint=checkpoint,
                artifact_id=key,
                version=version,
                sha256=sha256,
                approved_by=approved_by,
            )
        )
        files = {}
        if checkpoint == "brief":
            if candidate.workflow_mode == WorkflowMode.COMMERCIAL:
                invalidate_script_derivatives(candidate)
            candidate.editorial_cycle += 1
            candidate.validator_round = 0
            candidate.active_script_id = None
            candidate.active_diagnosis_id = None
            candidate.last_verdict = None
            candidate.stage = WorkflowState.WRITING
        else:
            previous_script_approval = any(
                approval.checkpoint == "guion" and approval.artifact_id != key
                for approval in project.approvals
            )
            text = read_input(project, display_id).content + "\n"
            path = f"02_guion/aprobado/guion_v{version:03d}.txt"
            files[path] = text
            candidate.artifacts[f"guion_aprobado_v{version:03d}"] = ArtifactRecord(
                path=path,
                kind="approved_script_text",
                version=version,
                status="approved",
                sha256=digest(text.encode()),
                producer="writer",
            )
            if previous_script_approval:
                invalidate_script_derivatives(candidate)
            candidate.stage = WorkflowState.PRODUCTION
        return self.store.save(candidate, expected_revision, generated_files=files)

    def advance(self, root: Path, executor: AgentExecutor) -> ProjectState:
        """Continúa hasta un checkpoint o hasta producción; nunca registra aprobaciones."""
        _, issues = self.store.verify(root)
        if issues:
            raise ValueError(
                "El proyecto tiene archivos modificados; incorpora la enmienda o verifica."
            )
        for _ in range(10):
            state = self.store.load(root)
            if state.stage == WorkflowState.PRODUCTION:
                from produccion.orchestration.audio import AudioCoordinator

                department = AudioCoordinator(self.registry, self.store)
                if not state.active_cuts_id:
                    return department.cut(root)
                return state
            actions = self.next_actions(state)
            if not actions:
                if state.stage in (
                    WorkflowState.AWAITING_BRIEF_APPROVAL,
                    WorkflowState.AWAITING_SCRIPT_APPROVAL,
                    WorkflowState.PRODUCTION,
                ):
                    return state
                raise ValueError("La etapa no tiene una acción válida; revisa entradas y rondas.")
            if actions[0].agent_id == "idea_producer":
                raise ValueError("Primero ejecuta Idea Producer con la entrada inicial.")
            state = self.run(root, actions[0].agent_id, None, executor)
            if state.stage.name.startswith("AWAITING"):
                return state
        raise ValueError("Límite de acciones por ejecución alcanzado; revisa el proyecto.")

    def next_actions(self, project: ProjectState) -> list[Action]:
        if project.stage == WorkflowState.AUDITING_CLAIMS:
            return [
                Action(agent_id="claim_auditor", stage=project.stage, revision=project.revision)
            ]
        if project.stage == WorkflowState.PRODUCTION:
            try:
                read_input(project, project.active_script_id, approved=True)
            except (ValueError, OSError):
                return []
            if not project.active_cuts_id:
                return [
                    Action(agent_id="script_cutter", stage=project.stage, revision=project.revision)
                ]
            actions = []
            if not project.active_claim_audit_id:
                actions.append(
                    Action(agent_id="claim_auditor", stage=project.stage, revision=project.revision)
                )
            if any(a.kind == "audio" and a.status == "pending" for a in project.artifacts.values()):
                actions.extend(
                    [
                        Action(
                            agent_id="audio_producer",
                            stage=project.stage,
                            revision=project.revision,
                        )
                    ]
                )
            visual = VisualCoordinator(self.registry, self.store)
            if not project.active_visual_plan_id:
                actions.append(
                    Action(
                        agent_id="visual_producer", stage=project.stage, revision=project.revision
                    )
                )
            elif visual.plan_requires_revision(project):
                actions.append(
                    Action(
                        agent_id="visual_producer",
                        stage=project.stage,
                        revision=project.revision,
                    )
                )
            elif not project.active_visual_assets_id:
                actions.append(
                    Action(
                        agent_id="visual_asset_producer",
                        stage=project.stage,
                        revision=project.revision,
                    )
                )
            hito7_coordinator = Hito7Coordinator(self.registry, self.store)
            hito7 = (
                ("host_segments_writer", project.active_host_segments_id),
                ("music_producer", project.active_music_id),
                ("packaging_producer", project.active_packaging_id),
            )
            actions.extend(
                Action(agent_id=role, stage=project.stage, revision=project.revision)
                for role, active in hito7
                if not active or hito7_coordinator.requires_revision(project, role)
            )
            if project.active_packaging_id and (
                not project.active_metadata_id
                or hito7_coordinator.requires_revision(project, "metadata_producer")
            ):
                actions.append(
                    Action(
                        agent_id="metadata_producer",
                        stage=project.stage,
                        revision=project.revision,
                    )
                )
            required = (
                project.active_audio_id,
                project.active_claim_audit_id,
                project.active_visual_plan_id,
                project.active_visual_assets_id,
                project.active_host_segments_id,
                project.active_music_id,
                project.active_packaging_id,
                project.active_metadata_id,
            )
            if all(required):
                role = (
                    "production_packager"
                    if project.active_validation_id
                    else "production_validator"
                )
                if not project.active_delivery_id:
                    actions.append(
                        Action(agent_id=role, stage=project.stage, revision=project.revision)
                    )
            return actions
        if project.stage == WorkflowState.IDEA and (
            (project.execution_profile_id and not project.active_idea_id) or not any(
            t.agent_id == "idea_producer" and t.status == "completed"
            for t in project.tasks.values()
        )):
            return [
                Action(agent_id="idea_producer", stage=project.stage, revision=project.revision)
            ]
        if project.stage == WorkflowState.RESEARCH and idea_id(project):
            return [
                Action(agent_id="research_producer", stage=project.stage, revision=project.revision)
            ]
        if project.stage in (WorkflowState.WRITING, WorkflowState.VALIDATING):
            if project.validator_round >= 3 or project.editorial_cycle < 1:
                return []
            try:
                read_input(project, project.active_brief_id, approved=True)
            except (ValueError, OSError):
                return []
            role = "writer" if project.stage == WorkflowState.WRITING else "validator"
            return [Action(agent_id=role, stage=project.stage, revision=project.revision)]
        return []

    def build_payload(self, project: ProjectState, agent_id: str) -> dict:
        if agent_id == "claim_auditor":
            return ClaimAuditCoordinator().payload(project)
        if agent_id == "music_producer":
            return MusicGuideCoordination(self.registry, self.store).payload(project)
        if agent_id in HITO7_ROLES:
            return Hito7Coordinator(self.registry, self.store).payload(project, agent_id)
        if agent_id == "visual_producer":
            return VisualCoordinator(self.registry, self.store).payload(project)
        if agent_id == "research_producer":
            return InvestigationCoordinator().payload(project)
        if agent_id in ("writer", "validator"):
            return EditorialCoordinator().payload(project, agent_id)
        raise ValueError("Idea Producer requiere una entrada inicial del usuario.")

    def prepare(
        self,
        project: ProjectState,
        agent_id: str,
        payload: dict[str, JsonValue],
        executor: AgentExecutor,
        retry_note: str | None = None,
    ) -> AgentRequest:
        spec = self.registry.get(agent_id)
        require_execution_authorization(project, executor.name)
        if not any(a.agent_id == agent_id for a in self.next_actions(project)):
            raise ValueError("Agente no habilitado para esta etapa o aún no integrado.")
        check_execution(project, executor.name, executor.model_for(agent_id), agent_id,
                        self.registry.instruction_hash(agent_id))
        if agent_id != "idea_producer" and payload != self.build_payload(project, agent_id):
            raise ValueError("Las entradas deben proceder de los artefactos vigentes del proyecto.")
        validated = spec.input_type.model_validate(payload)
        data = dict(
            project_id=project.project_id,
            revision=project.revision,
            stage=project.stage,
            agent_id=agent_id,
            instruction_sha256=self.registry.instruction_hash(agent_id),
            contract_version=spec.contract_version,
            channel=project.channel_profile,
            executor=executor.name,
            model=executor.model_for(agent_id),
            input=validated.model_dump(mode="json"),
            retry_note=retry_note,
        )
        temporary = AgentRequest(request_id="0" * 64, **data)
        request_id = digest(
            canonical(temporary.model_dump(mode="json", exclude={"request_id"})).encode()
        )
        return temporary.model_copy(update={"request_id": request_id})

    def apply_result(
        self,
        project: ProjectState,
        request: AgentRequest,
        result: AgentResult,
    ) -> ProjectState:
        validate_request(self.registry, request)
        consumption_provenance = {}
        if project.workflow_mode == WorkflowMode.COMMERCIAL and request.executor != "simulated":
            from produccion.storage.consumption_receipts import authorize_result

            require_execution_authorization(project, request.executor)
            consumption_provenance = authorize_result(project, request, result)
        check_execution(project, request.executor, request.model, request.agent_id,
                        request.instruction_sha256)
        if (request.project_id, request.revision, request.stage, request.channel) != (
            project.project_id,
            project.revision,
            project.stage,
            project.channel_profile,
        ):
            raise ValueError("Resultado de otro proyecto, etapa, perfil o revisión obsoleta.")
        if not any(a.agent_id == request.agent_id for a in self.next_actions(project)):
            raise ValueError("Acción no habilitada.")
        if (result.request_id, result.agent_id, result.executor, result.model) != (
            request.request_id,
            request.agent_id,
            request.executor,
            request.model,
        ):
            raise ValueError("El resultado no corresponde a la solicitud.")
        spec = self.registry.get(request.agent_id)
        output = spec.output_type.model_validate(result.output)
        if request.agent_id != "idea_producer" and request.input != self.build_payload(
            project, request.agent_id
        ):
            raise ValueError("La entrada del resultado no corresponde al proyecto vigente.")
        self.validate_output(project, request, result)
        candidate = project.model_copy(deep=True)
        role = request.agent_id
        version = 1
        if role == "idea_producer":
            artifact_id = f"idea_{request.request_id}"
            path = f"01_investigacion/{artifact_id}.json"
            kind = "idea"
            candidate.active_idea_id = artifact_id
            candidate.stage = WorkflowState.RESEARCH
        elif role == "research_producer":
            version = project.brief_version + 1
            artifact_id = f"brief_v{version:03d}"
            path = f"01_investigacion/{artifact_id}.json"
            kind = "brief"
            InvestigationCoordinator().accept(candidate, output, artifact_id)
        elif role == "writer":
            if candidate.workflow_mode == WorkflowMode.COMMERCIAL:
                invalidate_script_derivatives(candidate)
            version = project.script_version + 1
            artifact_id = f"guion_v{version:03d}"
            path = f"02_guion/versiones/{artifact_id}.json"
            kind = "script"
            candidate.script_version = version
            candidate.active_script_id = artifact_id
            candidate.active_claim_audit_id = None
            candidate.stage = WorkflowState.VALIDATING
        elif role == "visual_producer":
            previous = project.artifacts.get(project.active_visual_plan_id or "")
            version = max(
                project.visual_plan_version,
                previous.version if previous is not None else 0,
            ) + 1
            artifact_id = f"plan_visual_v{version:03d}"
            path = f"05_plan_visual/{artifact_id}.json"
            kind = "visual_plan"
            candidate.visual_plan_version = version
        elif role == "claim_auditor":
            version = project.script_version
            artifact_id = f"mapa_afirmaciones_v{version:03d}"
            if artifact_id in project.artifacts and project.execution_profile_id:
                artifact_id += f"_r{project.revision:06d}"
            path = f"02_guion/versiones/{artifact_id}.json"
            kind = "claim_audit"
            ClaimAuditCoordinator().accept(candidate, output, artifact_id)
        elif role in HITO7_ROLES:
            _, _, _, active = hito7_specification(role)
            previous = project.artifacts.get(getattr(project, active) or "")
            version = max(
                (a.version for a in project.artifacts.values() if a.producer == role),
                default=previous.version if previous else 0,
            ) + 1
            artifact_id, path, kind, _ = hito7_specification(role, version)
        else:
            version = project.script_version
            artifact_id = f"diagnostico_v{version:03d}"
            if artifact_id in project.artifacts and project.execution_profile_id:
                artifact_id += f"_r{project.revision:06d}"
            path = f"02_guion/versiones/{artifact_id}.json"
            kind = "diagnosis"
            EditorialCoordinator().accept_verdict(candidate, output, artifact_id)
        provenance = dict(consumption_provenance)
        if request.input.get("production_review"):
            provenance["production_feedback_id"] = request.input["production_review"]["artifact_id"]
        if request.input.get("previous_plan"):
            provenance["previous_plan_id"] = request.input["previous_plan"]["artifact_id"]
        if project.execution_profile_id:
            provenance["execution_profile_id"] = project.execution_profile_id
        if result.executor == "gemini":
            provenance["source_retrievals"] = [s.model_dump() for s in result.source_retrievals]
        if project.workflow_mode == WorkflowMode.COMMERCIAL:
            provenance["editorial_cycle"] = project.editorial_cycle
            provenance["validator_round"] = candidate.validator_round
            provenance["input_refs"] = {
                name: {field: value[field] for field in ("artifact_id", "version", "sha256")}
                for name, value in request.input.items()
                if isinstance(value, dict) and "artifact_id" in value
            }
        content = (
            canonical(
                {
                    "request_id": request.request_id,
                    "project_id": str(project.project_id),
                    "agent_id": request.agent_id,
                    "artifact_id": artifact_id,
                    "version": version,
                    "status": "produced",
                    "executor": result.executor,
                    "model": result.model,
                    "instruction_sha256": request.instruction_sha256,
                    "contract_version": request.contract_version,
                    "output": output.model_dump(mode="json"),
                    "web_sources": result.web_sources,
                    **provenance,
                }
            )
            + "\n"
        )
        candidate.artifacts[artifact_id] = ArtifactRecord(
            path=path,
            kind=kind,
            version=version,
            status="produced",
            sha256=digest(content.encode()),
            producer=request.agent_id,
        )
        candidate.tasks[request.request_id] = TaskRecord(
            agent_id=request.agent_id,
            status="completed",
            input_artifacts=[
                value["artifact_id"]
                for value in request.input.values()
                if isinstance(value, dict) and "artifact_id" in value
            ],
            output_artifacts=[artifact_id],
            request_id=request.request_id,
            input_sha256=digest(canonical(request.input).encode()),
            instruction_sha256=request.instruction_sha256,
            executor=result.executor,
            model=result.model,
        )
        files = {path: content}
        if role == "visual_producer":
            return VisualStore(self.store).plan(candidate, request, output, artifact_id, files)
        if role in HITO7_ROLES:
            return Hito7Store(self.store).accept(
                candidate, request, role, output, files, artifact_id
            )
        if role == "claim_auditor":
            display = audit_markdown(output)
            display_id = artifact_id + "_lectura"
            display_path = path.removesuffix(".json") + ".md"
            files[display_path] = display
            candidate.artifacts[display_id] = ArtifactRecord(
                path=display_path,
                kind="claim_audit_display",
                version=version,
                status="produced",
                sha256=digest(display.encode()),
                producer=role,
            )
            candidate.tasks[request.request_id].output_artifacts.append(display_id)
            if (candidate.workflow_mode == WorkflowMode.COMMERCIAL
                    and candidate.stage == WorkflowState.AWAITING_SCRIPT_APPROVAL):
                promote_script(candidate, files)
            return self.store.save(candidate, project.revision, generated_files=files)
        if role != "idea_producer":
            if role == "research_producer":
                display = research_markdown(output)
            elif role == "writer":
                display = output.script + "\n"
            else:
                display = (
                    f"# {output.verdict}\n\n{output.rationale}\n\n"
                    + "\n".join(
                        f"- {issue.problem} → {issue.location} → {issue.correction_goal}"
                        for issue in output.issues
                    )
                    + "\n"
                )
            display_path = path.removesuffix(".json") + (".txt" if role == "writer" else ".md")
            display_id = artifact_id + "_lectura"
            files[display_path] = display
            candidate.artifacts[display_id] = ArtifactRecord(
                path=display_path,
                kind=kind + "_display",
                version=version,
                status="produced",
                sha256=digest(display.encode()),
                producer=role,
            )
            coordinator = (
                InvestigationCoordinator()
                if role == "research_producer"
                else EditorialCoordinator()
            )
            report = coordinator_report(candidate, [artifact_id, display_id])
            report_path = f"10_manifiestos/{coordinator.agent_id}_{request.request_id}.json"
            report_content = report.model_dump_json(indent=2) + "\n"
            files[report_path] = report_content
            candidate.artifacts[f"coordinacion_{request.request_id}"] = ArtifactRecord(
                path=report_path,
                kind="coordination",
                version=version,
                status="produced",
                sha256=digest(report_content.encode()),
                producer=coordinator.agent_id,
            )
            candidate.tasks[request.request_id].output_artifacts.extend(
                [display_id, f"coordinacion_{request.request_id}"]
            )
            return self.store.save(candidate, project.revision, generated_files=files)
        return self.store.save(candidate, project.revision, generated_files=files)

    def reopen_rejected_claim_audit(self, root: Path) -> ProjectState:
        project, issues = self.store.verify(root)
        if issues or project.stage != WorkflowState.PRODUCTION:
            raise ValueError("La corrección factual exige un proyecto íntegro en PRODUCTION.")
        key = project.active_claim_audit_id
        if not key:
            raise ValueError("No existe una auditoría factual vigente.")
        document = json.loads(read_input(project, key).content)
        from produccion.domain.claims import ClaimAudit

        audit = ClaimAudit.model_validate(document["output"])
        if audit.overall_verdict != "RECHAZADO" or project.validator_round >= 3:
            raise ValueError("La auditoría no habilita otra ronda del Writer.")
        candidate = project.model_copy(deep=True)
        candidate.stage = WorkflowState.WRITING
        return self.store.save(candidate, project.revision)

    def run(
        self,
        root: Path,
        agent_id: str,
        payload: dict[str, JsonValue] | None,
        executor: AgentExecutor,
        *,
        retry: bool = False,
    ) -> ProjectState:
        if agent_id == "production_validator":
            from produccion.orchestration.control import ControlCoordinator

            if payload is not None:
                raise ValueError("Production Validator usa el estado vigente; no entradas libres.")
            state, report = ControlCoordinator(self.store).validate(root)
            if report.verdict != "READY_FOR_EDIT":
                raise ValueError(
                    f"Control dictaminó {report.verdict}; usa control validar para el detalle."
                )
            return state
        if agent_id == "production_packager":
            from produccion.orchestration.delivery import DeliveryCoordinator

            if payload is not None:
                raise ValueError(
                    "Production Packager usa el veredicto vigente; no entradas libres."
                )
            return DeliveryCoordinator(self.store).package(root)[0]
        if agent_id == "visual_asset_producer":
            if payload is not None:
                raise ValueError(
                    "Visual Asset Producer recibe el plan vigente; no entradas libres."
                )
            return VisualCoordinator(self.registry, self.store).prepare(root)
        if agent_id == "script_cutter":
            from produccion.orchestration.audio import AudioCoordinator

            if payload is not None:
                raise ValueError(
                    "Script Cutter recibe el guion vigente; usa cortes crear para opciones."
                )
            return AudioCoordinator(self.registry, self.store).cut(root)
        if agent_id == "audio_producer":
            raise ValueError("Usa audio generar --ruta RUTA para revisar y autorizar el lote.")
        project, issues = self.store.verify(root)
        if issues:
            raise ValueError(
                "El proyecto tiene archivos faltantes o modificados; ejecuta verificar."
            )
        # Bloqueo separado: el proveedor no mantiene cerrado el manifiesto durante su llamada.
        lock = contained_path(project.root, ".execution.lock")
        with file_lock(lock):
            project = self.store.load(project.root)
            if hasattr(executor, "for_role"):
                executor = executor.for_role(project, agent_id)
            if hasattr(executor, "execution_profile"):
                project = ensure_profile(project, executor.execution_profile, self.store)
            require_execution_authorization(project, executor.name)
            if agent_id == "claim_auditor" and hasattr(executor, "prepare_sources"):
                if payload is not None:
                    raise ValueError("La auditoría documental usa entradas del proyecto.")
                from produccion.orchestration.document_evidence import load_evidence

                if not load_evidence(project) and not any(
                    a.agent_id == agent_id for a in self.next_actions(project)
                ):
                    raise ValueError("Claim Auditor no está habilitado para preparar fuentes.")
                project = executor.prepare_sources(self.store, project)
            if payload is None:
                payload = self.build_payload(project, agent_id)
            validated = self.registry.get(agent_id).input_type.model_validate(payload)
            payload = validated.model_dump(mode="json")
            for task in project.tasks.values():
                if (
                    agent_id
                    in ("idea_producer", "visual_producer", "claim_auditor", *HITO7_ROLES)
                    and task.agent_id == agent_id
                    and task.status == "completed"
                ):
                    if (task.executor, task.model, task.input_sha256, task.instruction_sha256) == (
                        executor.name,
                        executor.model_for(agent_id),
                        digest(canonical(payload).encode()),
                        self.registry.instruction_hash(agent_id),
                    ):
                        active_ids = {value for name, value in project.model_dump().items()
                                      if name.startswith("active_") and isinstance(value, str)}
                        if active_ids.intersection(task.output_artifacts):
                            return project
                    if agent_id not in ("visual_producer", "claim_auditor", *HITO7_ROLES) and not (
                        project.execution_profile_id and not project.active_idea_id
                    ):
                        raise ValueError(
                            "La etapa ya se completó con otra entrada o configuración."
                        )
            request = self.prepare(project, agent_id, payload, executor)
            if project.workflow_mode == WorkflowMode.COMMERCIAL and executor.name != "simulated":
                from produccion.orchestration.metered_execution import execute_metered

                return execute_metered(self, project, request, executor, retry=retry)
            attempts_dir = contained_path(project.root, "10_manifiestos/ejecuciones")
            attempts_dir.mkdir(exist_ok=True)
            attempt_path = contained_path(
                project.root, f"10_manifiestos/ejecuciones/{request.request_id}.json"
            )
            if attempt_path.exists():
                attempt = Attempt.model_validate_json(attempt_path.read_bytes())
                if attempt.request != request:
                    raise ValueError("Intento previo no corresponde a la solicitud.")
                if attempt.status == "result_ready" and attempt.result is not None:
                    return self.apply_result(project, request, attempt.result)
                if attempt.status == "rejected" and attempt.result is not None:
                    try:
                        return self.apply_result(project, request, attempt.result)
                    except ValueError:
                        pass
                if not retry:
                    raise ValueError(
                        "Intento previo sin salida aplicable. Revisa su registro; "
                        "--reintentar permite una nueva llamada que puede consumir API."
                    )
                # Conservar cada intento fallido antes de registrar un reintento explícito.
                archive = contained_path(
                    project.root, f"10_manifiestos/ejecuciones/{request.request_id}.{uuid4()}.json"
                )
                atomic_write(archive, attempt_path.read_bytes())
            attempt = Attempt(request=request, status="started")
            atomic_write(attempt_path, attempt.model_dump_json(indent=2).encode())
            try:
                result = executor.run(request)
            except Exception as error:
                attempt.status = (
                    "UNKNOWN_EXTERNAL_RESULT"
                    if executor.name in ("openai", "gemini") else "rejected"
                )
                attempt.diagnostic = (
                    error.diagnostic
                    if type(error).__name__ in ("OpenAIExecutionError", "GeminiExecutionError")
                    else "executor_error"
                )
                atomic_write(attempt_path, attempt.model_dump_json(indent=2).encode())
                raise ValueError(
                    "Ejecución sin resultado válido; se registró el intento sin avanzar. "
                    f"Diagnóstico seguro: {attempt.diagnostic}."
                ) from None
            try:
                result = AgentResult.model_validate(result.model_dump())
                self.registry.get(agent_id).output_type.model_validate(result.output)
                attempt.result = result
                self.validate_output(project, request, result)
                if (result.request_id, result.agent_id, result.executor, result.model) != (
                    request.request_id,
                    agent_id,
                    request.executor,
                    request.model,
                ):
                    raise ValueError("Resultado ajeno a la solicitud.")
            except (ValueError, AttributeError) as error:
                attempt.status = "rejected"
                attempt.diagnostic = getattr(error, "diagnostic_code", "contract_validation")
                atomic_write(attempt_path, attempt.model_dump_json(indent=2).encode())
                raise ValueError(
                    "Salida rechazada por contrato; proyecto sin avance. "
                    f"Diagnóstico seguro: {attempt.diagnostic}."
                ) from None
            attempt.status = "result_ready"
            attempt.result = result
            atomic_write(attempt_path, attempt.model_dump_json(indent=2).encode())
            return self.apply_result(project, request, result)
