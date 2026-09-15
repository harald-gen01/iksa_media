"""Describir y autorizar intentos concretos; nunca sintetiza voz."""

from produccion.domain.audio import ConsumptionApproval
from produccion.domain.fingerprints import fingerprint
from produccion.domain.layout import contained_path
from produccion.domain.production_keys import audio_artifact_id


class AudioConsumption:
    def __init__(self, records, attempts, inputs):
        self.records = records
        self.attempts = attempts
        self.inputs = inputs

    def view(self, state, synth, retry_cuts=(), *, automatic=False):
        manifest = self.records.load(state)
        if manifest.batch != self.inputs.batch(state, synth):
            raise ValueError("La configuración no corresponde al lote preparado.")
        preflight = synth.preflight(manifest.batch)
        preflight.pending_files = []
        preflight.pending_characters = 0
        eligible = {}
        for item in manifest.batch.items:
            record = manifest.records[item.cut_id]
            attempt = self.attempts.load(state, manifest, item)
            if record.status == "complete":
                preflight.complete_cuts.append(item.cut_id)
                continue
            rejected = automatic and record.status == "rejected"
            if attempt and attempt.status == "result_ready" and not rejected:
                self.attempts.response(state, manifest, item, attempt)
                preflight.recoverable_cuts.append(item.cut_id)
                continue
            path = contained_path(state.root, item.path)
            prior = state.artifacts[audio_artifact_id(state.script_version, item.cut_id)]
            known_copy = (
                automatic
                and record.sha256
                and prior.sha256 == record.sha256
                and path.is_file()
                and self.records.projects.file_digest(path) == record.sha256
            )
            if path.exists() and not (rejected or known_copy):
                raise ValueError(
                    f"Destino sin resultado registrado: {item.path}; no se sobrescribe."
                )
            preflight.pending_files.append(item.path)
            preflight.pending_characters += len(item.text)
            if record.attempts and not rejected:
                preflight.unknown_cuts.append(item.cut_id)
                if item.cut_id not in retry_cuts:
                    continue
            eligible[manifest.batch.item_key(item)] = record.attempts + 1
            preflight.call_files.append(item.path)
            preflight.call_characters += len(item.text)
        if set(retry_cuts) - set(preflight.unknown_cuts):
            raise ValueError("--reintentar-corte solo admite cortes con resultado incierto.")
        preflight.authorized = synth.name == "simulated" or all(
            any(a.attempts.get(key) == number for a in manifest.approvals)
            for key, number in eligible.items()
        )
        if automatic and state.workflow_mode == "comercial_automatico":
            if synth.name != "simulated":
                from produccion.orchestration.consumption_budget import require_policy

                require_policy(state, synth.name)
            preflight.authorized = True
        return manifest, preflight, eligible

    def authorize(self, state, synth, revision, reviewed_hash, actor, retry_cuts=()):
        manifest, preflight, eligible = self.view(state, synth, retry_cuts)
        if state.revision != revision or fingerprint(preflight) != reviewed_hash:
            raise ValueError("El lote o la revisión cambió durante la aprobación.")
        if preflight.blockers or not eligible:
            raise ValueError("No hay un lote configurado disponible para autorizar.")
        if preflight.authorized:
            return state
        manifest.approvals.append(
            ConsumptionApproval(
                batch_sha256=fingerprint(manifest.batch),
                attempts=eligible,
                characters=preflight.call_characters,
                approved_by=actor,
            )
        )
        return self.records.save(state, manifest)
