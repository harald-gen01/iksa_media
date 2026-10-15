"""Cuando se caen fuentes, el investigador recibe qué hechos de su brief quedaron sin fuente."""

from produccion.agents.contracts import ResearchOutput
from produccion.orchestration.research_report import ACTION, facts_at_risk, feedback

FALLEN = "https://bloqueado.example.com/indice.pdf"
ALIVE = "https://vivo.example.com/estudio.pdf"


def fact(statement, *source_ids):
    return {
        "statement": statement,
        "meaning": "Importa para la historia.",
        "source_ids": list(source_ids),
        "category": "hecho",
        "as_of": "2026-08-31",
    }


def brief():
    source = {"title": "Fuente", "primary": True, "accessed_on": "2026-10-14"}
    return ResearchOutput(
        tema="Ciclos",
        anomalia="Ciclos",
        por_que_importa_ahora="Ciclos",
        conflicto_posible="Ciclos",
        que_esta_en_juego="Ciclos",
        datos_brutales=[
            fact("El índice subió desde octubre de 2022.", "F1"),
            fact("El dato con dos fuentes sigue en pie.", "F1", "F2"),
            *[fact(f"Dato del estudio {n}.", "F2") for n in range(3)],
        ],
        hechos_sorprendentes={"findings": [fact("Hallazgo del estudio.", "F2")],
                              "most_surprising": "Hallazgo"},
        contradicciones=[fact("La caída de abril se recuperó.", "F1")],
        fuentes=[
            {**source, "source_id": "F1", "url": FALLEN, "published_on": "2026-09"},
            {**source, "source_id": "F2", "url": ALIVE, "published_on": "2025"},
        ],
        limites=[
            {"statement": "No hay fecha del próximo techo.", "kind": "sin_evidencia",
             "source_ids": []},
            {"statement": "La serie llega a agosto de 2026.", "kind": "hecho",
             "source_ids": ["F1"]},
        ],
        protagonistas=[{"entity": "S&P 500", "facts": [fact("Tiene 500 empresas.", "F2")]}],
    ).model_dump(mode="json")


def test_only_facts_that_lost_every_source_are_at_risk():
    at_risk = facts_at_risk(brief(), {FALLEN: "SOURCE_HTTP_STATUS_403"})
    assert [item["statement"] for item in at_risk] == [
        "El índice subió desde octubre de 2022.",
        "La caída de abril se recuperó.",
        "La serie llega a agosto de 2026.",
    ]
    assert all(item["source_ids"] == ["F1"] for item in at_risk)
    # Los límites sin_evidencia no citan fuentes y nunca están en riesgo.
    assert facts_at_risk(brief(), {}) == []


def test_the_diagnostic_carries_the_facts_and_asks_to_resource_or_declare_them():
    reasons = {FALLEN + "/": "SOURCE_HTTP_STATUS_403"}
    report = feedback(None, reasons, observed={ALIVE}, brief=brief())
    assert len(report["facts_at_risk"]) == 3 and "facts_at_risk" in ACTION
    assert feedback(None, reasons, observed={ALIVE})["facts_at_risk"] == []
