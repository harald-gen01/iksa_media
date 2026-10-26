"""Revisión de production_reviewer (Gemini) de la imagen del intro y del outro."""

import json

from produccion.agents.contracts import AgentRequest
from produccion.domain.fingerprints import fingerprint
from produccion.domain.host_pieces import REVIEW_KIND
from produccion.domain.production_review import ProductionReview, ProductionReviewInput
from produccion.orchestration.consumption_budget import reserve
from produccion.orchestration.host_ledger import failed, record
from produccion.storage.authorization import artifact_document

REVIEWER = "production_reviewer"
USE = (
    "Imagen fija que acompaña la voz del conductor en el video armado. Debe ilustrar el "
    "sentido de su texto con una escena realista y sobria, sin personas ni rostros, y sin "
    "texto, cifras, gráficas, interfaces, documentos, logotipos ni pantallas."
)


def _request(state, reviewer, payload):
    registry = reviewer.registry
    request = AgentRequest(
        request_id="0" * 64,
        project_id=state.project_id,
        revision=state.revision,
        stage=state.stage,
        agent_id=REVIEWER,
        instruction_sha256=registry.instruction_hash(REVIEWER),
        contract_version=registry.get(REVIEWER).contract_version,
        channel=state.channel_profile,
        executor=reviewer.name,
        model=reviewer.model_for(REVIEWER),
        input=payload,
    )
    identity = request.model_dump(mode="json", exclude={"request_id"})
    return request.model_copy(update={"request_id": fingerprint(identity)})


def review_image(projects, reviewer, state, segment, receipt):
    """(estado, ProductionReview) de la imagen del intro o del outro."""
    payload = ProductionReviewInput(
        target_id=f"conductor_{segment.segment_id}",
        target_sha256=receipt.sha256,
        resource_key=f"host_image:{segment.segment_id}",
        kind="image",
        material=receipt.prompt,
        context={"use": USE, "spoken_text": segment.spoken_text},
        media=[{"path": receipt.path, "sha256": receipt.sha256, "mime_type": "image/png"}],
    )
    return review(projects, reviewer, state, payload, receipt.host_segments_id, REVIEW_KIND)


def review(projects, reviewer, state, payload, scope, kind):
    """(estado, ProductionReview); una revisión registrada para estos bytes no se repite.

    `scope` distingue el recurso (las tomas de un mismo origen comparten límite) y `kind`
    es el tipo de artefacto con que se registra.
    """
    target_id, payload = payload.target_id, payload.model_dump(mode="json")
    for key in reversed([k for k, ref in state.artifacts.items() if ref.kind == kind]):
        document = artifact_document(state, key)
        if document["input"] == payload:
            return state, ProductionReview.model_validate(document["output"])
    request = _request(state, reviewer, payload)
    # La huella no lleva la revisión del proyecto, que cambia con cada reserva.
    work = fingerprint(
        {
            "agent": REVIEWER,
            "model": request.model,
            "input": payload,
            "instructions": request.instruction_sha256,
        }
    )
    resource = fingerprint({"agent": REVIEWER, "target": target_id, "host_segments": scope})
    while True:
        state, attempt = reserve(
            projects,
            state,
            work_key=work,
            resource_key=resource,
            agent_id=REVIEWER,
            provider=reviewer.name,
            resource=f"{reviewer.name}_calls",
            quantity=1,
        )
        try:
            result = reviewer.run(request)
            if (result.request_id, result.agent_id, result.model) != (
                request.request_id,
                REVIEWER,
                request.model,
            ):
                raise ValueError("La respuesta no corresponde al revisor solicitado.")
            review = ProductionReview.model_validate(result.output)
        except Exception as error:
            state = failed(projects, state, attempt, error)
            continue
        document = {
            "input": payload,
            "output": review.model_dump(mode="json"),
            "request_id": request.request_id,
            "executor": result.executor,
            "model": result.model,
            "instruction_sha256": request.instruction_sha256,
        }
        key = f"revision_{target_id}_{request.request_id[:16]}"
        state = record(
            projects,
            state,
            attempt,
            key,
            kind,
            REVIEWER,
            json.dumps(document, ensure_ascii=False, indent=2),
        )
        return state, review
