"""Un visual renombrado no deja su archivo anterior entre los vigentes."""

from types import SimpleNamespace

from produccion.storage.visual_archive import ARCHIVE, archive, superseded_paths


def state(**paths):
    return SimpleNamespace(
        artifacts={
            key: SimpleNamespace(kind="visual_asset", path=path) for key, path in paths.items()
        }
    )


def manifest(**paths):
    return SimpleNamespace(
        resources=[SimpleNamespace(visual_id=k, target_path=p) for k, p in paths.items()]
    )


def test_only_a_renamed_visual_leaves_a_superseded_path():
    before = state(visual_001="06_visuales/a.png", visual_002="06_visuales/b.png")
    assert superseded_paths(before, manifest(visual_001="06_visuales/a.png")) == []
    renamed = manifest(visual_001="06_visuales/a_nuevo.png", visual_002="06_visuales/b.png")
    assert superseded_paths(before, renamed) == ["06_visuales/a.png"]
    swapped = manifest(visual_001="06_visuales/b.png", visual_002="06_visuales/c.png")
    assert superseded_paths(before, swapped) == ["06_visuales/a.png"]
    assert superseded_paths(state(), renamed) == []


def test_archive_moves_without_deleting_or_overwriting(tmp_path):
    folder = tmp_path / "06_visuales"
    folder.mkdir()
    (folder / "a.png").write_bytes(b"primera")
    assert archive(tmp_path, ["06_visuales/a.png", "06_visuales/no_existe.png"]) == [
        f"{ARCHIVE}/a.png"
    ]
    assert not (folder / "a.png").exists()
    (folder / "a.png").write_bytes(b"segunda")
    assert archive(tmp_path, ["06_visuales/a.png"]) == [f"{ARCHIVE}/a_2.png"]
    assert (tmp_path / ARCHIVE / "a.png").read_bytes() == b"primera"
    assert (tmp_path / ARCHIVE / "a_2.png").read_bytes() == b"segunda"
