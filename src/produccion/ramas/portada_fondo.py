"""Fondo de una portada: se genera, se compone con su frase y Gemini revisa el resultado.

Un rechazo del fondo pide otra imagen dentro del mismo trabajo; uno de la frase se
devuelve al productor. Cada rechazo se registra una sola vez y, al llegar a
`max_resource_revisions`, el short se detiene con COVER_REVIEW_LIMIT.
"""

import hashlib
import io
import json

from PIL import Image

from produccion.domain.output_rejection import OutputRejected
from produccion.integrations.production_render import png
from produccion.ramas.consumo import BranchBlocked, metered, work_key
from produccion.ramas.contratos_portada import CoverReview
from produccion.ramas.guionista import instructions
from produccion.ramas.portada_cuadro import compose

GENERATOR, REVIEWER = "image_generator", "cover_reviewer"
# Lo que el fondo nunca lleva, sin importar el prompt del productor.
FIXED = "Formato vertical 9:16. Sin personas ni rostros; sin texto, letras, números ni logotipos. "


def call_model(store, state, executor, agent, payload, output, check, root, image=None):
    """Llamada medida a un modelo; el revisor recibe además la portada compuesta."""
    text = instructions(agent, root)
    extra = {"image_sha256": hashlib.sha256(image).hexdigest()} if image else {}
    images = ([image],) if image else ()
    return metered(
        store,
        state,
        agent_id=agent,
        provider=executor.provider,
        resource=f"{executor.provider}_calls",
        amount=1,
        work=work_key(agent, executor.model, text, {**payload, **extra}),
        call=lambda note: executor.run(agent, text, payload, output, note, *images),
        check=check,
    )


def reviewed(raw):
    review = CoverReview.model_validate(raw)
    if review.verdict == "RECHAZADO" and (not review.findings or review.target is None):
        raise OutputRejected("review_findings_missing")
    return review


def background(store, state, images, reviewer, review_input, failed, fmt, root=None):
    """`review_input`: CoverReviewInput con la frase y el prompt. Devuelve (resultado, estado)."""
    name = f"short_{review_input.short_number:02d}"
    prompt = FIXED + review_input.background_prompt
    work = work_key(GENERATOR, images.model, "", {"prompt": prompt, "size": images.size})
    key, path = f"fondo_{work[:16]}", f"portadas/fondos/{name}_{work[:12]}.png"
    size = tuple(int(v) for v in images.size.split("x"))
    limit = state.policies[-1].limits.max_resource_revisions
    payload = review_input.model_dump(mode="json")

    def call(note):
        store.write(state, key, path, "cover_background", images.generate(prompt))
        return {"path": path, "sha256": state.artifacts[key].sha256}

    def check(raw):
        data = store.read(state, key)
        if hashlib.sha256(data).hexdigest() != raw["sha256"]:
            raise ValueError(f"{path} cambió después de registrarse.")
        if Image.open(io.BytesIO(data)).size != size:
            raise OutputRejected("image_size_invalid", [name])
        image = compose(data, review_input.lines, fmt)
        shot = png(image)
        review, _ = call_model(
            store, state, reviewer, REVIEWER, payload, CoverReview, reviewed, root, shot
        )
        if review.verdict == "APROBADO":
            return {"background": raw, "image": image, "review": review}
        mark = f"{failed}{hashlib.sha256(shot).hexdigest()[:12]}"
        if mark not in state.artifacts:
            report = {"lines": review_input.lines, "prompt": prompt, **review.model_dump()}
            text = json.dumps(report, ensure_ascii=False).encode() + b"\n"
            store.write(state, mark, f"portadas/fallas/{mark}.json", "cover_failure", text)
        if sum(key.startswith(failed) for key in state.artifacts) >= limit:
            raise BranchBlocked("COVER_REVIEW_LIMIT", f"{name} acumuló {limit} rechazos.")
        if review.target == "fondo":
            raise OutputRejected("cover_background_rejected", [name])
        return {"background": raw, "review": review}

    return metered(
        store,
        state,
        agent_id=GENERATOR,
        provider=images.provider,
        resource="images",
        amount=1,
        work=work,
        call=call,
        check=check,
    )
