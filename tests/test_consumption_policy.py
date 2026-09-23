"""Límites acumulados y registro inmutable de reservas económicas."""

import json
from types import SimpleNamespace

import pytest
from autonomous_helpers import real_editorial
from consumption_helpers import policy

from produccion.domain.automation import AutomationFailure
from produccion.orchestration.consumption_budget import reserve
from produccion.orchestration.metered_execution import consumption_resource_key
from produccion.storage.consumption_documents import load_ledger, load_policy


def test_policy_revision_preserves_spending_and_old_versions(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    state = engine.store.load(root)
    first_policy = state.consumption_policy_id
    assert load_ledger(state).spent("openai_calls") == 4
    assert policy(root).revision == state.revision
    state = policy(root, openai_calls=4)
    with pytest.raises(AutomationFailure) as error:
        engine.run(root, "writer", None, router)
    assert error.value.block.code == "BUDGET_EXHAUSTED"
    assert len(router.requests) == 2
    state = policy(root, openai_calls=5)
    assert load_policy(state).version == 3
    assert state.artifacts[first_policy].status == "approved"
    state = engine.run(root, "writer", None, router)
    assert load_ledger(state).spent("openai_calls") == 5
    assert len(router.requests) == 3


def test_budget_cannot_be_rewound_or_policy_deleted(tmp_path, monkeypatch):
    engine, root, _ = real_editorial(tmp_path, monkeypatch)
    state = engine.store.load(root)
    for field, value in (
        ("consumption_policy_id", None),
        ("consumption_ledger_id", "consumo_v000001"),
    ):
        candidate = state.model_copy(deep=True)
        setattr(candidate, field, value)
        with pytest.raises(ValueError):
            engine.store.save(candidate, state.revision)


@pytest.mark.parametrize(
    "resource,provider", [("images", "openai"), ("elevenlabs_characters", "elevenlabs")]
)
def test_zero_budget_blocks_resources_before_reservation(tmp_path, monkeypatch, resource, provider):
    engine, root, _ = real_editorial(tmp_path, monkeypatch)
    state = policy(root, **{resource: 0})
    with pytest.raises(AutomationFailure) as error:
        reserve(
            engine.store,
            state,
            work_key="a" * 64,
            resource_key="b" * 64,
            agent_id="visual_asset_producer",
            provider=provider,
            resource=resource,
            quantity=1,
        )
    assert error.value.block.code == "BUDGET_EXHAUSTED"
    assert engine.store.load(root) == state


def test_provider_removed_stops_before_consuming(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    policy(root, providers=["gemini"])
    with pytest.raises(AutomationFailure) as error:
        engine.run(root, "writer", None, router)
    assert error.value.block.code == "PROVIDER_NOT_ALLOWED"
    assert len(router.requests) == 2


def test_instruction_revision_starts_a_new_consumption_lineage(tmp_path, monkeypatch):
    engine, root, _ = real_editorial(tmp_path, monkeypatch)
    state = engine.store.load(root)
    request = SimpleNamespace(
        agent_id="visual_producer", input={}, instruction_sha256="a" * 64
    )
    old = consumption_resource_key(state, request)
    request.instruction_sha256 = "b" * 64
    new = consumption_resource_key(state, request)
    assert old != new


def test_visual_correction_uses_its_target_consumption_lineage(tmp_path, monkeypatch):
    engine, root, _ = real_editorial(tmp_path, monkeypatch)
    state = engine.store.load(root)
    request = SimpleNamespace(
        agent_id="visual_producer",
        instruction_sha256="a" * 64,
        input={},
    )
    general = consumption_resource_key(state, request)
    request.input["production_review"] = {
        "content": json.dumps({"input": {"resource_key": "image:visual_003"}})
    }
    visual = consumption_resource_key(state, request)
    request.input["production_review"]["content"] = json.dumps(
        {"input": {"resource_key": "image:visual_008"}}
    )
    assert general != visual != consumption_resource_key(state, request)
