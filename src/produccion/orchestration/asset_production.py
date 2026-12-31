"""Producir bytes visuales por la ruta declarada, sin administrar consumo."""

from produccion.integrations.evidence_worker import isolated_evidence_image
from produccion.integrations.production_render import card, landscape, png, thumbnail
from produccion.integrations.recipe_render import render_recipe
from produccion.orchestration.thumbnail_reuse import original_from_receipt


def produce_asset(spec, mode, generator, state, services):
    route = spec["route"]
    details = {"route": route, "simulated": mode == "simulada"}
    if route == "thumbnail_recomposition":
        source, parent = original_from_receipt(state, spec["source_receipt"])
        output = thumbnail(
            source,
            spec["copy"],
            highlight=spec.get("highlight"),
            flat_institution=any(
                "institucional" in element.casefold() for element in spec["thumbnail_elements"]
            ),
        )
        return output, source, {
            **details,
            "renderer": "thumbnail-compositor-v3",
            "source_receipt": spec["source_receipt"],
            "source_sha256": parent["source_sha256"],
            "locator": "Recomposición local del original recibido",
        }
    if mode == "simulada":
        data = card("Recurso local de prueba " + str(spec.get("round", 0)), simulated=True)
        if route in ("thumbnail", "thumbnail_recomposition"):
            # La ronda queda al pie, fuera del copy, para que cada intento simulado difiera.
            marked = card(
                "Recurso local de prueba", source=f"Ronda {spec.get('round', 0)}", simulated=True
            )
            data = thumbnail(marked, spec["copy"])
        return data, data, {**details, "model": "SIMULACION", "locator": "SIMULACION"}
    if route == "source_only":
        from produccion.orchestration.document_evidence import original_for

        saved = original_for(state, spec["source_url"])
        original, mime = saved or services.source.fetch(spec["source_url"])
        output, locator = isolated_evidence_image(
            original,
            mime,
            spec["source_url"],
            spec.get("fact"),
            spec.get("round", 0),
            spec.get("description", ""),
        )
        return output, original, {
            **details,
            "source_url": spec["source_url"],
            "mime_type": mime,
            "locator": locator,
        }
    if route == "deterministic_render":
        data = render_recipe(spec)
        return data, data, {
            **details,
            "renderer": spec["renderer_version"],
            "locator": "Dato literal del brief",
        }
    original = generator.generate(spec["prompt"])
    output = (
        thumbnail(original, spec["copy"], highlight=spec.get("highlight"))
        if route == "thumbnail"
        else png(landscape(original))
    )
    return output, original, {
        **details,
        "model": generator.model,
        "locator": "Composición completa",
    }
