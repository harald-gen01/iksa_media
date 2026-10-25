"""Imagen fija del intro y del outro: se genera de su prompt y la revisa production_reviewer."""

import io

from PIL import Image

from produccion.domain.host_pieces import FOLDER, IMAGE_AGENT, IMAGE_KIND, HostImageReceipt
from produccion.domain.layout import contained_path
from produccion.orchestration.consumption_budget import reserve
from produccion.orchestration.host_image_review import review_image
from produccion.orchestration.host_ledger import charge, failed, latest, record, take_keys
from produccion.storage.files import atomic_write


def generation_prompt(segment):
    return (
        f"Formato horizontal 16:9. Escena fotografiada, sin personas ni rostros. "
        f"{segment.image_prompt}\nEstética documental sobria. Sin texto legible, cifras, "
        "gráficas, interfaces, documentos, logotipos ni pantallas generados. Sin nombre de canal."
    )


def _generate(projects, images, state, segment, match, path):
    """Una toma nueva: (estado) con su recibo, o cobrada sin recibo si no sirve."""
    work, resource = take_keys(
        state, IMAGE_AGENT, segment.segment_id, match["host_segments_id"], match
    )
    state, attempt = reserve(
        projects,
        state,
        work_key=work,
        resource_key=resource,
        agent_id=IMAGE_AGENT,
        provider=images.name,
        resource="images",
        quantity=1,
    )
    try:
        data = images.generate(match["prompt"])
    except Exception as error:
        return failed(projects, state, attempt, error)
    try:
        with Image.open(io.BytesIO(data)) as picture:
            valid = picture.format == "PNG"
    except Exception:
        valid = False
    if not valid:
        return charge(projects, state, attempt, IMAGE_AGENT, "La imagen recibida no es un PNG.")
    target = contained_path(state.root, path)
    target.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(target, data)
    receipt = HostImageReceipt(
        **match, path=path, sha256=projects.file_digest(target), attempt_id=attempt.attempt_id
    )
    key = f"conductor_imagen_{segment.segment_id}_{receipt.sha256[:16]}"
    return record(
        projects, state, attempt, key, IMAGE_KIND, IMAGE_AGENT, receipt.model_dump_json(indent=2)
    )


def host_image(projects, images, reviewer, state, segment, host_id):
    """(estado, recibo) de la imagen aprobada; cada rechazo genera otra toma.

    Las tomas se detienen con REVISION_LIMIT al agotar `max_resource_revisions`.
    """
    prompt = generation_prompt(segment)
    match = dict(
        segment_id=segment.segment_id, host_segments_id=host_id, prompt=prompt, model=images.model
    )
    path = f"{FOLDER}/{segment.segment_id}.png"
    while True:
        receipt = latest(projects, state, IMAGE_KIND, HostImageReceipt, **match)
        if receipt is not None:
            state, review = review_image(projects, reviewer, state, segment, receipt)
            if review.verdict == "APROBADO":
                return state, receipt
        state = _generate(projects, images, state, segment, match, path)
