"""Una ruta reutilizada conserva bytes históricos, pero nunca bytes ajenos."""

import pytest

from produccion.domain.models import ArtifactRecord, ChannelProfile, ProjectState
from produccion.integrations.production_render import card
from produccion.storage.asset_publication import publish_asset
from produccion.storage.asset_responses import AssetResponses
from produccion.storage.project_store import ProjectStore, digest


def project(tmp_path, old):
    store = ProjectStore()
    channel = ChannelProfile(name="Prueba")
    state = store.create(
        ProjectState(
            title="Prueba",
            root=tmp_path / "video",
            channel_id=channel.channel_id,
            channel_profile=channel,
        )
    )
    responses = AssetResponses()
    saved = responses.receive(state.root, "old", {}, old, old, {})
    responses.register(state, "old", saved)
    state.artifacts["visual_001"] = ArtifactRecord(
        path="06_visuales/visual_001_narrativa_repetida.png",
        kind="visual_asset",
        status="pending",
        producer="visual_asset_producer",
    )
    return store, store.save(state, state.revision), responses


def test_known_historical_collision_is_archived_before_publish(tmp_path):
    old, new = card("Versión anterior"), card("Versión vigente")
    store, state, responses = project(tmp_path, old)
    target = state.root / state.artifacts["visual_001"].path
    target.write_bytes(old)
    response = responses.receive(state.root, "new", {}, new, new, {})
    published = publish_asset(store, state, "visual_001", "new", response)
    backup = published.artifacts[f"original_historico_{digest(old)}"]
    assert target.read_bytes() == new
    assert (state.root / backup.path).read_bytes() == old


def test_unknown_collision_remains_untouched(tmp_path):
    old, foreign, new = card("Anterior"), b"FOREIGN", card("Nueva")
    store, state, responses = project(tmp_path, old)
    target = state.root / state.artifacts["visual_001"].path
    target.write_bytes(foreign)
    response = responses.receive(state.root, "new", {}, new, new, {})
    with pytest.raises(ValueError, match="ajeno o modificado"):
        publish_asset(store, state, "visual_001", "new", response)
    assert target.read_bytes() == foreign
