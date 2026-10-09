"""El límite de entrada recorta imágenes, nunca descarta fuentes ni su texto."""

import pytest

from produccion.domain.document_evidence import (
    SOURCE_INPUT_LIMIT,
    DocumentSource,
    EvidenceFile,
)
from produccion.orchestration.evidence_budget import fit_input_budget


def source(source_id, page_sizes, markdown=1_000):
    files = [
        EvidenceFile(
            path=f"{source_id}/original.pdf", sha256="a" * 64, size=5_000, kind="original"
        ),
        EvidenceFile(
            path=f"{source_id}/contenido.md", sha256="b" * 64, size=markdown, kind="markdown"
        ),
    ] + [
        EvidenceFile(
            path=f"{source_id}/pagina_{n:03d}.png", sha256="c" * 64, size=size, kind="page", page=n
        )
        for n, size in enumerate(page_sizes, 1)
    ]
    return DocumentSource(
        url=f"https://example.com/{source_id}.pdf",
        source_id=source_id,
        accessed_at="2026-10-08T00:00:00+00:00",
        pages=max(len(page_sizes), 1),
        files=files,
    )


def test_within_budget_is_unchanged():
    sources = [source("S1", [1_000_000]), source("S2", [2_000_000])]
    assert fit_input_budget(sources) == sources


def test_over_budget_drops_largest_images_and_keeps_every_source_and_text():
    sources = [source("S1", [6_000_000, 100_000]), source("S2", [5_000_000, 4_000_000])]
    fitted = fit_input_budget(sources)
    kept = {f.path for s in fitted for f in s.files}
    assert [s.source_id for s in fitted] == ["S1", "S2"]
    assert "S1/pagina_001.png" not in kept and "S1/pagina_002.png" in kept
    assert {"S1/contenido.md", "S2/contenido.md", "S1/original.pdf"} <= kept
    sent = sum(f.size for s in fitted for f in s.files if f.kind != "original")
    assert sent <= SOURCE_INPUT_LIMIT
    assert len(sources[0].files) == 4


def test_text_alone_over_budget_still_blocks():
    with pytest.raises(ValueError, match="SOURCE_INPUT_LIMIT"):
        fit_input_budget([source("S1", [], markdown=SOURCE_INPUT_LIMIT + 1)])
