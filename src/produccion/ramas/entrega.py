"""Entrega de la rama: `READY_FOR_EDIT/short_NN/` con video, portada, guion y post.

Se arma en un temporal y se publica por renombrado. Repetir sin cambios no hace nada;
una entrega distinta e íntegra pasa a `entregas/vNNN/` y una modificada por fuera
detiene sin sobrescribir.
"""

import hashlib
import json
import os
import tempfile
from pathlib import Path

from produccion.ramas.consumo import BranchBlocked
from produccion.ramas.estado import BranchArtifact
from produccion.ramas.guion_entrega import post_text
from produccion.ramas.locucion import current_shorts
from produccion.storage.files import atomic_write, sync_directory

FOLDER, ARCHIVE, INVENTORY = "READY_FOR_EDIT", "entregas", "inventario.json"
KEY = "entrega"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def package(store, state, assembly, covers):
    """Bytes de cada archivo de la entrega; el post lleva el link solo aquí."""
    shorts_id, shorts = current_shorts(store, state)
    if {assembly["shorts_id"], covers["shorts_id"]} != {shorts_id}:
        raise BranchBlocked("STALE_INPUT", "Armado o portadas no corresponden a los shorts.")
    files = {}
    for n, short in enumerate(shorts.shorts, 1):
        name = f"short_{n:02d}"
        post = post_text(short, state.profile.fixed_hashtags, state.youtube_url)
        files[f"{name}/short.mp4"] = store.read(state, f"{name}_video")
        files[f"{name}/portada.jpg"] = store.read(state, f"{name}_cover")
        files[f"{name}/guion.txt"] = store.read(state, f"{name}_guion")
        files[f"{name}/post.txt"] = post.encode()
    inventory = {
        "platform_id": state.platform_id,
        "shorts_id": shorts_id,
        "youtube_url": state.youtube_url,
        "shorts": [
            {
                "short": f"short_{n:02d}",
                "duration_seconds": item["duration_seconds"],
                "warning": item["warning"],
            }
            for n, item in enumerate(assembly["shorts"], 1)
        ],
        "files": {path: digest(data) for path, data in files.items()},
    }
    return files, inventory


def intact(store, state, folder):
    """La carpeta publicada coincide byte por byte con su inventario registrado."""
    if KEY not in state.artifacts or folder.is_symlink():
        return None
    try:
        registered = json.loads(store.read(state, KEY))
    except (OSError, ValueError):
        return None
    found = {str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file() or p.is_symlink()}
    if found != {*registered["files"], INVENTORY}:
        return None
    for path, sha in registered["files"].items():
        if (folder / path).is_symlink() or digest((folder / path).read_bytes()) != sha:
            return None
    return registered


def archive(root, folder):
    """La entrega anterior se conserva completa en `entregas/vNNN/`."""
    versions = root / ARCHIVE
    versions.mkdir(exist_ok=True)
    target = versions / f"v{len(list(versions.iterdir())) + 1:03d}"
    if target.exists():
        raise BranchBlocked("DELIVERY_MODIFIED", f"{target} ya existe; se conserva intacto.")
    os.replace(folder, target)
    sync_directory(versions)


def deliver(store, state, assembly, covers):
    """Devuelve (inventario, estado) con la entrega vigente publicada."""
    files, inventory = package(store, state, assembly, covers)
    root = store.root(state)
    final = root / FOLDER
    if final.exists():
        registered = intact(store, state, final)
        if registered is None:
            raise BranchBlocked(
                "DELIVERY_MODIFIED", f"{final} cambió por fuera; se conserva intacto."
            )
        if registered == inventory:
            return inventory, state
        archive(root, final)
    data = json.dumps(inventory, ensure_ascii=False, indent=2).encode() + b"\n"
    with tempfile.TemporaryDirectory(dir=root, prefix=f".{FOLDER}.") as temporary:
        staged = Path(temporary) / FOLDER
        for path, content in {**files, INVENTORY: data}.items():
            (staged / path).parent.mkdir(parents=True, exist_ok=True)
            atomic_write(staged / path, content)
        os.replace(staged, final)
    sync_directory(root)
    relative = f"{FOLDER}/{INVENTORY}"
    state.artifacts[KEY] = BranchArtifact(
        path=relative, kind="delivery_inventory", sha256=digest(data)
    )
    return inventory, store.save(state)
