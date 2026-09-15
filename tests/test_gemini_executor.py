"""Transporte real del SDK interceptado: esquema, aislamiento y fallos."""

import json

import httpx
import pytest
from gemini_helpers import request_for, response_body

from produccion.agents.gemini_executor import GeminiExecutionError, GeminiExecutor

OUTPUT = {"verdict": "APROBADO", "rationale": "Cumple.", "issues": []}


def test_sdk_http_contract_and_blind_reviewer():
    registry, request, settings = request_for()
    calls = []

    def transport(http_request):
        calls.append(http_request)
        body = json.loads(http_request.content)
        assert "generateContent" in str(http_request.url)
        assert http_request.headers["x-goog-api-key"] == "private-api-key"
        assert "WRITER_SECRET" not in http_request.content.decode()
        assert "private-api-key" not in http_request.content.decode()
        assert body["generationConfig"]["responseMimeType"] == "application/json"
        assert body["generationConfig"]["responseJsonSchema"]["additionalProperties"] is False
        assert not body.get("tools")
        return httpx.Response(200, json=response_body(OUTPUT))

    executor = GeminiExecutor(
        registry, settings, http_client=httpx.Client(transport=httpx.MockTransport(transport))
    )
    result = executor.run(request)
    assert result.output == OUTPUT and result.executor == "gemini"
    assert result.request_id == request.request_id and len(calls) == 1


@pytest.mark.parametrize(
    "failure", ["timeout", "connection", "http", "schema", "truncated", "empty"]
)
def test_failures_are_safe_and_never_retried(failure):
    registry, request, settings = request_for()
    calls = []

    def transport(http_request):
        calls.append(http_request)
        if failure == "timeout":
            raise httpx.ReadTimeout("private-api-key prompt secret", request=http_request)
        if failure == "connection":
            raise httpx.ConnectError("private-api-key prompt secret", request=http_request)
        if failure == "http":
            return httpx.Response(503, json={"error": {"code": 503, "message": "secret-body"}})
        body = response_body(
            {"unknown": "secret-body"} if failure == "schema" else OUTPUT,
            finish="MAX_TOKENS" if failure == "truncated" else "STOP",
        )
        return httpx.Response(200, json={} if failure == "empty" else body)

    executor = GeminiExecutor(
        registry, settings, http_client=httpx.Client(transport=httpx.MockTransport(transport))
    )
    with pytest.raises(GeminiExecutionError) as error:
        executor.run(request)
    assert len(calls) == 1
    assert "secret" not in str(error.value) + error.value.diagnostic
    if failure == "connection":
        assert error.value.diagnostic == "gemini_connection_error"
    if failure == "timeout":
        assert error.value.diagnostic == "gemini_timeout"


def test_wrong_provider_fails_before_http():
    registry, request, settings = request_for()
    executor = GeminiExecutor(registry, settings)
    with pytest.raises(ValueError, match="corresponde"):
        executor.run(request.model_copy(update={"executor": "openai"}))
