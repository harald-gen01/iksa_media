"""Escenas de las ramas con OpenAI, en la medida vertical de la plataforma."""

import base64

from produccion.ramas.ejecutor_openai import BranchCallError


class BranchImages:
    provider = "openai"

    def __init__(self, api_key, model, size, client=None):
        self.model, self.size = model, size
        self._api_key, self._client = api_key, client

    def generate(self, prompt) -> bytes:
        # Sin reintentos del SDK: cada imagen pasa por la reserva de la rama.
        try:
            if self._client is None:
                from openai import OpenAI

                self._client = OpenAI(api_key=self._api_key, max_retries=0, timeout=180)
            response = self._client.images.generate(
                model=self.model, prompt=prompt, n=1, size=self.size, output_format="png"
            )
        except Exception:
            raise BranchCallError("openai_image_failed") from None
        if not response.data or len(response.data) != 1 or not response.data[0].b64_json:
            raise BranchCallError("openai_image_empty")
        return base64.b64decode(response.data[0].b64_json, validate=True)
