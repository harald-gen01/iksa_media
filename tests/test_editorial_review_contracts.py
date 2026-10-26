"""Ambos proveedores reciben la misma vista ciega y el esquema de su ronda."""

import json
from types import SimpleNamespace

import httpx
import pytest
from gemini_helpers import request_for, response_body

from produccion.agents.editorial_contracts import review_output_type
from produccion.agents.gemini_executor import GeminiExecutionError, GeminiExecutor
from produccion.agents.openai_executor import OpenAIExecutor
from produccion.agents.reviewer_input import reviewer_input
from produccion.config import Settings


@pytest.mark.parametrize("round_number", [1, 2, 3])
def test_openai_reviewer_receives_blind_typed_input(monkeypatch, round_number):
    registry, request, _ = request_for()
    request.executor, request.model = "openai", "review-test"
    request.input["round_number"] = round_number
    settings = Settings(openai_api_key="test-key", openai_model_validator="review-test")

    async def fake_run(agent, input, **kwargs):
        input = input[1]["content"]
        assert json.loads(input)["input"] == reviewer_input(request)
        assert "WRITER_SECRET" not in input
        expected = review_output_type(request, None)
        assert agent.output_type is expected
        return SimpleNamespace(
            final_output=expected(verdict="APROBADO", rationale="Cumple", issues=[])
        )

    monkeypatch.setattr("produccion.agents.openai_executor.Runner.run", fake_run)
    assert OpenAIExecutor(registry, settings).run(request).output["verdict"] == "APROBADO"


@pytest.mark.parametrize(
    "round_number,verdict", [(1, "APROBADO CON OBSERVACIONES"), (3, "REESCRIBIR")]
)
def test_gemini_rejects_verdict_outside_round(round_number, verdict):
    registry, request, settings = request_for()
    request.input["round_number"] = round_number
    output = {
        "verdict": verdict,
        "rationale": "Revisar",
        "issues": [{"problem": "Problema", "location": "Inicio", "correction_goal": "Corregir"}],
    }

    def transport(http_request):
        schema = json.loads(http_request.content)["generationConfig"]["responseJsonSchema"]
        assert verdict not in schema["properties"]["verdict"]["enum"]
        return httpx.Response(200, json=response_body(output))

    client = httpx.Client(transport=httpx.MockTransport(transport))
    with pytest.raises(GeminiExecutionError):
        GeminiExecutor(registry, settings, http_client=client).run(request)
