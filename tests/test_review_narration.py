"""El revisor recibe lo que dice la voz en los cortes de cada visual."""

from production_helpers import production_flow

from produccion.orchestration.narration import narration
from produccion.orchestration.production_targets import review_targets
from produccion.storage.authorization import artifact_document


def test_plan_and_image_reviews_carry_the_narration_of_their_cuts(tmp_path):
    engine, root, _, runner = production_flow(tmp_path)
    state = runner.run(root, max_actions=100)
    spoken = narration(state)
    assert list(spoken) == state.cut_ids and all(spoken.values())
    targets = review_targets(state)
    assert targets[state.active_visual_plan_id].context["cuts"] == spoken
    plan = artifact_document(state, state.active_visual_plan_id)["output"]["visuals"]
    for visual in plan:
        target = targets[visual["visual_id"]]
        assert target.context["cuts"] == {cut: spoken[cut] for cut in visual["cut_ids"]}
    others = [state.active_music_id, state.active_metadata_id, state.active_host_segments_id]
    assert all("cuts" not in targets[key].context for key in others)
