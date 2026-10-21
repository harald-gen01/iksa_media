"""Llamada propia de las ramas a Gemini; el ejecutor de la rama YouTube no cambia."""

import httpx
from google import genai
from google.genai import types
from pydantic import ValidationError

from produccion.domain.output_rejection import OutputRejected
from produccion.ramas.ejecutor_openai import GUARD, BranchCallError, message

TIMEOUT_MS = 120_000


def diagnostic(error):
    """Códigos cerrados; ni mensajes, claves, prompts ni atributos remotos arbitrarios."""
    code = getattr(error, "code", None)
    if type(code) is int and 100 <= code <= 599:
        return f"gemini_http_{code}"
    if isinstance(error, (TimeoutError, httpx.TimeoutException)):
        return "gemini_timeout"
    if isinstance(error, httpx.ConnectError):
        return "gemini_connection_error"
    return "gemini_invalid_result"


class BranchGemini:
    provider = "gemini"

    def __init__(self, api_key, model):
        if api_key is None:
            raise ValueError("Configura GEMINI_API_KEY para la ejecución real.")
        self.api_key = api_key
        self.model = model

    def _generate(self, instructions, payload, output_type, retry_note, images):
        with genai.Client(
            api_key=self.api_key.get_secret_value(),
            vertexai=False,
            http_options=types.HttpOptions(
                api_version="v1beta",
                timeout=TIMEOUT_MS,
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        ) as client:
            response = client.models.generate_content(
                model=self.model,
                contents=[
                    *(types.Part.from_bytes(data=data, mime_type="image/png") for data in images),
                    message(payload, retry_note),
                ],
                config=types.GenerateContentConfig(
                    system_instruction=instructions + GUARD,
                    response_mime_type="application/json",
                    response_json_schema=output_type.model_json_schema(),
                    tools=None,
                    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
                ),
            )
        if not response.candidates or len(response.candidates) != 1:
            raise ValueError("candidate_missing")
        candidate = response.candidates[0]
        if candidate.finish_reason != types.FinishReason.STOP or not candidate.content:
            raise ValueError("candidate_incomplete")
        return "".join(
            part.text or "" for part in candidate.content.parts or [] if not part.thought
        )

    def run(self, agent_id, instructions, payload, output_type, retry_note=None, images=()):
        """`images`: PNG que el revisor ve junto con la entrada, como en la revisión de YouTube."""
        try:
            raw = self._generate(instructions, payload, output_type, retry_note, images)
        except Exception as error:
            raise BranchCallError(diagnostic(error)) from None
        try:
            return output_type.model_validate_json(raw).model_dump(mode="json")
        except ValidationError:
            raise OutputRejected("output_schema_invalid") from None
