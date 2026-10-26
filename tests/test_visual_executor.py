"""El adaptador del modelo recibe exclusivamente las entradas visuales aprobadas."""

import json
from types import SimpleNamespace

from produccion.agents.openai_executor import OpenAIExecutor
from produccion.agents.visual_simulated import simulated_plan
from produccion.config import Settings
from produccion.domain.visual import VisualPlan
from produccion.orchestration.engine import WorkflowEngine


def test_visual_openai_contract_without_remote_call(audio_project, monkeypatch):
    audio, root, _ = audio_project(real=True)
    engine = WorkflowEngine(audio.registry)
    executor = OpenAIExecutor(
        audio.registry,
        Settings(
            openai_api_key="test-only-secret",
            openai_model_visual_producer="test-visual-model",
        ),
    )
    calls = []

    async def fake_run(agent, input, max_turns, run_config):
        instructions, input = input[0]["content"][0]["text"], input[1]["content"]
        data = json.loads(input)
        assert agent.name == "visual_producer"
        assert agent.output_type is VisualPlan
        assert agent.model == "test-visual-model"
        assert max_turns == 1 and not agent.tools and not agent.handoffs
        assert run_config.tracing_disabled
        assert "test-only-secret" not in input + instructions
        assert set(data["input"]) == {"script", "cuts", "brief"}
        calls.append(data)
        return SimpleNamespace(final_output=simulated_plan(data["input"]))

    monkeypatch.setattr("produccion.agents.openai_executor.Runner.run", fake_run)
    state = engine.run(root, "visual_producer", None, executor)
    assert len(calls) == 1
    assert engine.run(root, "visual_producer", None, executor) == state
    assert len(calls) == 1
    plan = json.loads((root / state.artifacts[state.active_visual_plan_id].path).read_text())
    assert plan["executor"] == "openai"
    assert plan["model"] == "test-visual-model"
