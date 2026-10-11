"""Departamento Musical: el coordinador reparte escenas y el productor genera sin repetir gasto."""

import pytest
from music_helpers import FakeLyria, allow, deliver, music

from produccion.default_consumption import canonical_limits
from produccion.domain.consumption import ConsumptionLimits
from produccion.domain.music_generation import music_prompt, requested_seconds
from produccion.integrations.lyria import LyriaFailure
from produccion.orchestration.music_coordination import commission_tracks


@pytest.fixture
def delivered(tmp_path):
    return deliver(tmp_path)


def test_prompt_is_instrumental_and_bounded():
    prompt = music_prompt({"atmosphere": "Tensa", "avoid": ["Voces", "Épica"], "tempo": ""}, 400)
    assert "no vocals" in prompt and "Atmosphere: Tensa" in prompt
    assert "Avoid: Voces; Épica" in prompt
    assert "Tempo" not in prompt and "about 3:00" in prompt
    assert (requested_seconds(4), requested_seconds(92)) == (30, 90)
    assert ConsumptionLimits.model_fields["music_tracks"].default == 0
    assert canonical_limits().music_tracks == 16


def test_generates_missing_tracks_once_and_keeps_the_delivery_valid(delivered):
    store, renderer, root, manifest, voice, runner = delivered
    allow(store, root, 16)
    lyria = FakeLyria(voice)
    state, receipts, missing, _ = commission_tracks(store, lyria, renderer, root)
    assert missing == {} and len(lyria.prompts) == len(manifest.scenes)
    assert [r.scene_id for r in receipts] == [s.scene_id for s in manifest.scenes]
    assert all((root / r.path).is_file() and r.duration_seconds > 0 for r in receipts)
    assert all(r.model == "lyria-prueba" and "no vocals" in r.prompt for r in receipts)
    assert {a.status for a in music(store, root)} == {"received"}
    assert commission_tracks(store, lyria, renderer, root)[1:] == ([], {}, [])
    assert len(lyria.prompts) == len(receipts)
    assert store.verify(root)[1] == []
    assert runner.run(root, max_actions=100).automation.status == "complete"


def test_a_track_placed_by_the_user_is_never_replaced(delivered):
    store, renderer, root, manifest, voice, _ = delivered
    allow(store, root, 16)
    for scene in manifest.scenes:
        (root / f"07_musica/{scene.scene_id}_pista.mp3").write_bytes(voice)
    lyria = FakeLyria(voice)
    assert commission_tracks(store, lyria, renderer, root)[1:] == ([], {}, [])
    assert lyria.prompts == [] and music(store, root) == []


def test_budget_and_provider_failures_leave_the_scene_without_track(delivered):
    store, renderer, root, manifest, voice, _ = delivered
    first = manifest.scenes[0].scene_id
    track = root / f"07_musica/{first}_pista.mp3"
    quiet = FakeLyria(voice)
    assert commission_tracks(store, quiet, renderer, root)[2][first] == "POLICY_REQUIRED"
    allow(store, root, 0)
    assert commission_tracks(store, quiet, renderer, root)[2][first] == "BUDGET_EXHAUSTED"
    assert quiet.prompts == []
    allow(store, root, len(manifest.scenes) + 1)
    lyria = FakeLyria(voice, [LyriaFailure("gemini_http_503")])
    assert commission_tracks(store, lyria, renderer, root)[2] == {first: "gemini_http_503"}
    assert not track.exists() and music(store, root)[0].status == "consumed"
    lyria = FakeLyria(b"esto no es audio")
    assert commission_tracks(store, lyria, renderer, root)[2][first] == "gemini_invalid_result"
    assert not track.exists()


def test_the_coordinator_rejects_a_delivery_that_does_not_match_its_receipt(delivered, monkeypatch):
    store, renderer, root, manifest, voice, _ = delivered
    allow(store, root, 16)
    from produccion.orchestration import music_coordination

    honest = music_coordination.produce_track

    def careless(*args):
        state, receipt = honest(*args)
        (root / receipt.path).write_bytes(voice + b"alterada despues del recibo")
        return state, receipt

    monkeypatch.setattr(music_coordination, "produce_track", careless)
    _, receipts, missing, added = commission_tracks(
        store, FakeLyria(voice), renderer, root, root.parent / "biblioteca"
    )
    assert receipts == [] and added == []
    assert set(missing.values()) == {"ENTREGA_NO_VERIFICADA"}
