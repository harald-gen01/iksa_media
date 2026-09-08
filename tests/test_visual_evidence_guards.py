"""La evidencia no admite generación ni por manipulación del manifiesto."""

import pytest

from produccion.domain.visual_assets import VisualAssets, VisualReceipt
from produccion.storage.project_store import digest


def generated_receipt():
    return VisualReceipt(
        visual_id="visual_001",
        sha256=digest(b"imagen de prueba"),
        origin_kind="generated",
        origin="Intento sintético de prueba",
        model="modelo-de-prueba",
        prompt="Recrear",
        registered_by="Prueba",
        simulated=True,
    )


@pytest.mark.parametrize("tampering", ["prompt", "generated_receipt"])
def test_evidence_manifest_rejects_generation_by_any_route(visual_project, tampering):
    department, root, _, _ = visual_project()
    state = department.store.load(root)
    data = department.plan_input(state)
    data.plan.visuals[0].type = "Evidencia real"
    data.plan.visuals[0].required_source = "https://example.invalid/demo"
    manifest = department.producer.prepare(data, "a" * 64).model_dump(mode="json")
    resource = manifest["resources"][0]
    if tampering == "prompt":
        resource["prompt"] = "Recrear documento con IA"
    else:
        resource["status"] = "produced"
        resource["receipt"] = generated_receipt().model_dump(mode="json")
    with pytest.raises(ValueError, match="evidencia|Evidencia"):
        VisualAssets.model_validate(manifest)
