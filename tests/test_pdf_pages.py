"""Selección determinista de páginas de un PDF largo a partir de los hechos del brief."""

from produccion.integrations.pdf_pages import page_ranges, select_pages

LIMITS = {"page_limit": 5, "text_limit": 1_000}


def pages(count, special=None):
    texts = [f"Relleno {n}" for n in range(count)]
    for index, text in (special or {}).items():
        texts[index] = text
    return texts


def test_document_within_limits_keeps_every_page():
    assert select_pages(pages(5), ["dato 10"], **LIMITS) == [0, 1, 2, 3, 4]


def test_fact_pages_and_neighbours_come_before_initial_pages():
    texts = pages(40, {30: "La tasa subió de 49.7 a 68.2 en el periodo."})
    assert select_pages(texts, ["De 49.7 a 68.2"], **LIMITS) == [0, 1, 29, 30, 31]


def test_literal_match_outranks_numeric_match():
    texts = pages(40, {10: "Cifras 12 y 34 sueltas.", 20: "La frase exacta con 12 y 34."})
    chosen = select_pages(texts, ["La frase exacta con 12 y 34."], page_limit=3, text_limit=1_000)
    assert chosen == [19, 20, 21]


def test_without_located_facts_falls_back_to_initial_pages():
    assert select_pages(pages(40), ["Dato sin cifras localizables"], **LIMITS) == [0, 1, 2, 3, 4]


def test_text_budget_skips_pages_that_do_not_fit():
    texts = pages(10, {0: "x" * 900, 1: "y" * 200})
    assert select_pages(texts, [], page_limit=3, text_limit=1_000) == [0, 2, 3]


def test_ranges_describe_kept_pages():
    assert page_ranges([1, 2, 3, 7, 9, 10]) == "1–3, 7, 9–10"
