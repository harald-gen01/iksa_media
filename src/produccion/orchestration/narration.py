"""Texto que dice la voz en cada corte, para cotejar un visual con su narración."""

from produccion.storage.authorization import artifact_document


def narration(state, cut_ids=None):
    """Devuelve {corte: texto} de todos los cortes vigentes o solo de los indicados."""
    if not state.active_cuts_id:
        return {}
    cuts = artifact_document(state, state.active_cuts_id)["cuts"]
    return {
        c["cut_id"]: c["text"].strip() for c in cuts if cut_ids is None or c["cut_id"] in cut_ids
    }
