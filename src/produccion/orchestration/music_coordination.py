"""Coordinador Musical: repartir las escenas sin pista y verificar cada entrega."""

from produccion.domain.automation import AutomationFailure
from produccion.domain.layout import contained_path
from produccion.domain.music_generation import MusicReceipt, scene_request
from produccion.domain.video_assembly import AssemblyManifest
from produccion.orchestration.music_generation import produce_track
from produccion.orchestration.music_library import sync_library
from produccion.orchestration.video_assembly import latest_manifest
from produccion.orchestration.video_music import track_path
from produccion.storage.authorization import artifact_document
from produccion.storage.files import file_lock


def _has_track(state, scene):
    return contained_path(state.root, track_path(scene)).is_file()


def _verified(projects, state, receipt):
    """La entrega cuenta solo si el archivo existe y coincide con su recibo."""
    path = contained_path(state.root, receipt.path)
    return (
        path.is_file()
        and projects.file_digest(path) == receipt.sha256
        and receipt.duration_seconds > 0
    )


def commission_tracks(projects, generator, renderer, root, library=None):
    """Encarga a Music Track Producer las escenas sin pista.

    Devuelve (estado, recibos nuevos, {escena: motivo}, hashes añadidos a la biblioteca).
    Nunca sustituye una pista existente ni detiene el video por falta de música.
    """
    with file_lock(contained_path(root, ".execution.lock")):
        state = projects.load(root)
        _, document = latest_manifest(state)
        if document is None or not state.active_music_id:
            raise ValueError("Generar música requiere el video base y la guía musical.")
        scenes = AssemblyManifest.model_validate(document).scenes
        guide_id = state.active_music_id
        guides = artifact_document(state, guide_id)["output"]["scenes"]
        receipts, missing = [], {}
        for scene, guide in zip(scenes, guides, strict=True):
            if _has_track(state, scene):
                continue
            # Una solicitud fuera del esquema no se manda ni gasta: se reporta el campo.
            request, invalid = scene_request(guide, scene.end_seconds - scene.start_seconds)
            if invalid:
                missing[scene.scene_id] = invalid
                continue
            try:
                state, outcome = produce_track(
                    projects, generator, renderer, state, scene, request, guide_id
                )
            except AutomationFailure as failure:
                # Sin cuota o con una reserva incierta no se encarga ninguna escena más.
                pending = [s for s in scenes[scene.number - 1 :] if not _has_track(state, s)]
                missing.update({s.scene_id: failure.block.code for s in pending})
                break
            if not isinstance(outcome, MusicReceipt):
                missing[scene.scene_id] = outcome
            elif _verified(projects, state, outcome):
                receipts.append(outcome)
            else:
                missing[scene.scene_id] = "ENTREGA_NO_VERIFICADA"
        added = sync_library(projects, state, library) if library is not None else []
        return state, receipts, missing, added
