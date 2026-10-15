"""Coordinación visual: valida entradas/cobertura y delega solicitudes y registro."""

import json
from contextlib import contextmanager

from produccion.agents.contracts import CoordinationOutput, ResearchOutput
from produccion.agents.visual_asset_producer import VisualAssetProducer
from produccion.domain.fingerprints import fingerprint
from produccion.domain.layout import contained_path
from produccion.domain.output_rejection import OutputRejected
from produccion.domain.visual import VisualInput, VisualPlan
from produccion.domain.visual_assets import VisualAssets, VisualAssetsInput
from produccion.integrations.recipe_render import validate_plan_recipes
from produccion.orchestration.audio_inputs import AudioInputs
from produccion.orchestration.departments import read_input
from produccion.orchestration.visual_inheritance import inherit
from produccion.storage.files import file_lock
from produccion.storage.project_store import ProjectStore
from produccion.storage.visual_store import VisualStore


class VisualCoordinator:
    agent_id = "coordinador_visual"

    def __init__(self, registry, store=None):
        self.registry = registry
        self.store = store or ProjectStore()
        self.inputs = AudioInputs(registry, self.store)
        self.records = VisualStore(self.store)
        self.producer = VisualAssetProducer()

    def payload(self, state):
        self.inputs.cuts(state)
        from produccion.orchestration.production_feedback import visual_feedback

        return VisualInput(
            script=read_input(state, state.active_script_id, approved=True),
            cuts=read_input(state, state.active_cuts_id),
            brief=read_input(state, state.active_brief_id, approved=True),
            **visual_feedback(state),
        ).model_dump(mode="json")

    def validate(self, state, output):
        plan = VisualPlan.model_validate(output)
        plan.coverage(state.cut_ids)
        payload = self.payload(state)
        brief = ResearchOutput.model_validate(json.loads(payload["brief"]["content"])["output"])
        sources = {str(source.url) for source in brief.fuentes}
        foreign = [v.visual_id for v in plan.visuals
                   if v.required_source and v.required_source not in sources]
        if foreign:
            raise OutputRejected("visual_source_not_in_brief", foreign,
                                 "La fuente visual debe estar en el brief aprobado; no se inventa.")
        validate_plan_recipes(plan, brief)
        return plan

    def plan_requires_revision(self, state):
        if not state.active_visual_plan_id:
            return False
        from produccion.orchestration.production_feedback import correction_required

        if correction_required(state, "visual_producer"):
            return True
        document = json.loads(read_input(state, state.active_visual_plan_id).content)
        return document["instruction_sha256"] != self.registry.instruction_hash("visual_producer")

    @contextmanager
    def project(self, root):
        state = self.inputs.project(root)
        with file_lock(contained_path(state.root, ".execution.lock")):
            yield self.inputs.project(state.root)

    def plan_input(self, state):
        ref = read_input(state, state.active_visual_plan_id)
        document = json.loads(ref.content)
        task = state.tasks.get(document["request_id"])
        if task is None or task.input_sha256 != fingerprint(self.payload(state)):
            raise ValueError("Plan visual de otras entradas; no se reutiliza.")
        if document["instruction_sha256"] != self.registry.instruction_hash("visual_producer"):
            raise ValueError("Las instrucciones visuales cambiaron; se requiere revisión del plan.")
        plan = self.validate(state, document["output"])
        if state.visual_coverage != plan.coverage(state.cut_ids):
            raise ValueError("La cobertura registrada difiere del plan vigente.")
        return VisualAssetsInput(
            plan_ref=ref, plan=plan, simulated=document["executor"] == "simulated"
        )

    def load_assets(self, state, data):
        manifest = VisualAssets.model_validate_json(
            read_input(state, state.active_visual_assets_id).content
        )
        expected = self.producer.prepare(
            data, self.registry.instruction_hash("visual_asset_producer")
        )
        normalized = manifest.model_copy(deep=True)
        for resource in normalized.resources:
            reference = next(
                (r for r in expected.resources if r.visual_id == resource.visual_id), None
            )
            if reference is None:
                raise ValueError("Recurso ajeno al plan.")
            resource.status, resource.receipt, resource.verification = "pending", None, None
            resource.blocker = reference.blocker
        if normalized != expected:
            raise ValueError("Los recursos no corresponden al plan o instrucciones vigentes.")
        for resource in manifest.resources:
            if resource.receipt and resource.status != "rejected":
                path = contained_path(state.root, resource.target_path)
                if not path.is_file() or self.store.file_digest(path) != resource.receipt.sha256:
                    raise ValueError("Hay archivos visuales recibidos ausentes o modificados.")
        return manifest

    def prepare(self, root):
        with self.project(root) as state:
            data = self.plan_input(state)
            if state.active_visual_assets_id:
                self.load_assets(state, data)
                return state
            result = self.producer.prepare(
                data, self.registry.instruction_hash("visual_asset_producer")
            )
            return self.records.assets(state, inherit(state, result))

    def register(self, root, receipt):
        with self.project(root) as state:
            data = self.plan_input(state)
            manifest = self.load_assets(state, data)
            result = self.producer.receive(state.root, data.plan, manifest, receipt)
            if result == manifest:
                return state
            return self.records.assets(state, result)

    def report(self, root):
        state = self.inputs.project(root)
        data = self.plan_input(state)
        manifest = self.load_assets(state, data) if state.active_visual_assets_id else None
        received = sum(r.status != "pending" for r in manifest.resources) if manifest else 0
        verified = sum(r.status == "verified" for r in manifest.resources) if manifest else 0
        total = len(data.plan.visuals)
        return CoordinationOutput(
            department_status="VISUAL_PENDING" if verified < total else "VISUAL_COMPLETE",
            artifact_ids=[
                key for key in (state.active_visual_plan_id, state.active_visual_assets_id) if key
            ],
            contract_checks=[
                f"Cortes cubiertos: {len(state.visual_coverage)}/{len(state.cut_ids)}",
                f"Recursos recibidos: {received}/{total}",
                f"Recursos verificados: {verified}/{total}",
                f"Plan: {state.artifacts[state.active_visual_plan_id].path}",
            ],
            pending=[p for p in state.pending if p.startswith("Visual:")],
            requested_transition=state.stage.value,
        )
