"""Adjuntar al revisor el original exacto, nunca una recreación documental."""

from produccion.domain.production_review import ReviewMedia
from produccion.storage.authorization import artifact_document


def source_media(state, resource):
    receipt = resource["receipt"]
    if resource["acquisition"] != "source_only" or receipt["simulated"]:
        return [], {}
    document = artifact_document(state, receipt["origin"])
    key = receipt["origin"].removesuffix("_recibo") + "_origen"
    ref = state.artifacts[key]
    media = ReviewMedia(
        path=ref.path, sha256=ref.sha256, mime_type=document["details"]["mime_type"]
    )
    return [media], {"source": document["details"], "source_sha256": ref.sha256}
