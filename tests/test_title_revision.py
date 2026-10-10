"""El usuario elige el título; la miniatura conserva su fondo y solo se recompone."""

from production_helpers import production_flow

from produccion.orchestration.packaging_revision import revise_title
from produccion.storage.authorization import artifact_document

TITLE = "La IA no quita tu empleo: quita el de quien viene atrás"


def test_title_revision_reuses_the_thumbnail_background(tmp_path):
    engine, root, _, runner = production_flow(tmp_path)
    state = runner.run(root, max_actions=100)
    first_copy = artifact_document(state, state.active_packaging_id)["output"]["primary"]

    state = revise_title(root, TITLE)
    assert state.active_packaging_id == "empaque_youtube_v002" and not state.active_metadata_id
    assert state.stage == "PRODUCTION"
    primary = artifact_document(state, state.active_packaging_id)["output"]["primary"]
    assert primary["title"] == TITLE
    assert primary["thumbnail_text"] == first_copy["thumbnail_text"]
    assert revise_title(root, TITLE).revision == state.revision

    state = runner.run(root, max_actions=100)
    assert state.automation.status == "complete"
    final = artifact_document(state, state.active_packaging_id)["output"]["primary"]
    assert final["title"] == TITLE
    routes = [
        artifact_document(state, key)["specification"]["route"]
        for key, artifact in state.artifacts.items()
        if artifact.kind == "asset_response"
        and artifact_document(state, key)["specification"].get("target_id")
        == "miniatura_youtube_v002"
    ]
    assert routes == ["thumbnail_recomposition"]
    assert engine.store.verify(root)[1] == []

    revision = state.revision
    assert runner.run(root, max_actions=100).revision in (revision, revision + 1)
