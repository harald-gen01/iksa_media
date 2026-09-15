"""Audio comercial completo, informe técnico vigente y unión de los mismos cortes."""

import math

from produccion.domain.audio import AudioManifest
from produccion.domain.audio_join import AudioJoinManifest
from produccion.domain.fingerprints import fingerprint
from produccion.domain.production_keys import audio_artifact_id
from produccion.storage.authorization import artifact_document
from produccion.storage.consumption_documents import load_ledger
from produccion.storage.execution_profiles import load_profile


def check_commercial_audio(state):
    manifest = AudioManifest.model_validate(artifact_document(state, state.active_audio_id))
    simulated = (
        artifact_document(state, state.active_promotion_id).get("execution", "simulated")
        == "simulated"
    )
    if (manifest.batch.backend == "simulated") != simulated:
        raise ValueError("El audio mezcla simulación y ejecución real.")
    if not simulated:
        profile = load_profile(state)
        if (
            not profile
            or not manifest.batch.voice
            or manifest.batch.voice.model_id != profile.roles["audio_producer"].model
        ):
            raise ValueError("El audio no corresponde al perfil de ejecución.")
        for item in manifest.batch.items:
            if not any(
                a.status == "received"
                and a.provider == "elevenlabs"
                and a.resource == "elevenlabs_characters"
                and a.work_key == manifest.batch.item_key(item)
                and a.receipt_id == audio_artifact_id(state.script_version, item.cut_id)
                for a in load_ledger(state).attempts
            ):
                raise ValueError("Un corte carece de consumo recibido y autorizado.")
    cuts = artifact_document(state, state.active_cuts_id)
    if (
        manifest.batch.cuts_id != state.active_cuts_id
        or manifest.batch.cuts_sha256 != state.artifacts[state.active_cuts_id].sha256
    ):
        raise ValueError("El lote no está ligado a los cortes vigentes.")
    if [i.text for i in manifest.batch.items] != [c["text"] for c in cuts["cuts"]]:
        raise ValueError("El texto del lote difiere de los cortes.")
    if any(r.status != "complete" for r in manifest.records.values()):
        raise ValueError("Todos los cortes de audio deben estar completos.")
    report = artifact_document(state, state.active_audio_quality_id)
    quality_ref = state.artifacts[state.active_audio_quality_id]
    if (quality_ref.kind, quality_ref.producer) != ("audio_quality", "production_validator"):
        raise ValueError("El informe técnico no pertenece a Control.")
    if (report["audio_manifest_id"], report["script_id"], report["passed"]) != (
        state.active_audio_id,
        state.active_script_id,
        True,
    ) or set(report["results"]) != set(state.cut_ids):
        raise ValueError("Falta un informe técnico aprobatorio de todos los cortes vigentes.")
    paths, hashes, duration = [], [], 0
    for item in manifest.batch.items:
        ref = state.artifacts[audio_artifact_id(state.script_version, item.cut_id)]
        result = report["results"][item.cut_id]
        if not result["passed"] or (result["sha256"], result["text_sha256"]) != (
            ref.sha256,
            item.text_sha256,
        ):
            raise ValueError("El informe técnico no corresponde al audio/texto vigente.")
        seconds = result["duration_seconds"]
        if not math.isfinite(seconds) or not 0 < seconds < 300:
            raise ValueError("La duración técnica del corte es inválida.")
        duration += seconds
        paths.append(ref.path)
        hashes.append(ref.sha256)
    signature = fingerprint({"audio": state.active_audio_id, "sources": paths, "hashes": hashes})
    for key, ref in reversed(list(state.artifacts.items())):
        if ref.kind != "audio_join_manifest":
            continue
        joined = AudioJoinManifest.model_validate(artifact_document(state, key))
        if joined.audio_manifest_id != state.active_audio_id:
            continue
        if (joined.source_files, joined.source_sha256, joined.input_sha256) != (
            paths,
            hashes,
            signature,
        ):
            raise ValueError("La unión no conserva el orden y hashes del lote.")
        if abs(joined.duration_seconds - duration) > max(0.5, 0.1 * len(paths)):
            raise ValueError("La duración unida no corresponde a los cortes verificados.")
        output = next((k for k, r in state.artifacts.items() if r.path == joined.output_path), None)
        if not output or state.artifacts[output].sha256 != joined.output_sha256:
            raise ValueError("La narración continua no coincide con su manifiesto.")
        return [state.active_audio_quality_id, key, output]
    raise ValueError("Falta la unión de audio del lote vigente.")
