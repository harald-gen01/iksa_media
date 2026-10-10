"""Coordinar autores, especialistas locales y revisiones; detenerse antes de F."""

from produccion.domain.automation import AutomationFailure
from produccion.domain.layout import contained_path
from produccion.orchestration.automatic_assets import AutomaticAssets
from produccion.orchestration.hito7 import Hito7Coordinator
from produccion.orchestration.production_audio import ProductionAudio
from produccion.orchestration.production_feedback import correction_required
from produccion.orchestration.production_review import ProductionReviewEngine
from produccion.orchestration.production_services import ProductionServices
from produccion.orchestration.production_targets import (
    TEXT_FIELDS,
    prompt_review_required,
    review_targets,
    thumbnail_id,
    visual_author_revision,
)
from produccion.orchestration.production_visual_review import register_visual_review
from produccion.orchestration.renderer_refresh import needs_renderer_refresh, refresh_renderers
from produccion.orchestration.review_reframing import open_reframing, reframable
from produccion.orchestration.visual_inheritance import prompt_key
from produccion.storage.authorization import artifact_document
from produccion.storage.files import file_lock
from produccion.storage.production_reviews import current_review, require_review_budget


class ProductionCoordinator:
    def __init__(self, engine, executor_factory, services=None):
        self.engine, self.factory = engine, executor_factory
        self.services = services or ProductionServices()
        self.audio = ProductionAudio(engine, self.services)
        self.assets = AutomaticAssets(engine, self.services)

    def _review_action(self, state, target):
        review = current_review(state, target)
        if review is None:
            return "revisar", target.target_id
        if review.verdict == "CORREGIR":
            require_review_budget(state, target.resource_key)
            if target.resource_key in TEXT_FIELDS:
                return "autor", target.resource_key
            if target.kind == "text" or visual_author_revision(target):
                return "autor", "visual_producer"
            return "producir", target.target_id
        return None

    def next_action(self, state, mode, retry=False):
        try:
            return self._next_action(state, mode, retry)
        except AutomationFailure as error:
            resource = error.block.work_key
            if error.block.code != "REVIEW_LIMIT" or not reframable(state, resource):
                raise
            return "replantear", resource

    def _next_action(self, state, mode, retry=False):
        if not state.production_e_started:
            return "iniciar", "produccion"
        audio = self.audio.next_action(state, mode, retry)
        if audio:
            return "audio", audio
        key = state.active_visual_plan_id
        if (
            not key
            or self.assets.visual.plan_requires_revision(state)
            or correction_required(state, "visual_producer")
        ):
            return "autor", "visual_producer"
        targets = review_targets(state)
        action = self._review_action(state, targets[key])
        if action:
            return action
        if not state.active_visual_assets_id:
            return "preparar", "visuales"
        if needs_renderer_refresh(self.assets.visual, state):
            return "refrescar_renderers", "visuales"
        manifest = artifact_document(state, state.active_visual_assets_id)
        for resource in manifest["resources"]:
            key = prompt_key(state, manifest["plan_id"], resource)
            if key not in state.artifacts:
                return "prompts", "visuales"
            if prompt_review_required(resource):
                action = self._review_action(state, targets[key])
                if action:
                    return action
            key = resource["visual_id"]
            if resource["status"] in ("pending", "rejected"):
                return "producir", key
            action = self._review_action(state, targets[key])
            registered = (resource.get("verification") or {}).get("reviewed_by")
            if current_review(state, targets[key]) and registered != state.production_reviews.get(
                key
            ):
                return "registrar_revision", key
            if action:
                return action
        for role, field in list(TEXT_FIELDS.items())[1:]:
            key = getattr(state, field)
            if not key or Hito7Coordinator(
                self.engine.registry, self.engine.store
            ).requires_revision(state, role):
                return "autor", role
            action = self._review_action(state, targets[key])
            if action:
                return action
        key = thumbnail_id(state)
        if key not in targets:
            return "producir", key
        action = self._review_action(state, targets[key])
        if action:
            return action
        return "entregar", "produccion"

    def run(self, root, action, mode, retry=False):
        kind, target = action
        if kind == "entregar":
            from produccion.orchestration.automatic_delivery import automatic_delivery

            return automatic_delivery(self.engine.store, root)
        if kind == "replantear":
            return open_reframing(self.engine.store, root, target)
        if kind == "iniciar":
            with file_lock(contained_path(root, ".execution.lock")):
                state = self.engine.store.load(root)
                state.production_e_started = True
                return self.engine.store.save(state, state.revision)
        if kind == "audio":
            return self.audio.run(root, target, mode, retry)
        if kind == "autor":
            return self.engine.run(root, target, None, self.factory(mode), retry=retry)
        if kind == "revisar":
            return ProductionReviewEngine(self.engine, target).review(root, self.factory(mode))
        if kind == "preparar":
            return self.assets.visual.prepare(root)
        if kind == "prompts":
            return self.assets.prompts(root)
        if kind == "refrescar_renderers":
            return refresh_renderers(self.assets.visual, root)
        if kind == "registrar_revision":
            state = self.engine.store.load(root)
            entry = review_targets(state)[target]
            return register_visual_review(self.engine, state, entry, current_review(state, entry))
        return self.assets.produce(root, target, mode, retry=retry)
