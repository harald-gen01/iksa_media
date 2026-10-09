"""No confundir valores, subcadenas ni apariciones de la misma cifra."""

import pytest

from produccion.orchestration.claim_coverage import uncovered_numbers


@pytest.mark.parametrize(
    "script,excerpts,missing",
    [
        ("Subió 12; antes fueron 312.", ["antes fueron 312"], ["12"]),
        ("Subió 12; bajó 12.", ["Subió 12"], ["12"]),
        ("Costó 12.5 millones.", ["Costó 12"], ["12.5"]),
        ("Costó 1,200.50 millones.", ["Costó 1,200.50"], []),
        ("Hubo 12. Luego 3.", ["Hubo 12", "Luego 3"], []),
        ("Hubo 12.\n\nLuego 3.", ["Hubo 12. Luego 3."], []),
    ],
)
def test_each_complete_numeric_occurrence_is_mapped(script, excerpts, missing):
    assert uncovered_numbers(script, excerpts) == missing
