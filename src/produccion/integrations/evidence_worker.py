"""Proceso aparte que abre la fuente y compone la imagen de evidencia."""

from produccion.integrations.evidence_image import evidence_image
from produccion.integrations.isolated_process import call_isolated, serve


def isolated_evidence_image(data, mime_type, url, fact, revision=0, description=""):
    """Igual que `evidence_image`, sin abrir el archivo externo en el proceso principal."""
    request = dict(
        mime_type=mime_type, url=url, fact=fact, revision=revision, description=description
    )
    result, output = call_isolated("produccion.integrations.evidence_worker", data, request)
    return output, result["locator"]


def _compose(data, request):
    output, locator = evidence_image(data, **request)
    return {"locator": locator}, output


if __name__ == "__main__":
    serve(_compose)
