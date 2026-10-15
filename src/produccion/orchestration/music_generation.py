"""Music Track Producer: generar la pista de una escena y dejar su recibo."""

from produccion.domain.fingerprints import fingerprint
from produccion.domain.layout import contained_path
from produccion.domain.music_generation import AGENT, RECEIPT_KIND, MusicReceipt
from produccion.orchestration.consumption_budget import reserve, settle, stop_on_limit
from produccion.orchestration.known_failures import diagnostic_of, known_failure
from produccion.orchestration.video_music import track_path
from produccion.storage.consumption_documents import load_ledger
from produccion.storage.files import atomic_write
from produccion.storage.production_files import add_text


def _keys(state, scene, prompt, model):
    """Cada toma de una escena es un trabajo distinto del mismo recurso."""
    resource = fingerprint({"agent": AGENT, "scene": scene.scene_id})
    takes = sum(
        a.resource_key == resource and a.status in ("received", "consumed")
        for a in load_ledger(state).attempts
    )
    work = fingerprint({"scene": scene.scene_id, "prompt": prompt, "model": model, "take": takes})
    return work, resource


def _measure(renderer, path):
    try:
        return renderer.media.duration(path)
    except Exception:
        # El proveedor respondió, pero lo recibido no es un audio utilizable.
        invalid = ValueError("La pista recibida no es un audio válido.")
        invalid.diagnostic = "lyria_audio_no_reproducible"
        raise invalid from None


def produce_track(projects, generator, renderer, state, scene, request, guide_id):
    """Devuelve (estado, recibo) o (estado, código de la falla); reserva antes de pedir.

    `request` llega validada por el Coordinador Musical; se manda tal cual su plantilla.
    """
    prompt = request.prompt()
    work, resource = _keys(state, scene, prompt, generator.model)
    state, attempt = reserve(
        projects, state, work_key=work, resource_key=resource, agent_id=AGENT,
        provider=generator.name, resource="music_tracks", quantity=1,
    )
    target = contained_path(state.root, track_path(scene))
    try:
        atomic_write(target, generator.generate(prompt))
        duration = _measure(renderer, target)
    except Exception as error:
        target.unlink(missing_ok=True)
        # Un 429 detiene el encargo: las escenas restantes esperan a que se revise la cuenta.
        stop_on_limit(projects, state, attempt, error)
        reason = known_failure(error)
        # Sin respuesta cierta la reserva queda incierta y exige conciliación explícita.
        state = settle(
            projects, state, attempt.attempt_id, "consumed" if reason else "uncertain",
            actor=AGENT if reason else None, reason=reason,
        )
        return state, diagnostic_of(error)
    receipt = MusicReceipt(
        scene_id=scene.scene_id, guide_id=guide_id, model=generator.model, prompt=prompt,
        scene_seconds=scene.end_seconds - scene.start_seconds, duration_seconds=duration,
        path=track_path(scene), sha256=projects.file_digest(target),
        attempt_id=attempt.attempt_id, request=request,
    )
    key = f"pista_{scene.scene_id}_{receipt.sha256[:16]}"
    candidate, files = state.model_copy(deep=True), {}
    add_text(candidate, files, key, f"10_manifiestos/{key}.json", RECEIPT_KIND, AGENT,
             receipt.model_dump_json(indent=2) + "\n")
    state = settle(projects, candidate, attempt.attempt_id, "received", receipt_id=key,
                   files=files)
    return state, receipt
