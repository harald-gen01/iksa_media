"""Piezas del conductor: voz e imagen del intro y del outro vigentes, ya entregado el video.

Una pieza con recibo vigente y archivo intacto nunca se vuelve a pedir. Nada de esto
cambia el paquete `READY_FOR_EDIT`; el armado de apertura y cierre las usa después.
"""

from produccion.domain.hito7 import HostOutput
from produccion.domain.host_pieces import FOLDER, VOICE_AGENT, VOICE_KIND, HostVoiceReceipt
from produccion.domain.layout import contained_path
from produccion.integrations.audio_quality import AudioInspector
from produccion.orchestration.consumption_budget import reserve
from produccion.orchestration.host_image import host_image
from produccion.orchestration.host_ledger import charge, failed, latest, record, take_keys
from produccion.storage.authorization import artifact_document
from produccion.storage.files import atomic_write, file_lock


def _simulated(state):
    return bool(state.automation) and state.automation.execution != "real"


def host_voice(projects, voice, inspector, state, segment, host_id):
    """(estado, recibo) de la voz; un audio fuera del control técnico se vuelve a pedir."""
    match = dict(
        segment_id=segment.segment_id,
        host_segments_id=host_id,
        text=segment.spoken_text,
        model=voice.model,
        voice=voice.voice.model_dump(mode="json"),
    )
    done = latest(projects, state, VOICE_KIND, HostVoiceReceipt, **match)
    if done is not None:
        return state, done
    path = f"{FOLDER}/{segment.segment_id}.mp3"
    target = contained_path(state.root, path)
    while True:
        work, resource = take_keys(state, VOICE_AGENT, segment.segment_id, host_id, match)
        state, attempt = reserve(
            projects,
            state,
            work_key=work,
            resource_key=resource,
            agent_id=VOICE_AGENT,
            provider=voice.name,
            resource="elevenlabs_characters",
            quantity=len(segment.spoken_text),
        )
        try:
            data = voice.synthesize(segment.spoken_text)
        except Exception as error:
            state = failed(projects, state, attempt, error)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(target, data)
        report = inspector.inspect(target, segment.spoken_text, simulated=_simulated(state))
        if not report["passed"]:
            target.unlink()
            issues = ", ".join(report["issues"])
            state = charge(
                projects,
                state,
                attempt,
                VOICE_AGENT,
                f"El audio no pasó el control técnico: {issues}.",
            )
            continue
        receipt = HostVoiceReceipt(
            **match,
            path=path,
            sha256=projects.file_digest(target),
            duration_seconds=report["duration_seconds"],
            inspection=report,
            attempt_id=attempt.attempt_id,
        )
        key = f"conductor_voz_{segment.segment_id}_{receipt.sha256[:16]}"
        state = record(
            projects,
            state,
            attempt,
            key,
            VOICE_KIND,
            VOICE_AGENT,
            receipt.model_dump_json(indent=2),
        )
        return state, receipt


def commission_host_pieces(projects, voice, images, reviewer, root, inspector=None):
    """Devuelve (estado, {segmento: (recibo de voz, recibo de imagen aprobada)})."""
    inspector = inspector or AudioInspector()
    with file_lock(contained_path(root, ".execution.lock")):
        state = projects.load(root)
        host_id = state.active_host_segments_id
        if not host_id:
            raise ValueError("Las piezas del conductor requieren su intro y outro vigentes.")
        host = HostOutput.model_validate(artifact_document(state, host_id)["output"])
        pieces = {}
        for segment in (host.intro, host.outro):
            state, sound = host_voice(projects, voice, inspector, state, segment, host_id)
            state, picture = host_image(projects, images, reviewer, state, segment, host_id)
            pieces[segment.segment_id] = (sound, picture)
        return state, pieces
