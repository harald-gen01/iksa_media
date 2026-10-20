"""Revisor de shorts (otro proveedor) y el ciclo guionista → revisor de una rama."""

from pathlib import Path

from produccion.domain.output_rejection import raise_first
from produccion.ramas.consumo import BranchBlocked, metered, work_key
from produccion.ramas.contratos import ShortsOutput, ShortsReview, ShortsReviewInput
from produccion.ramas.guionista import instructions, write_shorts

AGENT = "short_reviewer"


def check_review(review: ShortsReview, shorts: ShortsOutput, blocks) -> ShortsReview:
    numbers = [verdict.short_number for verdict in review.shorts]
    allowed = {*blocks, "post", "cifras"}
    raise_first(
        [
            (
                "review_shorts_mismatch",
                [] if sorted(numbers) == list(range(1, len(shorts.shorts) + 1)) else ["shorts"],
            ),
            (
                "review_findings_missing",
                [
                    f"short_{v.short_number:02d}"
                    for v in review.shorts
                    if v.verdict == "RECHAZADO" and not v.findings
                ],
            ),
            (
                "review_block_unknown",
                [
                    f"short_{v.short_number:02d}"
                    for v in review.shorts
                    if any(f.block not in allowed for f in v.findings)
                ],
            ),
        ]
    )
    return review


def review_shorts(store, state, data, shorts, executor, root=None):
    text = instructions(AGENT, root)
    payload = ShortsReviewInput(
        rules=data.rules,
        rules_sha256=data.rules_sha256,
        fact_blocks=data.fact_blocks,
        optional_fact_blocks=data.optional_fact_blocks,
        figure_blocks=data.figure_blocks,
        reference_date=data.reference_date,
        evidence=data.evidence,
        shorts=shorts,
    ).model_dump(mode="json")
    return metered(
        store,
        state,
        agent_id=AGENT,
        provider=executor.provider,
        resource=f"{executor.provider}_calls",
        amount=1,
        work=work_key(AGENT, executor.model, text, payload),
        call=lambda note: executor.run(AGENT, text, payload, ShortsReview, note),
        check=lambda raw: check_review(ShortsReview.model_validate(raw), shorts, data.blocks),
    )


def write_and_review(store, state, data, writer, reviewer, rounds, root=None):
    """Hasta `rounds` rondas; al final solo se conservan los shorts aprobados."""
    current = data
    for _ in range(rounds):
        try:
            shorts, state = write_shorts(store, state, current, writer, root)
        except BranchBlocked as blocked:
            # Una corrección fallida no tira lo que la ronda anterior ya aprobó.
            if current is data or blocked.code != "ATTEMPT_LIMIT":
                raise
            state = store.load(Path(state.video_root), state.platform_id)
            break
        review, state = review_shorts(store, state, data, shorts, reviewer, root)
        verdicts = {v.short_number: v.verdict for v in review.shorts}
        if all(v == "APROBADO" for v in verdicts.values()):
            return shorts, state
        current = data.model_copy(update={"previous_shorts": shorts, "review": review})
    approved = [s for n, s in enumerate(shorts.shorts, 1) if verdicts[n] == "APROBADO"]
    if not approved:
        raise BranchBlocked("REVIEW_LIMIT", f"Ningún short aprobado en {rounds} rondas.")
    return ShortsOutput(shorts=approved), state
