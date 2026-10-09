"""Un aporte manual sustituye evidencia defectuosa sin borrar el historial."""

from commercial_helpers import approve_brief, commercial_flow
from document_helpers import DocumentFetcher, text_pdf

from produccion.domain.document_evidence import DocumentEvidence
from produccion.orchestration.departments import read_input
from produccion.orchestration.document_evidence import load_evidence, prepare_evidence
from produccion.orchestration.document_import import import_document
from produccion.storage.project_store import digest


def test_manual_source_versions_an_existing_automatic_snapshot(tmp_path):
    engine, root, _ = commercial_flow(tmp_path)
    state = approve_brief(engine, root)
    automatic = text_pdf()
    state = prepare_evidence(engine.store, state, DocumentFetcher(automatic))
    old_ref = load_evidence(state)

    manual = text_pdf(vector=True)
    path = root / "01_investigacion/aportes/recovered.pdf"
    path.write_bytes(manual)
    state = import_document(
        engine.store,
        root,
        source_id="simulada",
        brief_sha256=state.artifacts[state.active_brief_id].sha256,
        file=str(path.relative_to(root)),
        sha256=digest(manual),
        provided_by="Test user",
    )

    new_ref = load_evidence(state)
    assert (old_ref.artifact_id, new_ref.artifact_id) == (
        "fuentes_brief_v001",
        "fuentes_brief_v001_v002",
    )
    old = DocumentEvidence.model_validate_json(read_input(state, old_ref.artifact_id).content)
    new = DocumentEvidence.model_validate_json(new_ref.content)
    old_original = next(f for f in old.sources[0].files if f.kind == "original")
    new_original = next(f for f in new.sources[0].files if f.kind == "original")
    assert (old_original.sha256, new_original.sha256) == (digest(automatic), digest(manual))
    assert new.sources[0].acquisition == "manual"
    assert (root / old_original.path).is_file()
    assert engine.store.verify(root)[1] == []
