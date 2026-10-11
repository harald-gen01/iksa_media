from agents import AgentOutputSchema
from pydantic import ValidationError

from produccion.agents.contracts import ResearchOutput, ResearchSource


def test_research_schema_uses_only_supported_url_representation():
    schema = AgentOutputSchema(ResearchOutput).json_schema()
    source_schema = schema["$defs"]["ResearchSource"]["properties"]["url"]
    assert source_schema["type"] == "string"
    assert "format" not in source_schema


def test_research_source_still_requires_http_url():
    values = {
        "source_id": "fuente-1",
        "title": "Fuente primaria",
        "primary": True,
        "accessed_on": "2026-09-07",
        "published_on": "2026-09",
    }
    source = ResearchSource(url="https://www.apple.com/newsroom/", **values)
    assert source.url == "https://www.apple.com/newsroom/"
    for invalid in ("ftp://example.com/file", "no-es-url"):
        try:
            ResearchSource(url=invalid, **values)
        except ValidationError:
            continue
        raise AssertionError(f"Se aceptó una URL inválida: {invalid}")
