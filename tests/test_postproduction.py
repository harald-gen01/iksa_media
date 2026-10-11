"""Coordinador de Postproducción: encarga el armado y verifica cada video."""

import pytest
from music_helpers import deliver

from produccion.orchestration import postproduction
from produccion.orchestration.postproduction import (
    commission_base,
    commission_mix,
    unmixed_tracks,
)


@pytest.fixture
def delivered(tmp_path):
    return deliver(tmp_path)


def test_base_and_mix_are_commissioned_and_verified(delivered):
    store, renderer, root, manifest, voice, runner = delivered
    state, base = commission_base(store, renderer, root)
    assert base == manifest and unmixed_tracks(state, base) == []
    assert commission_mix(store, renderer, root)[1] is None
    scene = manifest.scenes[0].scene_id
    (root / f"07_musica/{scene}_pista.mp3").write_bytes(voice)
    assert unmixed_tracks(state, base) == [scene]
    state, mix = commission_mix(store, renderer, root)
    assert (root / mix.output_path).is_file() and [t.scene_id for t in mix.tracks] == [scene]
    assert commission_mix(store, renderer, root)[1] == mix
    assert store.verify(root)[1] == []
    assert runner.run(root, max_actions=100).automation.status == "complete"


def test_a_video_that_does_not_match_its_manifest_is_rejected(delivered, monkeypatch):
    store, renderer, root, manifest, _, _ = delivered
    forged = manifest.model_copy(update={"output_sha256": "0" * 64})

    class Careless:
        def __init__(self, *_):
            pass

        def assemble(self, path):
            return store.load(path), forged

    monkeypatch.setattr(postproduction, "VideoAssembler", Careless)
    with pytest.raises(ValueError, match="no coincide"):
        commission_base(store, renderer, root)
