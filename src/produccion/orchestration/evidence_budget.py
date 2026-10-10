"""Ajustar la evidencia al límite de entrada sin descartar documentos reales."""

import json

from produccion.agents.contracts import ResearchOutput
from produccion.domain.document_evidence import SOURCE_INPUT_LIMIT


def fit_input_budget(sources):
    """Quita imágenes de página, de mayor a menor, hasta caber; conserva todo el texto."""
    sources = [source.model_copy(deep=True) for source in sources]

    def total():
        return sum(f.size for s in sources for f in s.files if f.kind != "original")

    while total() > SOURCE_INPUT_LIMIT:
        images = [(f.size, -i, f.path) for i, s in enumerate(sources) for f in s.files
                  if f.kind == "page"]
        if not images:
            raise ValueError("SOURCE_INPUT_LIMIT")
        _, index, path = max(images)
        source = sources[-index]
        source.files = [f for f in source.files if f.path != path]
    return sources


def source_facts(brief_content, source_id):
    """Hechos del brief que citan una fuente; orientan qué páginas conservar de un PDF largo."""
    output = ResearchOutput.model_validate(json.loads(brief_content)["output"])
    facts = output.datos_brutales + output.hechos_sorprendentes.findings + output.contradicciones
    return [fact.statement for fact in facts if source_id in fact.source_ids]
