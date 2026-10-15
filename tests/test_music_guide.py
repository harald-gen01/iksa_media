"""Coordinador Musical: encarga la guía a Music Producer y la verifica antes de aceptarla."""

import pytest
from production_helpers import production_flow
from pydantic import ValidationError

from produccion.orchestration.hito7 import Hito7Coordinator
from produccion.orchestration.known_failures import rejection_note
from produccion.orchestration.music_guide import MusicGuideCoordination
from produccion.storage.authorization import artifact_document


@pytest.fixture(scope="module")
def produced(tmp_path_factory):
    engine, root, _, runner = production_flow(tmp_path_factory.mktemp("guia"))
    runner.run(root, max_actions=100)
    state = engine.store.load(root)
    guide = artifact_document(state, state.active_music_id)["output"]
    return engine, state, guide


def test_the_commission_comes_from_the_musical_coordinator_unchanged(produced):
    engine, state, _ = produced
    musical = MusicGuideCoordination(engine.registry, engine.store)
    assert engine.build_payload(state, "music_producer") == musical.payload(state)
    # Mismo encargo que antes del cambio: la guía vigente no exige rehacerse.
    assert not Hito7Coordinator(engine.registry, engine.store).requires_revision(
        state, "music_producer"
    )


def test_the_musical_coordinator_accepts_only_a_complete_guide(produced):
    engine, state, guide = produced
    musical = MusicGuideCoordination(engine.registry, engine.store)
    assert musical.validate(state, guide).scenes[0].lyria.mood
    scenes = guide["scenes"]
    cuts = scenes[0]["cut_ids"]
    for wrong in ([*cuts, cuts[0]], ["corte_999", *cuts[1:]], [*cuts[1:], "corte_999"]):
        broken = [{**scenes[0], "cut_ids": wrong}, *scenes[1:]]
        with pytest.raises(ValueError, match="cubrir una vez") as caught:
            musical.validate(state, {**guide, "scenes": broken})
    # El reintento sabe qué cortes fallaron: el que falta y el ajeno.
    assert rejection_note(caught.value) == f"music_cuts_not_covered: {cuts[0]}, corte_999"
    without = [{k: v for k, v in scenes[0].items() if k != "lyria"}, *scenes[1:]]
    with pytest.raises(ValidationError):
        musical.validate(state, {**guide, "scenes": without})

