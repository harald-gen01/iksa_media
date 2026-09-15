"""Construcción recuperable y publicación atómica de READY_FOR_EDIT."""

import os
from pathlib import Path

from produccion.domain.delivery import DeliveryManifest, PackageEntry
from produccion.domain.layout import contained_path
from produccion.storage.delivery_guide import editing_guide
from produccion.storage.files import atomic_write, sync_directory
from produccion.storage.project_store import ProjectStore

GUIDE = """# Montaje en iMovie

1. Importa los cortes de audio en orden desde `04_audio/`.
2. Usa `05_plan_visual/` para cubrir cada corte y consulta `06_visuales/`.
3. Añade únicamente las tomas disponibles de `08_conductor/`.
4. Elige la música con `07_musica/`; mantenla por debajo de la narración.
5. Revisa `09_empaque_youtube/` al exportar y publicar manualmente.
6. Consulta `inventario.json`: los pendientes son explícitos y no se inventaron.

La edición, la selección final de música y la publicación siguen bajo control humano.
"""


def entries(state, validation):
    result = []
    ids = [*validation.checked_artifact_ids, state.active_validation_id]
    for key in dict.fromkeys(ids):
        artifact = state.artifacts[key]
        source = contained_path(state.root, artifact.path)
        if artifact.status == "pending" or not source.is_file():
            raise ValueError(f"No se puede empaquetar un artefacto ausente: {key}.")
        sha = ProjectStore.file_digest(source)
        if sha != artifact.sha256:
            raise ValueError(f"Artefacto modificado antes de empaquetar: {key}.")
        result.append(
            PackageEntry(
                artifact_id=key,
                source_path=artifact.path,
                package_path=artifact.path,
                kind=artifact.kind,
                sha256=sha,
                bytes=source.stat().st_size,
            )
        )
    return result


def expected_files(manifest):
    files = {entry.package_path: entry.sha256 for entry in manifest.files}
    inventory = manifest.model_dump_json(indent=2) + "\n"
    from produccion.storage.project_store import digest

    files["inventario.json"] = digest(inventory.encode())
    files["INSTRUCCIONES_IMOVIE.md"] = digest(manifest.editing_guide.encode())
    return files, inventory


def verify_directory(path: Path, expected):
    if not path.is_dir() or path.is_symlink():
        return False
    actual = {
        str(item.relative_to(path))
        for item in path.rglob("*")
        if item.is_file() or item.is_symlink()
    }
    if actual != set(expected) or any(item.is_symlink() for item in path.rglob("*")):
        return False
    return all(
        ProjectStore.file_digest(path / relative) == sha for relative, sha in expected.items()
    )


class DeliveryStore:
    def build(self, state, validation):
        validation_artifact = state.artifacts[state.active_validation_id]
        manifest = DeliveryManifest(
            project_id=str(state.project_id),
            validation_id=state.active_validation_id,
            validation_sha256=validation_artifact.sha256,
            files=entries(state, validation),
            pending_human=validation.pending_human,
            editing_guide=editing_guide(state, GUIDE),
            workflow_mode=state.workflow_mode,
            promotion_id=state.active_promotion_id,
        )
        expected, inventory = expected_files(manifest)
        final = contained_path(state.root, "READY_FOR_EDIT")
        temporary = state.root / f".READY_FOR_EDIT.{validation_artifact.sha256[:12]}.tmp"
        if temporary.is_symlink() or not temporary.resolve().is_relative_to(state.root):
            raise ValueError("Temporal de entrega inseguro.")
        if final.exists() and not final.is_dir():
            raise ValueError("READY_FOR_EDIT no es una carpeta; se conserva intacto.")
        if final.exists() and any(final.iterdir()):
            if not verify_directory(final, expected):
                from produccion.storage.delivery_archive import archive_previous_delivery

                if not archive_previous_delivery(state, final):
                    raise ValueError(
                        "READY_FOR_EDIT contiene una entrega distinta; se conserva intacta."
                    )
            else:
                return manifest
        temporary.mkdir(exist_ok=True)
        if any(item.is_symlink() for item in temporary.rglob("*")):
            raise ValueError("El temporal contiene enlaces; se conserva para revisión.")
        for entry in manifest.files:
            source = contained_path(state.root, entry.source_path)
            target = temporary / entry.package_path
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.resolve().is_relative_to(temporary.resolve()):
                raise ValueError("Ruta de paquete fuera del temporal.")
            if target.exists() and ProjectStore.file_digest(target) != entry.sha256:
                raise ValueError(f"Temporal divergente; revisar manualmente: {temporary.name}.")
            if not target.exists():
                atomic_write(target, source.read_bytes())
        for relative, content in (
            ("inventario.json", inventory),
            ("INSTRUCCIONES_IMOVIE.md", manifest.editing_guide),
        ):
            target = temporary / relative
            if target.exists() and target.read_text(encoding="utf-8") != content:
                raise ValueError(f"Temporal divergente; revisar manualmente: {temporary.name}.")
            if not target.exists():
                atomic_write(target, content.encode())
        if not verify_directory(temporary, expected):
            raise ValueError("La carpeta temporal no coincide con el inventario.")
        os.replace(temporary, final)
        sync_directory(state.root)
        return manifest
