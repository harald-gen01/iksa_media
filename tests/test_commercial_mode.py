"""La promoción depende de dos veredictos y nunca sustituye la decisión del brief."""

import pytest
from commercial_helpers import approve_brief, awaiting_commercial_audit, commercial_flow

from produccion.agents.executor import SimulatedExecutor
from produccion.domain.states import WorkflowState as S
from produccion.orchestration.engine import WorkflowEngine
from produccion.storage.promotion_checks import validate_promotion


def test_one_checkpoint_promotes_and_allows_production(tmp_path):
    engine, root, executor = commercial_flow(tmp_path)
    before = (root / "project.json").read_bytes()
    assert engine.advance(root, executor).stage == S.AWAITING_BRIEF_APPROVAL
    assert (root / "project.json").read_bytes() == before
    approve_brief(engine, root)
    state = engine.advance(root, executor)
    assert state.stage == S.PRODUCTION and state.active_cuts_id
    assert [a.checkpoint for a in state.approvals] == ["brief"]
    promotion = validate_promotion(state)
    assert promotion.authority == "commercial_policy"
    assert promotion.execution == "simulated"
    assert promotion.script.sha256 == state.artifacts[state.active_script_id].sha256
    assert engine.store.verify(root)[1] == []
    for role in ("visual_producer", "host_segments_writer", "music_producer", "packaging_producer"):
        assert engine.build_payload(state, role)["script"]["artifact_id"] == state.active_script_id
    before = (root / "project.json").read_bytes()
    fresh = WorkflowEngine(engine.registry)
    assert fresh.advance(root, executor) == state
    assert fresh.run(root, "claim_auditor", None, executor) == state
    assert (root / "project.json").read_bytes() == before
    with pytest.raises(ValueError, match="promoción automática"):
        fresh.approval_target(state, "guion")


@pytest.mark.parametrize("last", ["APROBADO", "APROBADO CON OBSERVACIONES", "REPLANTEAR"])
def test_three_round_limit_and_rebrief(tmp_path, last):
    engine, root, executor = commercial_flow(tmp_path)
    approve_brief(engine, root)
    executor.verdicts = ("REESCRIBIR", "REESCRIBIR", last)
    state = engine.advance(root, executor)
    assert state.validator_round == 3
    assert state.script_version == 3
    assert [a.checkpoint for a in state.approvals] == ["brief"]
    if last == "REPLANTEAR":
        assert state.stage == S.AWAITING_BRIEF_APPROVAL
        assert state.brief_version == 2 and state.active_promotion_id is None
        with pytest.raises(ValueError):
            engine.run(root, "writer", None, executor)
        reset = approve_brief(engine, root)
        assert reset.validator_round == 0 and reset.editorial_cycle == 2
    else:
        assert state.stage == S.PRODUCTION
        assert validate_promotion(state).validator_round == 3


def test_rejected_claims_never_promote(tmp_path):
    class Rejected(SimulatedExecutor):
        def run(self, request):
            result = super().run(request)
            if request.agent_id == "claim_auditor":
                result.output["claims"][0]["verdict"] = "SIN_RESPALDO"
                result.output["overall_verdict"] = "RECHAZADO"
            return result

    engine, root, executor = awaiting_commercial_audit(tmp_path, Rejected)
    state = engine.run(root, "claim_auditor", None, executor)
    assert state.stage == S.WRITING and state.active_promotion_id is None
    assert "claim_audit" in engine.build_payload(state, "writer")
    state = engine.advance(root, executor)
    assert state.stage == S.AWAITING_BRIEF_APPROVAL and state.validator_round == 3
    assert not any(a.kind == "automatic_promotion" for a in state.artifacts.values())


def test_commercial_real_executor_blocked_before_consumption(tmp_path):
    engine, root, executor = commercial_flow(tmp_path)
    approve_brief(engine, root)
    before = (root / "project.json").read_bytes()
    executor.name = "openai"
    executor.run = lambda _: pytest.fail("No consumir antes de integrar B–D")
    with pytest.raises(ValueError, match="Hitos B–D"):
        engine.advance(root, executor)
    assert (root / "project.json").read_bytes() == before
