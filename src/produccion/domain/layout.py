from pathlib import Path, PurePosixPath

DIRECTORIES = (
    "idea",
    "01_investigacion",
    "01_investigacion/fuentes",
    "01_investigacion/aportes",
    "02_guion",
    "02_guion/versiones",
    "02_guion/aprobado",
    "03_cortes",
    "04_audio",
    "05_plan_visual",
    "06_visuales",
    "07_musica",
    "08_conductor",
    "08_conductor/intro",
    "08_conductor/tomas_a_camara",
    "08_conductor/outro",
    "09_empaque_youtube",
    "10_manifiestos",
    "READY_FOR_EDIT",
    "video_final",
)


def absolute_root(path: Path) -> Path:
    if not path.is_absolute():
        raise ValueError("La ruta debe ser absoluta y elegida por el usuario.")
    return path.resolve()


def relative_path(value: str) -> str:
    path = PurePosixPath(value)
    if not value or path.is_absolute() or ".." in path.parts or "\\" in value:
        raise ValueError("Se requiere una ruta relativa dentro del proyecto.")
    if str(path) != value or value == ".":
        raise ValueError("La ruta debe estar normalizada.")
    return value


def contained_path(root: Path, relative: str) -> Path:
    relative_path(relative)
    target = root / relative
    # Rechazar enlaces incluso internos: las rutas registradas deben ser inequívocas.
    current = root
    for part in PurePosixPath(relative).parts:
        current /= part
        if current.is_symlink():
            raise ValueError(f"Enlace simbólico no permitido: {relative}")
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError("La ruta sale del proyecto.")
    return target
