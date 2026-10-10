"""Aporte ligado al brief, idempotencia y recuperación sin llamadas."""

import pytest
from commercial_helpers import approve_brief, commercial_flow
from consumption_helpers import policy
from document_helpers import text_pdf
from typer.testing import CliRunner

from produccion.cli import app
from produccion.domain.automation import AutomationFailure
from produccion.domain.document_evidence import DocumentEvidence
from produccion.orchestration.document_evidence import (
    SourceEvidenceFailure,
    load_evidence,
    prepare_evidence,
)
from produccion.orchestration.document_import import import_document, import_pdf
from produccion.orchestration.manual_source_recovery import (
    resume_if_available,
    resume_manual_preflight,
)
from produccion.orchestration.research_preflight import reject_candidate
from produccion.storage.project_store import digest


def setup_import(tmp_path, approved=True):
    engine, root, _ = commercial_flow(tmp_path)
    state = approve_brief(engine, root) if approved else engine.store.load(root)
    directory = root / "01_investigacion/aportes"
    data = text_pdf()
    (directory / "report.pdf").write_bytes(data)
    args = dict(
        source_id="simulada",
        brief_sha256=state.artifacts[state.active_brief_id].sha256,
        file="01_investigacion/aportes/report.pdf",
        sha256=digest(data),
        provided_by="Test user",
    )
    return engine, root, args


def test_manual_pdf_survives_resume_and_is_not_redownloaded(tmp_path):
    engine, root, args = setup_import(tmp_path)
    state = import_pdf(engine.store, root, **args)
    assert import_pdf(engine.store, root, **args) == state
    assert engine.store.verify(root)[1] == []

    class NoNetwork:
        def fetch(self, *args, **kwargs):
            pytest.fail("No repetir descarga")

    state = prepare_evidence(engine.store, state, NoNetwork())
    doc = DocumentEvidence.model_validate_json(load_evidence(state).content).sources[0]
    assert doc.acquisition == "manual" and doc.provided_by == "Test user"
    assert next(f for f in doc.files if f.kind == "original").sha256 == args["sha256"]


def test_manual_html_uses_static_extractor_and_preserves_origin(tmp_path):
    engine, root, args = setup_import(tmp_path)
    data = (
        b"<html><body><h1>Official guide</h1><p>"
        + b"verified text " * 10
        + b"</p></body></html>"
    )
    path = root / "01_investigacion/aportes/guide.html"
    path.write_bytes(data)
    args.update(file=str(path.relative_to(root)), sha256=digest(data))
    state = import_document(engine.store, root, **args)
    state = prepare_evidence(engine.store, state, fetcher=None)
    doc = DocumentEvidence.model_validate_json(load_evidence(state).content).sources[0]
    assert (doc.mime_type, doc.pages, doc.acquisition) == ("text/html", 0, "manual")
    assert next(f for f in doc.files if f.kind == "original").sha256 == args["sha256"]


@pytest.mark.parametrize(
    "field,value",
    [
        ("source_id", "new-url"),
        ("brief_sha256", "a" * 64),
        ("sha256", "a" * 64),
        ("file", "../outside.pdf"),
        ("provided_by", " "),
    ],
)
def test_invalid_manual_binding_blocks_snapshot(tmp_path, field, value):
    engine, root, args = setup_import(tmp_path)
    args[field] = value
    with pytest.raises(ValueError):
        import_pdf(engine.store, root, **args)
    assert not any((root / "01_investigacion/fuentes").iterdir())


def test_manual_file_cannot_approve_brief_and_replacement_is_versioned(tmp_path):
    engine, root, args = setup_import(tmp_path, approved=False)
    with pytest.raises(ValueError, match="aprobación humana"):
        import_pdf(engine.store, root, **args)
    approve_brief(engine, root)
    state = import_pdf(engine.store, root, **args)
    new_data = text_pdf(vector=True)
    (root / args["file"]).write_bytes(new_data)
    args["sha256"] = digest(new_data)
    replaced = import_pdf(engine.store, root, **args)
    assert replaced.revision == state.revision + 1
    assert len(list((root / "01_investigacion/fuentes").glob("*/snapshot.json"))) == 2


def test_manual_pdf_resolves_preflight_without_approving_brief(tmp_path):
    engine, root, args = setup_import(tmp_path, approved=False)
    state = policy(root)
    failure = SourceEvidenceFailure(
        [
            {
                "source_id": "simulada",
                "url": "https://example.invalid/demo",
                "reason": "SOURCE_TIMEOUT",
            }
        ]
    )
    state = reject_candidate(engine.store, state, failure)
    with pytest.raises(AutomationFailure) as blocked:
        resume_manual_preflight(engine.store, state)
    assert blocked.value.block.code == "SOURCE_MANUAL_INPUT_REQUIRED"
    assert "https://example.invalid/demo" in blocked.value.block.safe_message
    assert resume_if_available(engine.store, state, "real", False) == state

    state = import_pdf(engine.store, root, **args)
    state = resume_if_available(engine.store, state, "real", False)
    assert state.stage == "AWAITING_BRIEF_APPROVAL"
    assert not state.approvals and load_evidence(state, approved=False)


def test_cli_requires_origin_declaration_and_shows_approved_urls(tmp_path):
    engine, root, args = setup_import(tmp_path)
    runner = CliRunner()
    status = runner.invoke(app, ["fuentes", "estado", "--ruta", str(root)])
    assert status.exit_code == 0 and "https://example.invalid/demo" in status.stdout
    command = ["fuentes", "aportar", "--ruta", str(root)]
    for key, flag in [
        ("source_id", "fuente"),
        ("brief_sha256", "brief-sha256"),
        ("file", "archivo"),
        ("sha256", "sha256"),
        ("provided_by", "aportado-por"),
    ]:
        command.extend(["--" + flag, args[key]])
    assert runner.invoke(app, command).exit_code == 1
    assert runner.invoke(app, command + ["--confirmar-origen"]).exit_code == 0
    assert "APORTE_MANUAL" in runner.invoke(app, ["fuentes", "estado", "--ruta", str(root)]).stdout
    assert engine.store.verify(root)[1] == []
