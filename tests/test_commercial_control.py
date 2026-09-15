"""La compuerta comercial no permite reutilizar aprobación con entregables obsoletos."""

import pytest
from production_helpers import production_flow

from produccion.orchestration.control import ControlCoordinator
from produccion.orchestration.delivery import DeliveryCoordinator


@pytest.fixture
def delivered(tmp_path):
    engine, root, executor, runner = production_flow(tmp_path)
    state = runner.run(root, max_actions=100)
    assert state.automation.status == "complete"
    return engine, root, executor, runner, state


@pytest.mark.parametrize("missing", ["review", "audio_quality", "thumbnail", "audio"])
def test_missing_required_resource_never_becomes_human_pending(delivered, missing):
    engine, root, executor, runner, state = delivered
    if missing == "review":
        state.production_reviews = {}
    elif missing == "audio_quality":
        state.active_audio_quality_id = None
    else:
        kind = "youtube_thumbnail" if missing == "thumbnail" else "audio"
        key = next(k for k, ref in state.artifacts.items() if ref.kind == kind)
        state.artifacts[key].status = "pending"
    engine.store.save(state, state.revision)
    _, report = ControlCoordinator().validate(root)
    assert report.verdict == "BLOCKED"
    assert {p.kind for p in report.pending_human} <= {"host_video", "music_track"}
    calls = len(executor.requests)
    state = runner.run(root)
    assert state.automation.status == "blocked" and len(executor.requests) == calls
    with pytest.raises(ValueError, match="Control"):
        DeliveryCoordinator().package(root)


def test_swapped_reviews_and_forged_reviewer_task_block(delivered):
    engine, root, _, _, state = delivered
    keys = list(state.production_reviews)
    state.production_reviews[keys[0]], state.production_reviews[keys[1]] = (
        state.production_reviews[keys[1]],
        state.production_reviews[keys[0]],
    )
    engine.store.save(state, state.revision)
    assert ControlCoordinator().validate(root)[1].verdict == "BLOCKED"


def test_modified_published_package_is_preserved_and_not_reported_complete(delivered):
    _, root, executor, runner, state = delivered
    path = root / "READY_FOR_EDIT/INSTRUCCIONES_IMOVIE.md"
    path.write_text("Cambio humano que se conserva")
    calls = len(executor.requests)
    state = runner.run(root)
    assert state.automation.status == "blocked" and len(executor.requests) == calls
    assert path.read_text() == "Cambio humano que se conserva"


def test_inventory_contains_only_current_reviews_and_human_pending(delivered):
    _, root, _, _, state = delivered
    from produccion.storage.authorization import artifact_document

    inventory = artifact_document(state, state.active_delivery_id)
    ids = {entry["artifact_id"] for entry in inventory["files"]}
    assert set(state.production_reviews.values()) <= ids
    assert state.active_audio_quality_id in ids
    assert {p["kind"] for p in inventory["pending_human"]} == {"host_video", "music_track"}
    assert not any("recibo_consumo" in key or "respuesta_audio" in key for key in ids)
    assert (root / "READY_FOR_EDIT/inventario.json").is_file()
