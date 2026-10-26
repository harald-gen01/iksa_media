"""Generación narrativa OpenAI con una sola solicitud y salida binaria."""

import base64

from openai import OpenAI


class OpenAIImages:
    name = "openai"

    def __init__(self, settings, *, client=None):
        if not settings.openai_api_key or not settings.openai_model_image_generator:
            raise ValueError("Configura la clave OpenAI y el modelo de imágenes.")
        self.model = settings.openai_model_image_generator
        self.client = client or OpenAI(
            api_key=settings.openai_api_key.get_secret_value(),
            max_retries=0,
            timeout=180,
        )

    def generate(self, prompt):
        response = self.client.images.generate(
            model=self.model,
            prompt=prompt,
            n=1,
            size="1536x1024",
            output_format="png",
        )
        return _single_png(response)

    def edit(self, prompt, images):
        """Una imagen a partir de otras; `images`: (nombre, bytes, tipo MIME) de cada una.

        La fidelidad alta conserva los rasgos de un rostro de referencia.
        """
        response = self.client.images.edit(
            model=self.model,
            image=list(images),
            prompt=prompt,
            input_fidelity="high",
            n=1,
            size="1536x1024",
            output_format="png",
        )
        return _single_png(response)


def _single_png(response):
    if not response.data or len(response.data) != 1 or not response.data[0].b64_json:
        raise ValueError("El proveedor no devolvió una imagen completa.")
    return base64.b64decode(response.data[0].b64_json, validate=True)
