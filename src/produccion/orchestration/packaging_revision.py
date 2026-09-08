"""Revisión humana local del texto principal de miniatura."""

import json

from produccion.domain.hito7 import PackagingOutput
from produccion.domain.layout import absolute_root, contained_path
from produccion.domain.models import ArtifactRecord, TaskRecord
from produccion.storage.hito7_views import packaging_view
from produccion.storage.project_store import ProjectStore, digest


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def revise_thumbnail_text(root, text):
    store = ProjectStore()
    state, issues = store.verify(absolute_root(root))
    if issues:
        raise ValueError("El proyecto tiene archivos faltantes o modificados.")
    source_id = state.active_packaging_id
    if not source_id:
        raise ValueError("No existe un empaque vigente para revisar.")
    source = state.artifacts[source_id]
    document = json.loads(contained_path(state.root, source.path).read_text())
    output = PackagingOutput.model_validate(document["output"])
    old_text = output.primary.thumbnail_text
    if old_text == text:
        return state
    elements = [item.replace(old_text, text) for item in output.primary.thumbnail_elements]
    if elements == output.primary.thumbnail_elements:
        elements[-1] = f"Texto «{text}»"
    specification = output.primary.thumbnail_spec
    specification = (
        specification.replace(old_text, text)
        if old_text in specification
        else specification + f" Texto exacto: «{text}»."
    )
    primary = output.primary.model_copy(
        update={
            "thumbnail_text": text,
            "thumbnail_elements": elements,
            "thumbnail_spec": specification,
        }
    )
    revised = PackagingOutput.model_validate(
        output.model_copy(update={"primary": primary}).model_dump()
    )
    version = source.version + 1
    artifact_id = f"empaque_youtube_v{version:03d}"
    path = f"09_empaque_youtube/empaque_v{version:03d}.json"
    request_id = digest(f"{source.sha256}:{text}".encode())
    instruction_hash = digest(b"revision-humana-texto-miniatura-v1")
    envelope = {
        **document,
        "request_id": request_id,
        "artifact_id": artifact_id,
        "version": version,
        "executor": "local",
        "model": None,
        "instruction_sha256": instruction_hash,
        "output": revised.model_dump(mode="json"),
    }
    content = canonical(envelope) + "\n"
    view = packaging_view(revised)
    candidate = state.model_copy(deep=True)
    candidate.active_packaging_id = artifact_id
    candidate.active_metadata_id = None
    candidate.artifacts[artifact_id] = ArtifactRecord(
        path=path,
        kind="youtube_packaging",
        version=version,
        status="produced",
        sha256=digest(content.encode()),
        producer="packaging_producer",
    )
    display_id = artifact_id + "_lectura"
    display_path = path.removesuffix(".json") + ".md"
    candidate.artifacts[display_id] = ArtifactRecord(
        path=display_path,
        kind="youtube_packaging_display",
        version=version,
        status="produced",
        sha256=digest(view.encode()),
        producer="packaging_producer",
    )
    thumbnail_id = f"miniatura_youtube_v{version:03d}"
    candidate.artifacts[thumbnail_id] = ArtifactRecord(
        path=f"09_empaque_youtube/miniatura_v{version:03d}.png",
        kind="youtube_thumbnail",
        version=version,
        producer="visual_asset_producer",
    )
    candidate.tasks[request_id] = TaskRecord(
        agent_id="packaging_producer",
        status="completed",
        input_artifacts=[source_id],
        output_artifacts=[artifact_id, display_id, thumbnail_id],
        request_id=request_id,
        input_sha256=source.sha256,
        instruction_sha256=instruction_hash,
        executor="local",
    )
    candidate.pending = [p for p in candidate.pending if not p.startswith("YouTube empaque:")]
    candidate.pending.append("YouTube empaque: producir y revisar la miniatura final.")
    return store.save(
        candidate,
        state.revision,
        generated_files={path: content, display_path: view},
    )
