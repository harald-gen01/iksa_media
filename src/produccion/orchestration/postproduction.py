"""Coordinador de Postproducción: encargar el armado y verificar cada video."""

from produccion.domain.layout import contained_path
from produccion.orchestration.video_assembly import VideoAssembler
from produccion.orchestration.video_music import mix_music, track_path


def _verify(projects, state, manifest):
    path = contained_path(state.root, manifest.output_path)
    if not path.is_file() or projects.file_digest(path) != manifest.output_sha256:
        raise ValueError("El video entregado no coincide con su manifiesto.")
    return manifest


def commission_base(projects, renderer, root):
    """Encarga a Video Assembler el video sin música; devuelve (estado, manifiesto)."""
    state, manifest = VideoAssembler(projects, renderer).assemble(root)
    return state, _verify(projects, state, manifest)


def commission_mix(projects, renderer, root):
    """Encarga la mezcla de las pistas presentes; (estado, None) si no hay ninguna."""
    state, manifest = mix_music(projects, renderer, root)
    return state, manifest and _verify(projects, state, manifest)


def unmixed_tracks(state, base):
    """Escenas con pista colocada, para avisar cuando no se pidió mezclarlas."""
    return [
        scene.scene_id
        for scene in base.scenes
        if contained_path(state.root, track_path(scene)).is_file()
    ]
