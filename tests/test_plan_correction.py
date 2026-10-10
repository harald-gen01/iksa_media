import json
from types import SimpleNamespace

from produccion.orchestration.plan_correction import scoped_plan


def visual(number, text="original"):
    return {"visual_id": f"visual_{number:03d}", "cut_ids": [f"corte_{number:03d}"], "d": text}


def request(cause, agent_id="visual_producer"):
    plan = {"output": {"visuals": [visual(1), visual(2), visual(3)]}}
    review = {"input": {"resource_key": cause}}
    return SimpleNamespace(
        agent_id=agent_id,
        input={
            "production_review": {"content": json.dumps(review)},
            "previous_plan": {"content": json.dumps(plan)},
        },
    )


def test_scoped_correction_keeps_every_other_resource():
    rewritten = {"visuals": [visual(1, "x"), {**visual(2, "fix"), "cut_ids": []}, visual(3, "x")]}
    merged = scoped_plan(request("image:visual_002"), rewritten)["visuals"]
    assert merged == [visual(1), visual(2, "fix"), visual(3)]


def test_single_resource_answer_is_completed_from_the_current_plan():
    merged = scoped_plan(request("prompt:visual_003"), {"visuals": [visual(3, "fix")]})
    assert merged["visuals"] == [visual(1), visual(2), visual(3, "fix")]


def test_plan_level_rejection_and_other_roles_are_untouched():
    rewritten = {"visuals": [visual(1, "x")]}
    assert scoped_plan(request("visual_producer"), rewritten) is rewritten
    assert scoped_plan(request("image:visual_001", "writer"), rewritten) is rewritten
    assert scoped_plan(request("image:visual_009"), rewritten) is rewritten
