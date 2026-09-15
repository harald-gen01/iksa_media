"""Preparar fuentes aprobadas antes de reservar una llamada factual."""

import json

from produccion.agents.contracts import ResearchOutput
from produccion.domain.document_evidence import DocumentEvidence
from produccion.domain.models import ArtifactRecord
from produccion.orchestration.departments import read_input
from produccion.storage.authorization import require_human_approval
from produccion.storage.document_records import register_document
from produccion.storage.document_snapshots import read_verified, snapshot
from produccion.storage.project_store import digest


class SourceEvidenceFailure(ValueError):
    def __init__(self, failures):
        self.failures = failures
        detail = "; ".join(
            f"SOURCE_FAILED | {item['source_id']} | {item['url']} | {item['reason']}"
            for item in failures
        )
        super().__init__(detail)


def safe_failure(source, error):
    reason = str(error)
    if not reason.startswith(("SOURCE_", "PDF_", "HTML_")):
        reason = "SOURCE_PROCESSING_FAILED"
    return {"source_id": source.source_id, "url": str(source.url), "reason": reason}


def evidence_id(state):
    return f"fuentes_{state.active_brief_id}"


def load_evidence(state, *, approved=True):
    key = evidence_id(state)
    if key not in state.artifacts:
        return None
    ref = read_input(state, key)
    evidence = DocumentEvidence.model_validate_json(ref.content)
    brief = state.artifacts[state.active_brief_id]
    if (evidence.project_id, evidence.brief_id, evidence.brief_sha256) != (
        str(state.project_id),
        state.active_brief_id,
        brief.sha256,
    ):
        raise ValueError("SOURCE_BRIEF_MISMATCH")
    declared = ResearchOutput.model_validate(
        json.loads(read_input(state, state.active_brief_id, approved=approved).content)["output"]
    ).fuentes
    if [(s.source_id, s.url) for s in evidence.sources] != [(s.source_id, s.url) for s in declared]:
        raise ValueError("SOURCE_LIST_MISMATCH")
    for source in evidence.sources:
        for item in source.files:
            read_verified(state.root, item)
    return ref


def prepare_evidence(store, state, fetcher=None, *, approved=True):
    if approved:
        require_human_approval(state, state.active_brief_id, "brief")
    if load_evidence(state, approved=approved):
        return state
    brief = read_input(state, state.active_brief_id, approved=approved)
    sources = ResearchOutput.model_validate(json.loads(brief.content)["output"]).fuentes
    if len(sources) > 20:
        raise ValueError("SOURCE_COUNT_LIMIT")
    candidate, collected, failures = state.model_copy(deep=True), [], []
    for source in sources:
        try:
            document, metadata = snapshot(state.root, brief.sha256, source, fetcher)
        except (ValueError, OSError) as error:
            failures.append(safe_failure(source, error))
            continue
        collected.append(document)
        register_document(candidate, document, metadata)
    if failures:
        raise SourceEvidenceFailure(failures)
    evidence = DocumentEvidence(
        processor="documents-v2",
        project_id=str(state.project_id),
        brief_id=state.active_brief_id,
        brief_sha256=brief.sha256,
        sources=collected,
    )
    if sum(f.size for s in collected for f in s.files if f.kind != "original") > 12_000_000:
        raise ValueError("SOURCE_INPUT_LIMIT")
    key, content = evidence_id(state), evidence.model_dump_json(indent=2) + "\n"
    path = f"01_investigacion/{key}.json"
    candidate.artifacts[key] = ArtifactRecord(
        path=path,
        sha256=digest(content.encode()),
        kind="document_evidence",
        producer="coordinador_investigacion",
        status="produced",
    )
    return store.save(candidate, state.revision, generated_files={path: content})


def evidence_artifact_ids(state):
    ref = load_evidence(state)
    if not ref:
        return []
    evidence = DocumentEvidence.model_validate_json(ref.content)
    paths = {f.path for s in evidence.sources for f in s.files}
    paths.update(
        f.path.rsplit("/", 1)[0] + "/snapshot.json" for s in evidence.sources for f in s.files
    )
    return [ref.artifact_id] + [k for k, a in state.artifacts.items() if a.path in paths]


def original_for(state, url):
    ref = load_evidence(state)
    if not ref:
        return None
    manifest = DocumentEvidence.model_validate_json(ref.content)
    for source in manifest.sources:
        if source.url == url:
            original = next(f for f in source.files if f.kind == "original")
            return read_verified(state.root, original), source.mime_type
    raise ValueError("SOURCE_NOT_IN_SNAPSHOT")
