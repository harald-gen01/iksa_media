"""Solicitudes y transporte HTTP sin servicios externos."""

import json
from uuid import uuid4

from produccion.agents.contracts import AgentRequest
from produccion.agents.executor import SimulatedExecutor
from produccion.agents.registry import AgentRegistry
from produccion.config import Settings, system_root
from produccion.domain.models import ChannelProfile


def request_for(role="validator"):
    registry = AgentRegistry(system_root())
    base = dict(
        request_id="a" * 64,
        project_id=uuid4(),
        revision=0,
        stage="RESEARCH",
        contract_version=1,
        channel=ChannelProfile(name="Prueba"),
        executor="simulated",
        model=None,
    )
    research = AgentRequest(
        **base,
        agent_id="research_producer",
        instruction_sha256=registry.instruction_hash("research_producer"),
        input={},
    )
    brief = SimulatedExecutor(registry)._department_result(research).output

    def artifact(output):
        return dict(
            artifact_id="test",
            version=1,
            sha256="b" * 64,
            content=json.dumps(
                {
                    "output": output,
                    "executor": "WRITER_SECRET_PROVIDER",
                    "model": "WRITER_SECRET_MODEL",
                }
            ),
        )

    payload = {"brief": artifact(brief), "script": artifact({"script": "Texto sin cifras."})}
    if role == "validator":
        payload.update(previous_diagnosis=None, cycle=1, round_number=1)
    base.update(executor="gemini", model="review-test", stage="VALIDATING")
    base["contract_version"] = registry.get(role).contract_version
    request = AgentRequest(
        **base, agent_id=role, input=payload, instruction_sha256=registry.instruction_hash(role)
    )
    settings = Settings(
        gemini_api_key="private-api-key",
        role_models={role: {"provider": "gemini", "model": "review-test"}},
    )
    return registry, request, settings


def response_body(output, *, sources=None, finish="STOP"):
    candidate = {
        "content": {"role": "model", "parts": [{"text": json.dumps(output)}]},
        "finishReason": finish,
    }
    if sources is not None:
        candidate["urlContextMetadata"] = {"urlMetadata": sources}
    return {"candidates": [candidate]}
