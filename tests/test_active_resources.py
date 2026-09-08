from produccion.domain.contribution import ContributionReceipt
from produccion.orchestration.active_resources import active_resource_ids
from produccion.orchestration.packaging_revision import revise_thumbnail_text
from produccion.storage.contribution_store import ContributionStore
from produccion.storage.project_store import digest


def register_thumbnail(root, state, key, data):
    (root / state.artifacts[key].path).write_bytes(data)
    return ContributionStore().register(
        root,
        ContributionReceipt(
            artifact_id=key,
            sha256=digest(data),
            origin="Miniatura ficticia",
            registered_by="prueba",
        ),
        "youtube_thumbnail",
    )


def test_only_active_thumbnail_reaches_control(hito8_project):
    _, root, engine = hito8_project()
    state = engine.store.load(root)
    state = register_thumbnail(root, state, "miniatura_youtube_v001", b"vieja")
    state = revise_thumbnail_text(root, "¿CAMBIARÁ A TIEMPO?")
    active = active_resource_ids(state)
    assert "miniatura_youtube_v002" in active
    assert "miniatura_youtube_v001" not in active
    state = register_thumbnail(root, state, "miniatura_youtube_v002", b"vigente")
    active = active_resource_ids(state)
    assert "miniatura_youtube_v002" in active
    assert "miniatura_youtube_v001" not in active
