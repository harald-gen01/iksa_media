"""Respuestas binarias recuperables, separadas de la copia de trabajo."""

import json

from produccion.domain.layout import contained_path
from produccion.domain.models import ArtifactRecord
from produccion.storage.files import atomic_write
from produccion.storage.project_store import digest


class AssetResponses:
    def paths(self, root, key):
        directory = contained_path(root, "10_manifiestos/produccion_assets")
        directory.mkdir(exist_ok=True)
        return directory / f"{key}.json", directory / f"{key}.png", directory / f"{key}.source"

    def receive(self, root, key, specification, output, source, details):
        metadata, target, original = self.paths(root, key)
        atomic_write(original, source)
        atomic_write(target, output)
        data = dict(
            specification=specification,
            output_sha256=digest(output),
            source_sha256=digest(source),
            details=details,
        )
        atomic_write(metadata, json.dumps(data, ensure_ascii=False, indent=2).encode())
        return data

    def load(self, root, key, specification):
        metadata, target, original = self.paths(root, key)
        if not metadata.exists():
            return None
        result = json.loads(metadata.read_text())
        if result["specification"] != specification:
            raise ValueError("Respuesta binaria de otras entradas.")
        if (digest(target.read_bytes()), digest(original.read_bytes())) != (
            result["output_sha256"],
            result["source_sha256"],
        ):
            raise ValueError("Una respuesta binaria guardada fue modificada.")
        return result

    def register(self, state, key, response):
        metadata, target, original = self.paths(state.root, key)
        for suffix, path, sha, kind in (
            ("imagen", target, response["output_sha256"], "image_response"),
            ("origen", original, response["source_sha256"], "source_response"),
            ("recibo", metadata, digest(metadata.read_bytes()), "asset_response"),
        ):
            state.artifacts[f"asset_{key}_{suffix}"] = ArtifactRecord(
                path=str(path.relative_to(state.root)),
                kind=kind,
                status="approved",
                sha256=sha,
                producer="visual_asset_producer",
            )
        return f"asset_{key}_recibo"
