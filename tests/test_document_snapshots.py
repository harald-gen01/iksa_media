"""Brief aprobado, reanudación y adulteración de originales y derivados."""

import pytest
from commercial_helpers import approve_brief, commercial_flow
from document_helpers import DocumentFetcher, text_pdf

from produccion.domain.document_evidence import DocumentEvidence
from produccion.orchestration.document_evidence import (
    evidence_artifact_ids,
    load_evidence,
    prepare_evidence,
)


def test_snapshot_requires_approval_and_reuses_exact_bytes(tmp_path):
    engine, root, _ = commercial_flow(tmp_path)
    fetcher = DocumentFetcher(text_pdf())
    with pytest.raises(ValueError, match="aprobación humana"):
        prepare_evidence(engine.store, engine.store.load(root), fetcher)
    assert fetcher.calls == 0
    state = approve_brief(engine, root)
    state = prepare_evidence(engine.store, state, fetcher)
    before = {
        p: p.read_bytes() for p in (root / "01_investigacion/fuentes").rglob("*") if p.is_file()
    }
    assert prepare_evidence(engine.store, state, fetcher) == state
    assert fetcher.calls == 1
    assert all(p.read_bytes() == data for p, data in before.items())
    assert len(evidence_artifact_ids(state)) == 4
    assert engine.store.verify(root)[1] == []


@pytest.mark.parametrize("kind", ["original", "markdown", "page"])
def test_tampering_blocks_reuse_without_redownload(tmp_path, kind):
    engine, root, _ = commercial_flow(tmp_path)
    state = approve_brief(engine, root)
    fetcher = DocumentFetcher(text_pdf(numbers=True))
    state = prepare_evidence(engine.store, state, fetcher)
    manifest = DocumentEvidence.model_validate_json(load_evidence(state).content)
    ref = next(f for f in manifest.sources[0].files if f.kind == kind)
    (root / ref.path).write_bytes(b"changed")
    with pytest.raises(ValueError, match="SOURCE_"):
        prepare_evidence(engine.store, state, fetcher)
    assert fetcher.calls == 1


def test_completed_download_survives_registration_failure(tmp_path, monkeypatch):
    engine, root, _ = commercial_flow(tmp_path)
    state = approve_brief(engine, root)
    fetcher = DocumentFetcher(text_pdf())
    with monkeypatch.context() as patch:
        patch.setattr(engine.store, "save", lambda *_args, **_kw: (_ for _ in ()).throw(OSError()))
        with pytest.raises(OSError):
            prepare_evidence(engine.store, state, fetcher)
    state = prepare_evidence(engine.store, engine.store.load(root), fetcher)
    assert load_evidence(state) and fetcher.calls == 1


def test_visual_evidence_reuses_audited_original(tmp_path):
    from types import SimpleNamespace

    from produccion.orchestration.asset_jobs import AssetJobs

    engine, root, _ = commercial_flow(tmp_path)
    state = approve_brief(engine, root)
    raw = text_pdf()
    state = prepare_evidence(engine.store, state, DocumentFetcher(raw))
    source = SimpleNamespace(fetch=lambda *_a: pytest.fail("No descargar otro original"))
    spec = dict(route="source_only", source_url="https://example.invalid/demo", fact=None)
    _, original, details = AssetJobs(engine.store, SimpleNamespace(source=source))._produce(
        spec, "real", None, state,
    )
    assert original == raw and details["mime_type"] == "application/pdf"
