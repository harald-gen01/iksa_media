"""Música elegida para cada video: se recuerda en el proyecto y sobrevive al reanudar."""

from typing import get_args

from produccion.domain.layout import contained_path
from produccion.domain.models import MusicMode
from produccion.storage.files import file_lock

MODES = get_args(MusicMode)


def music_choice(projects, root, explicit, default):
    """Modo de música del video, en este orden: el que se pide ahora, el guardado en el
    proyecto o la configuración local. El que se pide ahora queda guardado."""
    if explicit is not None and explicit not in MODES:
        raise ValueError("La música debe ser «ninguna», «propia» o «lyria».")
    state = projects.load(root)
    if explicit is None:
        return state.music_mode or default
    if state.music_mode != explicit:
        with file_lock(contained_path(state.root, ".execution.lock")):
            state = projects.load(root)
            candidate = state.model_copy(deep=True)
            candidate.music_mode = explicit
            projects.save(candidate, state.revision)
    return explicit
