"""Identidad de renderers locales que participa en el fingerprint del trabajo."""

VERSIONS = {
    "source_only": "pdf-evidence-crop-v5",
    "deterministic_render": "declarative-render-v2",
}


def renderer_identity(route, recipe_kind=None):
    version = (
        "declarative-bars-v3"
        if route == "deterministic_render" and recipe_kind == "bars"
        else VERSIONS.get(route)
    )
    return {"renderer_version": version} if version else {}
