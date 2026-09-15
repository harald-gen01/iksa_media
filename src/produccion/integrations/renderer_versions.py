"""Identidad de renderers locales que participa en el fingerprint del trabajo."""

VERSIONS = {
    "source_only": "pdf-evidence-crop-v4",
    "deterministic_render": "declarative-render-v1",
}


def renderer_identity(route):
    version = VERSIONS.get(route)
    return {"renderer_version": version} if version else {}
