"""Instrucciones comerciales sin convertir pendientes humanos en aprobaciones."""

from produccion.storage.authorization import artifact_document


def editing_guide(state, base):
    if state.workflow_mode != "comercial_automatico":
        return base
    promotion = artifact_document(state, state.active_promotion_id)
    notice = (
        "SIMULACIÓN DE PRUEBA: no publicar este material.\n\n"
        if promotion.get("execution", "simulated") == "simulated"
        else ""
    )
    return (
        notice
        + base
        + (
            "\n## Entrega comercial verificada\n\n"
            "El guion tiene promoción técnica y cada entregable tiene revisión vigente. "
            "Esto no constituye aprobación humana del guion o de la miniatura.\n\n"
            "Puedes usar la narración continua o los cortes, siempre en orden. "
            "Consulta los informes y fuentes incluidos en 10_manifiestos/. "
            "Los pendientes de inventario.json son exclusivamente videos del conductor "
            "y pistas musicales; no se generaron ni descargaron por cuenta propia.\n"
        )
    )
