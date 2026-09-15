"""Vista de contenido para el revisor; la procedencia permanece en el motor."""

import json

from produccion.agents.editorial_contracts import ClaimReviewInput, ValidatorReviewInput


def reviewer_input(request):
    data = dict(request.input)
    if request.agent_id == "claim_auditor":
        data.pop("evidence", None)
    if request.agent_id not in ("validator", "claim_auditor"):
        return data
    for key, value in data.items():
        if isinstance(value, dict) and "content" in value:
            document = json.loads(value["content"])
            data[key] = {"output": document["output"]}
    contract = ValidatorReviewInput if request.agent_id == "validator" else ClaimReviewInput
    return contract.model_validate(data).model_dump(mode="json")
