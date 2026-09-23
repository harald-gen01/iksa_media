"""Coordinar recursos visuales y miniatura sin aprobar la propia producción."""

import json

from produccion.domain.automation import AutomationFailure
from produccion.domain.layout import contained_path
from produccion.domain.visual_assets import VisualReceipt
from produccion.integrations.renderer_versions import renderer_identity
from produccion.integrations.thumbnail_prompt import (
    thumbnail_background_prompt,
    thumbnail_highlight,
)
from produccion.orchestration.asset_jobs import AssetJobs
from produccion.orchestration.production_targets import thumbnail_resource_key
from produccion.orchestration.thumbnail_reuse import prior_thumbnail_receipt as reusable_thumbnail
from produccion.orchestration.visual import VisualCoordinator
from produccion.storage.asset_publication import publish_asset
from produccion.storage.authorization import artifact_document
from produccion.storage.files import file_lock
from produccion.storage.production_files import add_text
from produccion.storage.production_reviews import rejection_count, require_review_budget


class AutomaticAssets:
    def __init__(self, engine, services):
        self.engine, self.store = engine, engine.store
        self.visual = VisualCoordinator(engine.registry, self.store)
        self.jobs = AssetJobs(self.store, services)

    def prompts(self, root):
        with self.visual.project(root) as state:
            data = self.visual.plan_input(state)
            assets = self.visual.load_assets(state, data)
            files = {}
            for resource in assets.resources:
                key = f"prompt_{assets.plan_id}_{resource.visual_id}"
                if key in state.artifacts:
                    continue
                value = {
                    "prompt": resource.prompt,
                    "render_spec": resource.render_spec,
                    "source_url": resource.required_source,
                    "route": resource.acquisition,
                }
                add_text(
                    state,
                    files,
                    key,
                    f"10_manifiestos/{key}.json",
                    "visual_prompt",
                    "visual_asset_producer",
                    json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                )
            return self.store.save(state, state.revision, generated_files=files) if files else state

    def produce(self, root, target_id, mode, *, retry=False):
        with file_lock(contained_path(root, ".execution.lock")):
            state = self.store.load(root)
            is_thumbnail = target_id.startswith("miniatura_")
            resource_key = (
                thumbnail_resource_key(state, target_id) if is_thumbnail else "image:" + target_id
            )
            require_review_budget(state, resource_key)
            spec = self._specification(state, target_id, resource_key, is_thumbnail)
            state, response_key, response = self.jobs.run(state, spec, mode, retry=retry)
            if (
                spec["feedback"]
                and spec["feedback"]["verdict"] == "CORREGIR"
                and state.artifacts[target_id].sha256 == response["output_sha256"]
            ):
                raise AutomationFailure(
                    "RESOURCE_UNCHANGED",
                    "El recurso regenerado sigue idéntico al rechazado; replantea su plan.",
                )
            state = publish_asset(self.store, state, target_id, response_key, response)
            if is_thumbnail:
                ref = state.artifacts[target_id]
                ref.status, ref.sha256 = "produced", response["output_sha256"]
                return self.store.save(state, state.revision)
            data = self.visual.plan_input(state)
            assets = self.visual.load_assets(state, data)
            route = spec["route"]
            receipt = VisualReceipt(
                visual_id=target_id,
                sha256=response["output_sha256"],
                origin_kind={
                    "source_only": "real",
                    "deterministic_render": "rendered",
                    "narrative_generation": "generated",
                }[route],
                origin=f"asset_{response_key}_recibo",
                source_url=spec.get("source_url"),
                prompt=spec.get("prompt"),
                model=response["details"].get("model"),
                renderer=spec.get("renderer_version")
                if route == "deterministic_render"
                else None,
                registered_by="visual_asset_producer",
                simulated=mode == "simulada",
            )
            result = self.visual.producer.receive(root, data.plan, assets, receipt)
            return self.visual.records.assets(state, result)

    def _specification(self, state, target_id, resource_key, thumbnail):
        review_id = state.production_reviews.get(target_id)
        previous = artifact_document(state, review_id)["output"] if review_id else None
        common = dict(
            target_id=target_id,
            script_id=state.active_script_id,
            round=rejection_count(state, resource_key),
            feedback=previous,
        )
        if thumbnail:
            packaging = artifact_document(state, state.active_packaging_id)
            primary, rules = packaging["output"]["primary"], state.channel_profile.editorial_rules
            source_receipt = reusable_thumbnail(state, target_id, previous) if previous else None
            return {
                **common,
                "route": "thumbnail_recomposition" if source_receipt else "thumbnail",
                "packaging_sha256": state.artifacts[state.active_packaging_id].sha256,
                "copy": primary["thumbnail_text"],
                "highlight": thumbnail_highlight(primary),
                "prompt": thumbnail_background_prompt(primary, rules),
                "thumbnail_elements": primary["thumbnail_elements"],
                "source_receipt": source_receipt,
            }
        plan = self.visual.plan_input(state)
        assets = self.visual.load_assets(state, plan)
        resource = next(r for r in assets.resources if r.visual_id == target_id)
        visual = next(v for v in plan.plan.visuals if v.visual_id == target_id)
        return {
            **common,
            **renderer_identity(
                resource.acquisition, visual.render_recipe.kind if visual.render_recipe else None
            ),
            "route": resource.acquisition,
            "plan_sha256": assets.plan_sha256,
            "prompt": (
                resource.prompt + " Correcciones: " + json.dumps(previous, ensure_ascii=False)
            )
            if resource.prompt
            else None,
            "description": visual.description,
            "fact": visual.exact_fact,
            "source_url": visual.required_source,
            "recipe": visual.render_recipe.model_dump(mode="json")
            if visual.render_recipe
            else None,
            "brief": artifact_document(state, state.active_brief_id)["output"],
        }
