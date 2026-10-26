"""Portada para YouTube: la escena de la miniatura con el conductor de su foto, revisada.

La miniatura sin rostro sigue en el paquete y en la apertura del video; esta portada
parte de su fondo sin texto, añade al conductor y vuelve a componer el mismo texto.
"""

from produccion.domain.host_pieces import (
    COVER_AGENT,
    COVER_FINAL_KIND,
    COVER_KIND,
    COVER_REVIEW_KIND,
    FOLDER,
    HostCoverReceipt,
)
from produccion.domain.layout import contained_path
from produccion.domain.models import ArtifactRecord
from produccion.integrations.production_render import thumbnail
from produccion.orchestration.consumption_budget import reserve
from produccion.orchestration.host_cover_inputs import (
    PROMPT,
    host_photo,
    review_input,
    thumbnail_source,
)
from produccion.orchestration.host_image_review import review
from produccion.orchestration.host_ledger import charge, failed, latest, record, take_keys
from produccion.orchestration.thumbnail_reuse import original_from_receipt
from produccion.storage.authorization import artifact_document
from produccion.storage.files import atomic_write, file_lock

FINAL = "video_final/portada_youtube_v"


def _generate(projects, images, state, match, scene, photo):
    work, resource = take_keys(state, COVER_AGENT, "portada_youtube", match["thumbnail_id"], match)
    state, attempt = reserve(
        projects,
        state,
        work_key=work,
        resource_key=resource,
        agent_id=COVER_AGENT,
        provider=images.name,
        resource="images",
        quantity=1,
    )
    _, _, data, mime = photo
    try:
        edited = images.edit(
            match["prompt"], [("escena.png", scene, "image/png"), ("conductor", data, mime)]
        )
    except Exception as error:
        return failed(projects, state, attempt, error)
    try:
        cover = thumbnail(edited, match["copy_text"], highlight=match["highlight"])
    except Exception:
        return charge(projects, state, attempt, COVER_AGENT, "La imagen recibida no se compuso.")
    path = f"{FOLDER}/portada_youtube.png"
    atomic_write(contained_path(state.root, path), cover)
    receipt = HostCoverReceipt(
        **match,
        path=path,
        sha256=projects.file_digest(contained_path(state.root, path)),
        attempt_id=attempt.attempt_id,
    )
    key = f"conductor_portada_{receipt.sha256[:16]}"
    return record(
        projects, state, attempt, key, COVER_KIND, COVER_AGENT, receipt.model_dump_json(indent=2)
    )


def _publish(projects, state, receipt):
    """Copia la portada aprobada a `video_final/`; la misma portada no se duplica."""
    for ref in state.artifacts.values():
        if ref.kind == COVER_FINAL_KIND and ref.sha256 == receipt.sha256:
            target = contained_path(state.root, ref.path)
            if target.is_file() and projects.file_digest(target) == ref.sha256:
                return state, ref.path
    version = 1 + sum(ref.path.startswith(FINAL) for ref in state.artifacts.values())
    output = f"{FINAL}{version:03d}.png"
    target = contained_path(state.root, output)
    if target.exists():
        raise ValueError(f"{output} existe sin registro; se conserva intacto.")
    target.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(target, contained_path(state.root, receipt.path).read_bytes())
    candidate = state.model_copy(deep=True)
    candidate.artifacts[f"portada_youtube_v{version:03d}"] = ArtifactRecord(
        path=output,
        kind=COVER_FINAL_KIND,
        version=version,
        status="produced",
        sha256=receipt.sha256,
        producer=COVER_AGENT,
    )
    return projects.save(candidate, state.revision), output


def host_cover(projects, images, reviewer, root, brand):
    """(estado, ruta de la portada aprobada); cada rechazo genera otra hasta el límite."""
    with file_lock(contained_path(root, ".execution.lock")):
        state = projects.load(root)
        thumbnail_id, receipt_id = thumbnail_source(state)
        scene, document = original_from_receipt(state, receipt_id)
        photo = host_photo(projects, state, brand)
        specification = document["specification"]
        match = dict(
            thumbnail_id=thumbnail_id,
            thumbnail_sha256=state.artifacts[thumbnail_id].sha256,
            photo_path=photo[0],
            photo_sha256=photo[1],
            copy_text=specification["copy"],
            highlight=specification.get("highlight"),
            prompt=PROMPT,
            model=images.model,
        )
        title = artifact_document(state, state.active_packaging_id)["output"]["primary"]["title"]
        while True:
            receipt = latest(projects, state, COVER_KIND, HostCoverReceipt, **match)
            if receipt is not None:
                payload = review_input(receipt, photo, thumbnail_id, title)
                state, verdict = review(
                    projects, reviewer, state, payload, thumbnail_id, COVER_REVIEW_KIND
                )
                if verdict.verdict == "APROBADO":
                    return _publish(projects, state, receipt)
            state = _generate(projects, images, state, match, scene, photo)
