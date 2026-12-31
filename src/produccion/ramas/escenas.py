"""Escenas verticales: el prompt revisado de YouTube, generado en 9:16 y revisado por Gemini.

Una escena rechazada se vuelve a generar; al acumular `max_resource_revisions`
rechazos se detiene para revisión humana, igual que la voz y que YouTube.
"""

import hashlib
import io
import json
from pathlib import Path

from PIL import Image

from produccion.domain.layout import contained_path
from produccion.domain.output_rejection import OutputRejected
from produccion.ramas.consumo import BranchBlocked, metered, work_key
from produccion.ramas.contratos import SceneReview, SceneReviewInput
from produccion.ramas.guionista import instructions

GENERATOR, REVIEWER = "image_generator", "scene_reviewer"
HORIZONTAL, VERTICAL = "Formato horizontal 16:9.", "Formato vertical 9:16."


def vertical_prompt(prompt):
    if not prompt.startswith(HORIZONTAL):
        raise BranchBlocked("SCENE_PROMPT_FORMAT", "El prompt no declara el formato horizontal.")
    return VERTICAL + prompt[len(HORIZONTAL) :]


def corrected_prompt(store, state, name, prompt):
    """Tras un rechazo, el generador recibe lo que señaló la última revisión de la escena."""
    reports = [
        key
        for key, artifact in state.artifacts.items()
        if artifact.kind == "scene_failure" and Path(artifact.path).stem.rsplit("_", 1)[0] == name
    ]
    if not reports:
        return prompt
    findings = json.loads(store.read(state, reports[-1]))["review"]["findings"]
    return f"{prompt}\nLa imagen anterior se rechazó por esto; evítalo: {' '.join(findings)}"


def review_scene(store, state, reviewer, data, payload, root):
    text = instructions(REVIEWER, root)
    image = {**payload, "image_sha256": hashlib.sha256(data).hexdigest()}

    def check(raw):
        review = SceneReview.model_validate(raw)
        if review.verdict == "RECHAZADO" and not review.findings:
            raise OutputRejected("review_findings_missing")
        return review

    return metered(
        store,
        state,
        agent_id=REVIEWER,
        provider=reviewer.provider,
        resource=f"{reviewer.provider}_calls",
        amount=1,
        work=work_key(REVIEWER, reviewer.model, text, image),
        call=lambda note: reviewer.run(REVIEWER, text, payload, SceneReview, note, [data]),
        check=check,
    )


def generate_scene(store, state, images, reviewer, visual, root=None):
    """`visual`: visual_id, description y prompt de YouTube. Devuelve (registro, estado)."""
    prompt = vertical_prompt(visual["prompt"])
    width, height = (int(n) for n in images.size.split("x"))
    payload = SceneReviewInput(
        visual_id=visual["visual_id"],
        description=visual["description"],
        prompt=prompt,
        width=width,
        height=height,
    ).model_dump(mode="json")
    name, work = visual["visual_id"], work_key(GENERATOR, images.model, "", payload)
    path, failed = f"visuales/{name}.png", f"falla_{work[:16]}_"
    limit = state.policies[-1].limits.max_resource_revisions

    def call(note):
        data = images.generate(corrected_prompt(store, state, name, prompt))
        store.write(state, name, path, "scene_image", data)
        return {"path": path, "sha256": state.artifacts[name].sha256}

    def check(raw):
        data = contained_path(store.root(state), raw["path"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != raw["sha256"]:
            raise ValueError(f"{raw['path']} cambió después de registrarse.")
        if Image.open(io.BytesIO(data)).size != (width, height):
            raise OutputRejected("image_size_invalid", [name])
        review, _ = review_scene(store, state, reviewer, data, payload, root)
        if review.verdict == "APROBADO":
            return {**raw, "review": review.model_dump(mode="json")}
        # Cada rechazo queda con su revisión; el conteo sobrevive entre corridas.
        count = sum(key.startswith(failed) for key in state.artifacts) + 1
        report = json.dumps({**raw, "review": review.model_dump(mode="json")}, ensure_ascii=False)
        relative = f"visuales/fallas/{name}_{count}.json"
        store.write(state, f"{failed}{count}", relative, "scene_failure", report.encode() + b"\n")
        if count >= limit:
            raise BranchBlocked("SCENE_REVIEW_LIMIT", f"{name} acumuló {count} rechazos.")
        raise OutputRejected("scene_rejected", [name])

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
