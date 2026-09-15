"""Comprobaciones cruzadas del paquete de producción; no corrigen artefactos."""

import json

from produccion.domain.audio import AudioManifest
from produccion.domain.claims import ClaimAudit
from produccion.domain.cuts import CutManifest
from produccion.domain.delivery import ProductionIssue
from produccion.domain.hito7 import HostOutput, MetadataOutput, MusicOutput, PackagingOutput
from produccion.domain.layout import contained_path
from produccion.domain.production_keys import audio_artifact_id, cut_artifact_id
from produccion.domain.visual import VisualPlan
from produccion.domain.visual_assets import VisualAssets
from produccion.orchestration.active_resources import active_resource_ids
from produccion.orchestration.visual_checks import validate_visual_assets

ACTIVE = {
    "active_brief_id": "research_producer",
    "active_script_id": "writer",
    "active_claim_audit_id": "claim_auditor",
    "active_cuts_id": "script_cutter",
    "active_audio_id": "audio_producer",
    "active_visual_plan_id": "visual_producer",
    "active_visual_assets_id": "visual_asset_producer",
    "active_host_segments_id": "host_segments_writer",
    "active_music_id": "music_producer",
    "active_packaging_id": "packaging_producer",
    "active_metadata_id": "metadata_producer",
}


def issue(problem, artifact_id, agent, acceptance, *, blocker=False):
    return ProductionIssue(
        severity="blocker" if blocker else "error",
        problem=problem,
        artifact_id=artifact_id,
        responsible_agent=agent,
        acceptance=acceptance,
    )


def document(state, key, model, *, envelope=False):
    artifact = state.artifacts[key]
    data = json.loads(contained_path(state.root, artifact.path).read_text(encoding="utf-8"))
    return model.model_validate(data["output"] if envelope else data)


def required_ids(state):
    problems, ids = [], []
    for field, agent in ACTIVE.items():
        key = getattr(state, field)
        if not key or key not in state.artifacts:
            problems.append(
                issue(
                    f"Falta salida canónica: {field}.",
                    field,
                    agent,
                    "Generar y registrar la salida vigente del departamento.",
                )
            )
        else:
            ids.append(key)
            display = key + "_lectura"
            if display in state.artifacts:
                ids.append(display)
    approved = f"guion_aprobado_v{state.script_version:03d}"
    if approved not in state.artifacts:
        problems.append(
            issue("Falta el TXT del guion aprobado.", approved, "writer", "Restaurar el TXT.")
        )
    else:
        ids.append(approved)
    ids.extend(
        key
        for cut_id in state.cut_ids
        if (key := cut_artifact_id(state.script_version, cut_id)) in state.artifacts
    )
    produced = [
        key
        for key in active_resource_ids(state)
        if state.artifacts[key].status != "pending"
    ]
    ids.extend(produced)
    for key in produced:
        artifact = state.artifacts[key]
        if artifact.kind not in {"host_video", "music_track", "youtube_thumbnail"}:
            continue
        if state.workflow_mode == "comercial_automatico" and artifact.kind == "youtube_thumbnail":
            continue  # La compuerta comercial comprueba el recibo binario y Gemini.
        receipt = f"recibo_{key}"
        if receipt in state.artifacts:
            ids.append(receipt)
        else:
            problems.append(
                issue(
                    "Falta recibo de procedencia para un aporte externo.",
                    key,
                    artifact.producer,
                    "Registrar origen, hash y atribución aplicable.",
                    blocker=True,
                )
            )
    return list(dict.fromkeys(ids)), problems


def contract_issues(state):
    problems = []
    try:
        cuts = document(state, state.active_cuts_id, CutManifest)
        claims = document(state, state.active_claim_audit_id, ClaimAudit, envelope=True)
        audio = document(state, state.active_audio_id, AudioManifest)
        plan = document(state, state.active_visual_plan_id, VisualPlan, envelope=True)
        assets = document(state, state.active_visual_assets_id, VisualAssets)
        host = document(state, state.active_host_segments_id, HostOutput, envelope=True)
        music = document(state, state.active_music_id, MusicOutput, envelope=True)
        document(state, state.active_packaging_id, PackagingOutput, envelope=True)
        document(state, state.active_metadata_id, MetadataOutput, envelope=True)
        cut_ids = [cut.cut_id for cut in cuts.cuts]
        if claims.overall_verdict != "APROBADO":
            raise ValueError("el mapa de afirmaciones no está aprobado")
        if cut_ids != state.cut_ids:
            raise ValueError("los cortes vigentes no coinciden con project.json")
        if [item.cut_id for item in audio.batch.items] != cut_ids:
            raise ValueError("el audio no corresponde al manifiesto de cortes")
        for cut_id, record in audio.records.items():
            artifact = state.artifacts.get(audio_artifact_id(state.script_version, cut_id))
            if artifact is None or (record.status == "complete") != (
                artifact.status == "produced"
            ):
                raise ValueError(f"estado de audio inconsistente: {cut_id}")
            if record.status == "complete" and record.sha256 != artifact.sha256:
                raise ValueError(f"hash de audio inconsistente: {cut_id}")
        if plan.coverage(cut_ids) != state.visual_coverage:
            raise ValueError("la cobertura visual registrada difiere del plan")
        validate_visual_assets(state, plan, assets)
        linked = [cut for segment in host.camera_segments for cut in segment.linked_cut_ids]
        if any(cut not in cut_ids for cut in linked):
            raise ValueError("un segmento a cámara referencia un corte desconocido")
        if [cut for scene in music.scenes for cut in scene.cut_ids] != cut_ids:
            raise ValueError("la guía musical no cubre los cortes exactamente una vez")
    except (KeyError, OSError, ValueError, TypeError) as error:
        problems.append(
            issue(
                f"Contratos de producción inconsistentes: {error}.",
                "produccion",
                "orchestrator_general",
                "Restaurar manifiestos vigentes que coincidan entre sí.",
                blocker=True,
            )
        )
    return problems
