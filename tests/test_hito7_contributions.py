"""Aportes humanos quedan recibidos con procedencia, nunca autoaprobados."""

import pytest

from produccion.domain.contribution import ContributionReceipt
from produccion.storage.contribution_store import ContributionStore
from produccion.storage.project_store import digest

DATA = b"archivo externo minimo de prueba"


def receipt(artifact_id, **changes):
    return ContributionReceipt(
        **dict(
            dict(
                artifact_id=artifact_id,
                sha256=digest(DATA),
                origin="Aporte ficticio local",
                registered_by="Usuario de prueba",
            ),
            **changes,
        )
    )


def place(root, state, artifact_id, data=DATA):
    path = root / state.artifacts[artifact_id].path
    path.write_bytes(data)
    return path


def test_register_host_music_thumbnail_and_repeat(hito7_project):
    _, root, engine, _ = hito7_project()
    store = ContributionStore(engine.store)
    state = engine.store.load(root)
    contributions = [
        ("video_intro_001", receipt("video_intro_001"), "host_video"),
        (
            "musica_escena_001",
            receipt(
                "musica_escena_001",
                source_url="https://www.youtube.com/audiolibrary/example",
                attribution="No requerida según la ficha; revisar antes de publicar.",
            ),
            "music_track",
        ),
        ("miniatura_youtube_v001", receipt("miniatura_youtube_v001"), "youtube_thumbnail"),
    ]
    for artifact_id, record, kind in contributions:
        place(root, state, artifact_id)
        state = store.register(root, record, expected_kind=kind)
        assert state.artifacts[artifact_id].status == "produced"
        assert state.artifacts[artifact_id].sha256 == record.sha256
        assert state.artifacts[f"recibo_{artifact_id}"].status == "produced"
        assert len(state.approvals) == 2
        before = (root / "project.json").read_bytes()
        assert store.register(root, record, expected_kind=kind) == state
        assert (root / "project.json").read_bytes() == before
    assert engine.store.verify(root)[1] == []


@pytest.mark.parametrize("failure", ["missing", "empty", "hash", "symlink", "department"])
def test_invalid_contribution_preserves_state(hito7_project, tmp_path, failure):
    _, root, engine, _ = hito7_project()
    store = ContributionStore(engine.store)
    state = engine.store.load(root)
    artifact_id = "video_intro_001"
    path = root / state.artifacts[artifact_id].path
    if failure == "empty":
        path.touch()
    elif failure == "symlink":
        outside = tmp_path / "outside.mp4"
        outside.write_bytes(DATA)
        path.symlink_to(outside)
    elif failure != "missing":
        path.write_bytes(DATA)
    record = receipt(artifact_id, sha256="0" * 64) if failure == "hash" else receipt(artifact_id)
    expected = "music_track" if failure == "department" else "host_video"
    before = (root / "project.json").read_bytes()
    with pytest.raises(ValueError):
        store.register(root, record, expected_kind=expected)
    assert (root / "project.json").read_bytes() == before


def test_music_needs_source_and_attribution(hito7_project):
    _, root, engine, _ = hito7_project()
    state = engine.store.load(root)
    place(root, state, "musica_escena_001")
    store = ContributionStore(engine.store)
    with pytest.raises(ValueError, match="enlace y atribución"):
        store.register(root, receipt("musica_escena_001"), expected_kind="music_track")


def test_received_file_cannot_change_or_replace_receipt(hito7_project):
    _, root, engine, _ = hito7_project()
    state = engine.store.load(root)
    path = place(root, state, "video_intro_001")
    store = ContributionStore(engine.store)
    store.register(root, receipt("video_intro_001"), expected_kind="host_video")
    with pytest.raises(ValueError, match="otro recibo"):
        store.register(
            root,
            receipt("video_intro_001", origin="Otra procedencia"),
            expected_kind="host_video",
        )
    path.write_bytes(b"modificado")
    with pytest.raises(ValueError, match="modificados"):
        store.register(root, receipt("video_intro_001"), expected_kind="host_video")
