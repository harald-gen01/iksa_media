"""Portadas de los shorts vigentes: frase de cover_producer y fondo revisado por Gemini.

Si Gemini rechaza la frase, el productor la rehace con su portada anterior y la
revisión; nunca recibe texto libre como nota. El fondo y su revisión viven en
`portada_fondo.py`. Reanudar reutiliza los recibos y no vuelve a pagar.
"""

import json

from produccion.domain.output_rejection import OutputRejected
from produccion.ramas.consumo import work_key
from produccion.ramas.contratos_portada import Cover, CoverInput, CoverReviewInput
from produccion.ramas.guionista import instructions
from produccion.ramas.locucion import current_shorts
from produccion.ramas.portada_cuadro import jpeg, text_size
from produccion.ramas.portada_fondo import background, call_model
from produccion.ramas.visuales import keep

PRODUCER, KEY = "cover_producer", "portadas"


def check_cover(raw, data, fmt):
    cover = Cover.model_validate(raw)
    short = [f"short_{data.short_number:02d}"]
    if len(cover.lines) > data.max_lines:
        raise OutputRejected("cover_too_many_lines", short)
    if sum(len(line.split()) for line in cover.lines) > data.max_words:
        raise OutputRejected("cover_too_many_words", short)
    if text_size(cover.lines, fmt) is None:
        raise OutputRejected("cover_text_too_long", short)
    return cover


def make_cover(store, state, executors, short, n, fmt, root=None):
    """Devuelve (registro de la portada, estado)."""
    producer, images, reviewer = executors
    data = CoverInput(
        short_number=n,
        spoken_text=" ".join(block.spoken_text for block in short.blocks),
        figures=[figure.display for figure in short.figures],
        post_hook=short.post_hook,
        max_lines=fmt.cover.max_lines,
        max_words=fmt.cover.max_words,
    )
    text = instructions(PRODUCER, root)
    # Los rechazos de frase y de fondo cuentan juntos para este short.
    base = work_key(PRODUCER, producer.model, text, data.model_dump(mode="json"))
    failed = f"falla_{base[:16]}_"

    def check(raw):
        return check_cover(raw, data, fmt)

    current = data
    while True:
        payload = current.model_dump(mode="json")
        cover, state = call_model(store, state, producer, PRODUCER, payload, Cover, check, root)
        review_input = CoverReviewInput(
            short_number=n,
            spoken_text=data.spoken_text,
            figures=data.figures,
            lines=cover.lines,
            background_prompt=cover.background_prompt,
            width=fmt.width,
            height=fmt.height,
        )
        result, state = background(store, state, images, reviewer, review_input, failed, fmt, root)
        if result["review"].verdict == "APROBADO":
            break
        current = data.model_copy(update={"previous": cover, "review": result["review"]})
    name = f"short_{n:02d}"
    state = keep(
        store, state, f"{name}_cover", f"portadas/{name}.jpg", "cover", jpeg(result["image"])
    )
    return {
        "lines": cover.lines,
        "background_prompt": cover.background_prompt,
        "background": result["background"],
        "review": result["review"].model_dump(mode="json"),
        "path": f"portadas/{name}.jpg",
        "sha256": state.artifacts[f"{name}_cover"].sha256,
    }, state


def make_covers(store, state, platform, executors, root=None):
    """Una portada por short vigente y `portadas/portadas.json` para la entrega."""
    shorts_id, shorts = current_shorts(store, state)
    covers = []
    for n, short in enumerate(shorts.shorts, 1):
        cover, state = make_cover(store, state, executors, short, n, platform.format, root)
        covers.append(cover)
    document = {"shorts_id": shorts_id, "covers": covers}
    data = json.dumps(document, ensure_ascii=False, indent=2).encode() + b"\n"
    return document, keep(store, state, KEY, "portadas/portadas.json", "covers_manifest", data)
