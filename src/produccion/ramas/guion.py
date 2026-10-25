"""Reglas deterministas del guion de shorts; un rechazo regresa al guionista con detalle."""

import re

from produccion.domain.output_rejection import OutputRejected, safe_ids
from produccion.ramas.contratos import ShortInput, ShortsOutput
from produccion.ramas.perfil import HASHTAG

NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


class ShortsRejected(OutputRejected):
    """Todos los problemas de una vez, para corregirlos en un solo intento."""

    def __init__(self, failing):
        self.failing = [(code, safe_ids(ids)) for code, ids in failing]
        super().__init__(*self.failing[0])

    @property
    def note(self):
        return "; ".join(f"{code}: {', '.join(ids)}" for code, ids in self.failing)


def numbers(text):
    """Cada cifra con sus lecturas posibles: coma decimal o separador de miles."""
    found = set()
    for value in NUMBER.findall(text):
        found |= {value, value.replace(",", "."), value.replace(",", ""), value.replace(".", "")}
    return found


def figure_number(display):
    match = NUMBER.search(display)
    return match.group().replace(",", ".") if match else None


def check_shorts(output: ShortsOutput, data: ShortInput) -> ShortsOutput:
    evidence = {item.evidence_id: item for item in data.evidence}
    visuals = {item.visual_id for item in data.visuals}
    fixed = {tag.casefold() for tag in data.fixed_hashtags}
    forbidden = [phrase.casefold() for phrase in data.forbidden_phrases]
    failures = {code: [] for code in CODES}
    seen = {}
    for n, short in enumerate(output.shorts, 1):
        sid = f"short_{n:02d}"
        spoken = {block.block: block.spoken_text for block in short.blocks}
        text = " ".join(spoken.values())
        hook = spoken.get(data.blocks[0], "")
        texts = [text, short.post_hook, short.post_curiosity, short.post_question]
        if [block.block for block in short.blocks] != data.blocks:
            failures["short_blocks_mismatch"].append(sid)
        if len(text.split()) > data.max_words:
            failures["short_too_many_words"].append(sid)
        if any(phrase in t.casefold() for t in texts for phrase in forbidden):
            failures["short_forbidden_phrase"].append(sid)
        declared = [f.block for f in short.figures]
        allowed = {*data.fact_blocks, *data.optional_fact_blocks}
        if len(set(declared)) != len(declared) or not (
            set(data.fact_blocks) <= set(declared) <= allowed
        ):
            failures["short_figures_missing"].append(sid)
        # Un bloque opcional sin dato declarado no puede decir ninguna cifra.
        failures["short_fact_unbacked"].extend(
            f"{sid}.{block}"
            for block in data.optional_fact_blocks
            if block not in declared and NUMBER.search(spoken.get(block, ""))
        )
        said = [figure_number(f.display) for f in short.figures]
        if len(set(said)) != len(said):
            failures["short_fact_repeated"].extend(
                f"{sid}.{f.block}" for f, num in zip(short.figures, said) if said.count(num) > 1
            )
        for figure in short.figures:
            fid = f"{sid}.{figure.block}"
            item = evidence.get(figure.evidence_id)
            number = figure_number(figure.display)
            if item is None:
                failures["short_evidence_unknown"].append(fid)
                continue
            if figure.excerpt not in item.text:
                failures["short_excerpt_not_in_evidence"].append(fid)
            if number is None:
                failures["short_figure_without_number"].append(fid)
            elif number not in numbers(figure.excerpt):
                failures["short_figure_not_in_excerpt"].append(fid)
            elif number not in numbers(spoken.get(figure.block, "")) and not (
                figure.block == data.fact_blocks[0] and number in numbers(hook)
            ):
                failures["short_figure_not_spoken"].append(fid)
            # Cada cifra se dice una vez: si el hook adelanta la del dato 1, el dato no la repite.
            elif said.count(number) == 1 and sum(number in numbers(t) for t in spoken.values()) > 1:
                failures["short_figure_said_twice"].append(fid)
            if figure.source_id not in {source.source_id for source in item.sources}:
                failures["short_source_unknown"].append(fid)
            # Entre shorts; dentro de un mismo short lo vigila short_fact_repeated.
            key = (figure.evidence_id, number)
            if seen.setdefault(key, sid) != sid:
                failures["short_figure_repeated"].append(fid)
        last = short.blocks[-1].spoken_text.rstrip()
        if not last.endswith("?") or not short.post_question.rstrip().endswith("👇"):
            failures["short_question_missing"].append(sid)
        tag = short.variable_hashtag
        if not HASHTAG.fullmatch(tag) or tag.casefold() in fixed:
            failures["short_hashtag_invalid"].append(sid)
        used = {short.hook_visual_id, *(v for block in short.blocks for v in block.visual_ids)}
        if not used <= visuals:
            failures["short_visual_unknown"].append(sid)
    if len(output.shorts) > data.max_shorts:
        failures["short_too_many"].append(f"max_{data.max_shorts}")
    failing = [(code, failures[code]) for code in CODES if failures[code]]
    if failing:
        raise ShortsRejected(failing)
    return output


CODES = (
    "short_too_many",
    "short_blocks_mismatch",
    "short_figures_missing",
    "short_evidence_unknown",
    "short_excerpt_not_in_evidence",
    "short_figure_without_number",
    "short_figure_not_in_excerpt",
    "short_source_unknown",
    "short_figure_repeated",
    "short_fact_repeated",
    "short_fact_unbacked",
    "short_figure_not_spoken",
    "short_figure_said_twice",
    "short_too_many_words",
    "short_forbidden_phrase",
    "short_question_missing",
    "short_hashtag_invalid",
    "short_visual_unknown",
)
