import json

import pytest

from produccion.domain.hito7 import PackagingOutput
from produccion.orchestration.packaging_revision import revise_thumbnail_text


def test_thumbnail_text_revision_is_versioned_and_invalidates_metadata(hito7_project):
    _, root, engine, _ = hito7_project()
    before = (root / "09_empaque_youtube/empaque_v001.json").read_bytes()
    state = revise_thumbnail_text(root, "¿CAMBIARÁ A TIEMPO?")
    assert state.active_packaging_id == "empaque_youtube_v002"
    assert state.active_metadata_id is None
    assert (root / "09_empaque_youtube/empaque_v001.json").read_bytes() == before
    document = json.loads((root / "09_empaque_youtube/empaque_v002.json").read_text())
    output = PackagingOutput.model_validate(document["output"])
    assert output.primary.thumbnail_text == "¿CAMBIARÁ A TIEMPO?"
    assert "¿CAMBIARÁ A TIEMPO?" in output.primary.thumbnail_spec
    assert state.artifacts["miniatura_youtube_v002"].status == "pending"
    assert engine.store.verify(root)[1] == []


def test_thumbnail_text_revision_rejects_more_than_four_words(hito7_project):
    _, root, _, _ = hito7_project()
    with pytest.raises(ValueError, match="cuatro palabras"):
        revise_thumbnail_text(root, "uno dos tres cuatro cinco")
