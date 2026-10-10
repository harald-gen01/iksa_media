"""Aporte documental explícito contra una fuente y un brief aprobados."""

import json

from produccion.agents.contracts import ResearchOutput
from produccion.domain.layout import absolute_root, contained_path
from produccion.domain.states import WorkflowState
from produccion.orchestration.evidence_budget import source_facts
from produccion.storage.authorization import artifact_document, require_brief_authorization
from produccion.storage.document_records import register_document
from produccion.storage.document_snapshots import snapshot
from produccion.storage.files import file_lock
from produccion.storage.project_store import digest


def approved_sources(state):
    from produccion.orchestration.departments import read_input

    require_brief_authorization(state, state.active_brief_id)
    ref = read_input(state, state.active_brief_id, approved=True)
    return ref, ResearchOutput.model_validate(json.loads(ref.content)["output"]).fuentes


def contributable_sources(state):
    brief_artifact = state.artifacts[state.active_brief_id]
    try:
        require_brief_authorization(state, state.active_brief_id)
        approved = True
    except ValueError:
        approved = False
    if approved:
        brief, sources = approved_sources(state)
        return brief, sources, None
    diagnosis = state.artifacts.get(state.active_diagnosis_id)
    if (
        state.stage != WorkflowState.RESEARCH
        or not diagnosis
        or diagnosis.kind != "source_preflight"
    ):
        require_brief_authorization(state, state.active_brief_id)
    report = artifact_document(state, state.active_diagnosis_id)
    if (report["brief_id"], report["brief_sha256"]) != (
        state.active_brief_id,
        brief_artifact.sha256,
    ):
        raise ValueError("SOURCE_BRIEF_MISMATCH")
    from produccion.orchestration.departments import read_input

    brief = read_input(state, state.active_brief_id)
    sources = ResearchOutput.model_validate(json.loads(brief.content)["output"]).fuentes
    return brief, sources, {item["source_id"] for item in report["failures"]}


def import_document(store, root, *, source_id, brief_sha256, file, sha256, provided_by):
    root = absolute_root(root)
    with file_lock(contained_path(root, ".execution.lock")):
        state, issues = store.verify(root)
        if issues:
            raise ValueError("SOURCE_PROJECT_INTEGRITY")
        brief, sources, failed_ids = contributable_sources(state)
        if brief.sha256 != brief_sha256:
            raise ValueError("SOURCE_BRIEF_MISMATCH")
        source = next((s for s in sources if s.source_id == source_id), None)
        if source is None:
            raise ValueError("SOURCE_NOT_IN_BRIEF")
        if failed_ids is not None and source_id not in failed_ids:
            raise ValueError("SOURCE_NOT_FAILED")
        from urllib.parse import urlsplit

        parsed = urlsplit(source.url)
        if (
            parsed.scheme != "https"
            or parsed.port not in (None, 443)
            or parsed.username is not None
        ):
            raise ValueError("SOURCE_HTTPS_REQUIRED")
        if not provided_by.strip():
            raise ValueError("SOURCE_MANUAL_AUTHOR_REQUIRED")
        path = contained_path(root, file)
        if not path.is_relative_to(root / "01_investigacion/aportes") or not path.is_file():
            raise ValueError("SOURCE_IMPORT_PATH")
        with path.open("rb") as stream:
            data = stream.read(20_000_001)
        if len(data) > 20_000_000:
            raise ValueError("SOURCE_DOWNLOAD_LIMIT")
        mime = "application/pdf" if data.startswith(b"%PDF-") else "text/html"
        if digest(data) != sha256:
            raise ValueError("SOURCE_HASH_CHANGED")
        document, metadata = snapshot(
            root,
            brief.sha256,
            source,
            supplied=data,
            supplied_mime=mime,
            provided_by=provided_by,
            facts=source_facts(brief.content, source_id),
        )
        candidate = state.model_copy(deep=True)
        register_document(candidate, document, metadata)
        from produccion.orchestration.document_evidence import replace_evidence_source

        generated = replace_evidence_source(candidate, document)
        if candidate.artifacts == state.artifacts:
            return state
        return store.save(candidate, state.revision, generated_files=generated)


import_pdf = import_document
