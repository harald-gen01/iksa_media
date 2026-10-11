"""Retirar de 06_visuales el archivo que un visual dejó atrás al cambiar de nombre."""

import os

from produccion.domain.layout import contained_path

ARCHIVE = "06_visuales/anteriores"


def superseded_paths(state, manifest):
    """Rutas anteriores de visuales renombrados que ningún recurso vigente usa."""
    current = {resource.target_path for resource in manifest.resources}
    paths = []
    for resource in manifest.resources:
        previous = state.artifacts.get(resource.visual_id)
        if previous and previous.kind == "visual_asset" and previous.path not in current:
            paths.append(previous.path)
    return paths


def archive(root, paths):
    """Mueve cada archivo a la carpeta de anteriores; nunca borra ni sobrescribe."""
    moved = []
    for relative in paths:
        source = contained_path(root, relative)
        if not source.is_file():
            continue
        folder = contained_path(root, ARCHIVE)
        folder.mkdir(exist_ok=True)
        target = folder / source.name
        number = 1
        while target.exists():
            number += 1
            target = folder / f"{source.stem}_{number}{source.suffix}"
        os.replace(source, target)
        moved.append(str(target.relative_to(root)))
    return moved
