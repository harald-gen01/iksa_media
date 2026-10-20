"""Guionista de shorts: una llamada medida que entrega los shorts de una rama."""

from produccion.config import system_root
from produccion.ramas.consumo import metered, work_key
from produccion.ramas.contratos import ShortInput, ShortsOutput
from produccion.ramas.guion import check_shorts

AGENT = "short_writer"


def instructions(agent_id, root=None):
    path = (root or system_root()) / f"ramas/agentes/{agent_id}.md"
    return path.read_text(encoding="utf-8")


def write_shorts(store, state, data: ShortInput, executor, root=None):
    """Devuelve (ShortsOutput, estado); reutiliza el recibo si el trabajo ya se pagó."""
    text = instructions(AGENT, root)
    payload = data.model_dump(mode="json")
    return metered(
        store,
        state,
        agent_id=AGENT,
        provider=executor.provider,
        resource=f"{executor.provider}_calls",
        amount=1,
        work=work_key(AGENT, executor.model, text, payload),
        call=lambda note: executor.run(AGENT, text, payload, ShortsOutput, note),
        check=lambda raw: check_shorts(ShortsOutput.model_validate(raw), data),
    )
