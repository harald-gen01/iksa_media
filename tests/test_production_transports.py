"""SDKs reales con HTTP interceptado: imágenes y revisión multimodal."""

import base64
import json

import httpx
import pytest
from gemini_helpers import request_for, response_body
from openai import OpenAI

from produccion.agents.gemini_executor import GeminiExecutor
from produccion.config import Settings
from produccion.integrations.image_generation import OpenAIImages
from produccion.integrations.production_render import card
from produccion.storage.project_store import digest


def test_openai_images_uses_exact_model_and_one_request():
    raw, calls = card("Prueba"), []

    def transport(request):
        calls.append(request)
        body = json.loads(request.content)
        assert body == dict(
            model="test-image", prompt="Escena sobria", n=1, size="1536x1024", output_format="png"
        )
        return httpx.Response(
            200, json={"created": 1, "data": [{"b64_json": base64.b64encode(raw).decode()}]}
        )

    client = OpenAI(
        api_key="local-test",
        max_retries=0,
        http_client=httpx.Client(transport=httpx.MockTransport(transport)),
    )
    generator = OpenAIImages(
        Settings(openai_api_key="local-test", openai_model_image_generator="test-image"),
        client=client,
    )
    assert generator.generate("Escena sobria") == raw and len(calls) == 1


def test_gemini_receives_exact_image_bytes_without_author_identity(tmp_path):
    registry, request, settings = request_for()
    raw = card("Revisión local")
    path = tmp_path / "image.png"
    path.write_bytes(raw)
    request = request.model_copy(
        update=dict(
            agent_id="production_reviewer",
            stage="PRODUCTION",
            contract_version=1,
            instruction_sha256=registry.instruction_hash("production_reviewer"),
            input=dict(
                target_id="image",
                target_sha256=digest(raw),
                resource_key="image:visual_001",
                kind="image",
                material="Escena documental",
                context={},
                media=[dict(path="image.png", sha256=digest(raw), mime_type="image/png")],
            ),
        )
    )
    settings.production_review_model = "review-test"
    output = dict(
        verdict="APROBADO",
        rationale="Cumple",
        issues=[],
        checks=dict(
            alignment=True,
            legibility=True,
            factual_fidelity=True,
            context_preserved=True,
            source_visible=True,
            balanced_composition=True,
            no_synthetic_evidence=True,
            editorial_constraints=True,
        ),
    )
    calls = []

    def transport(http_request):
        calls.append(http_request)
        return httpx.Response(200, json=response_body(output))

    executor = GeminiExecutor(
        registry,
        settings,
        project_root=tmp_path,
        http_client=httpx.Client(transport=httpx.MockTransport(transport)),
    )
    assert executor.run(request).output == output and len(calls) == 1
    body = json.loads(calls[0].content)
    parts = body["contents"][0]["parts"]
    assert base64.urlsafe_b64decode(parts[1]["inlineData"]["data"]) == raw
    assert parts[1]["inlineData"]["mimeType"] == "image/png"
    assert "WRITER_SECRET" not in str(body) and not body.get("tools")
    path.write_bytes(b"Changed")
    with pytest.raises(ValueError):
        executor.run(request)
    assert len(calls) == 1
