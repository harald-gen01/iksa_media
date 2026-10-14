"""Biblioteca de audio propia: cada pista generada se conserva con su metadata."""

import json
from pathlib import Path

from produccion.config import system_root
from produccion.domain.layout import contained_path
from produccion.domain.models import utc_now
from produccion.domain.music_generation import RECEIPT_KIND
from produccion.storage.authorization import artifact_document
from produccion.storage.files import atomic_write

TRACKS = "pistas"


def library_root(path):
    """La biblioteca vive fuera del repositorio del motor; se crea al primer uso."""
    root = Path(path).expanduser().resolve()
    if root == system_root() or system_root() in root.parents:
        raise ValueError("La biblioteca de audio no puede vivir dentro del repositorio del motor.")
    return root


def metadata(state, receipt):
    return {
        "sha256": receipt["sha256"],
        "file": f"{receipt['sha256']}.mp3",
        "origin": "generada",
        "model": receipt["model"],
        "prompt": receipt["prompt"],
        "duration_seconds": receipt["duration_seconds"],
        "scene_seconds": receipt["scene_seconds"],
        "request": receipt["request"],
        "project_id": str(state.project_id),
        "project_title": state.title,
        "scene_id": receipt["scene_id"],
        "guide_id": receipt["guide_id"],
        "added_at": utc_now().isoformat(),
    }


def sync_library(projects, state, library):
    """Copia a la biblioteca las pistas con recibo que sigan intactas; es repetible.

    Devuelve los hashes añadidos. Una pista que el usuario sustituyó o borró no se copia.
    """
    folder = library_root(library) / TRACKS
    folder.mkdir(parents=True, exist_ok=True)
    added = []
    for key, ref in state.artifacts.items():
        if ref.kind != RECEIPT_KIND:
            continue
        receipt = artifact_document(state, key)
        source = contained_path(state.root, receipt["path"])
        audio, sidecar = folder / f"{receipt['sha256']}.mp3", folder / f"{receipt['sha256']}.json"
        if sidecar.exists() or not source.is_file():
            continue
        if projects.file_digest(source) != receipt["sha256"]:
            continue
        # La metadata se escribe al final: su presencia indica una entrada completa.
        atomic_write(audio, source.read_bytes())
        text = json.dumps(metadata(state, receipt), ensure_ascii=False, indent=2) + "\n"
        atomic_write(sidecar, text.encode())
        added.append(receipt["sha256"])
    return added
