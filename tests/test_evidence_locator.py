"""La evidencia PDF se localiza sin interpretar ni recrear su contenido."""

from produccion.integrations.evidence_image import locate_page
from produccion.integrations.pdf_evidence_crop import tight_numeric_band


def test_literal_fact_has_priority():
    texts = ["Una cifra 10.", "La frase exacta con 10 y 20."]
    assert locate_page(texts, "La frase exacta con 10 y 20.") == 1


def test_all_numeric_tokens_can_locate_one_source_page():
    texts = [
        "Resumen 2024 con 68.2 por ciento.",
        "Gráfica 2021 49.7 57.2 y 2024 43.8 68.2.",
    ]
    fact = "De 49.7 en 2021 a 43.8 en 2024; de 57.2 a 68.2."
    assert locate_page(texts, fact) == 1


def test_ambiguous_or_missing_numbers_do_not_choose_a_page():
    assert locate_page(["2024 10", "2024 10"], "En 2024 fue 10") is None
    assert locate_page(["Sin la cifra"], "En 2024 fue 10") is None


def test_words_disambiguate_pages_with_the_same_numbers():
    texts = [
        "Gráfica 2024: 68.2 67.3 50.3 43.8",
        "En 2024, 68.2 apoyos gubernamentales, 67.3 seguir trabajando, "
        "50.3 pensión y 43.8 dinero familiar.",
    ]
    fact = (
        "En 2024, 68.2 apoyos gubernamentales, 67.3 seguir trabajando, "
        "50.3 pensión y 43.8 dinero familiar."
    )
    assert locate_page(texts, fact) == 1


def test_compact_numbers_disambiguate_equal_lexical_pages():
    texts = [
        "68.2 apoyos " + "contexto " * 20 + "67.3 trabajo 50.3 pensión 43.8 familia",
        "68.2 67.3 50.3 43.8 apoyos trabajo pensión familia",
    ]
    fact = "68.2 apoyos 67.3 trabajo 50.3 pensión 43.8 familia"
    assert locate_page(texts, fact) == 1


def test_numeric_band_chooses_one_compact_vertical_cluster():
    matches = {
        "18": [(0, 10, 2, 12), (0, 100, 2, 102)],
        "0.433": [(0, 92, 4, 94)],
        "102": [(0, 108, 3, 110)],
    }
    assert tight_numeric_band(matches) == (92, 110)


def test_numeric_band_rejects_equally_compact_clusters():
    matches = {"18": [(0, 10, 2, 12), (0, 30, 2, 32)], "20": [(0, 10, 2, 12), (0, 30, 2, 32)]}
    assert tight_numeric_band(matches) is None


def test_single_chart_value_prefers_lower_occurrence_when_requested():
    matches = {"7.9": [(0, 630, 10, 645), (400, 465, 420, 477)]}
    assert tight_numeric_band(matches, prefer_lower=True) == (465, 477)
