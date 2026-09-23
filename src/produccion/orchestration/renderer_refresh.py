"""Actualizar manifiestos visuales cuando cambia un renderer local."""

from produccion.domain.visual_assets import VisualAssets
from produccion.integrations.renderer_versions import renderer_identity
from produccion.storage.authorization import artifact_document


def _expected_renderer(resource, visual):
    kind = visual.render_recipe.kind if visual.render_recipe else None
    return renderer_identity(resource.acquisition, kind).get("renderer_version")


def needs_renderer_refresh(coordinator, state):
    data = coordinator.plan_input(state)
    manifest = VisualAssets.model_validate(artifact_document(state, state.active_visual_assets_id))
    expected_hash = coordinator.registry.instruction_hash("visual_asset_producer")
    if manifest.instruction_sha256 != expected_hash:
        return True
    visuals = {visual.visual_id: visual for visual in data.plan.visuals}
    return any(
        resource.status == "verified"
        and resource.receipt
        and _expected_renderer(resource, visuals[resource.visual_id])
        and resource.receipt.renderer != _expected_renderer(
            resource, visuals[resource.visual_id]
        )
        for resource in manifest.resources
    )


def refresh_renderers(coordinator, root):
    with coordinator.project(root) as state:
        data = coordinator.plan_input(state)
        old = VisualAssets.model_validate(artifact_document(state, state.active_visual_assets_id))
        fresh = coordinator.producer.prepare(
            data, coordinator.registry.instruction_hash("visual_asset_producer")
        )
        visuals = {visual.visual_id: visual for visual in data.plan.visuals}
        for resource in fresh.resources:
            previous = next(r for r in old.resources if r.visual_id == resource.visual_id)
            normalized = previous.model_copy(
                update={"status": "pending", "receipt": None, "verification": None,
                        "blocker": resource.blocker}
            )
            if normalized != resource:
                raise ValueError("El recurso cambió además de las instrucciones del renderer.")
            expected = _expected_renderer(resource, visuals[resource.visual_id])
            stale = previous.receipt and expected and previous.receipt.renderer != expected
            resource.status = "pending" if stale else previous.status
            resource.receipt = None if stale else previous.receipt
            resource.verification = None if stale else previous.verification
            resource.blocker = (
                "Renderer local actualizado; regeneración pendiente."
                if stale
                else previous.blocker
            )
        return coordinator.records.assets(state, fresh)
