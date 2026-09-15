"""Documentos económicos inmutables publicados con el journal del proyecto."""

from produccion.domain.consumption import ConsumptionLedger, ConsumptionPolicy
from produccion.domain.fingerprints import content_hash
from produccion.domain.models import ArtifactRecord
from produccion.storage.authorization import artifact_document


def load_policy(state, files=None):
    if not state.consumption_policy_id:
        return None
    return read_document(state, state.consumption_policy_id, ConsumptionPolicy, files)


def load_ledger(state, files=None):
    if not state.consumption_ledger_id:
        return ConsumptionLedger(project_id=state.project_id)
    return read_document(state, state.consumption_ledger_id, ConsumptionLedger, files)


def read_document(state, key, model, files=None):
    value = model.model_validate(artifact_document(state, key, files))
    ref = state.artifacts[key]
    kind = "consumption_policy" if model is ConsumptionPolicy else "consumption_ledger"
    if ref.kind != kind:
        raise ValueError("Tipo de documento económico incompatible.")
    if value.project_id != state.project_id or value.version != ref.version:
        raise ValueError("Documento de consumo ajeno al proyecto o versión.")
    if ref.status != "approved" or ref.producer != "orchestrator_general":
        raise ValueError("Documento de consumo sin registro inmutable.")
    return value


def stage_document(state, key, value, kind, files):
    content = value.model_dump_json(indent=2) + "\n"
    path = f"10_manifiestos/{key}.json"
    state.artifacts[key] = ArtifactRecord(
        path=path,
        kind=kind,
        version=value.version,
        status="approved",
        sha256=content_hash(content),
        producer="orchestrator_general",
    )
    files[path] = content


def save_ledger(store, state, ledger, files=None):
    files = dict(files or {})
    candidate = state.model_copy(deep=True)
    ledger = ledger.model_copy(deep=True)
    ledger.previous_id = state.consumption_ledger_id
    ledger.version += 1
    key = f"consumo_v{ledger.version:06d}"
    stage_document(candidate, key, ledger, "consumption_ledger", files)
    candidate.consumption_ledger_id = key
    return store.save(candidate, state.revision, generated_files=files)
