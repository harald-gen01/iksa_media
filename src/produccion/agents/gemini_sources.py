"""Extraer solo procedencia aprobada del candidato cuya salida se valida."""

from produccion.domain.source_retrieval import SourceRetrieval


def retrieve_sources(candidate, allowed):
    records = {}
    metadata = candidate.url_context_metadata
    for item in metadata.url_metadata or [] if metadata else []:
        if item.retrieved_url not in allowed:
            continue
        status = {
            "URL_RETRIEVAL_STATUS_SUCCESS": "retrieved",
            "URL_RETRIEVAL_STATUS_ERROR": "failed",
            "URL_RETRIEVAL_STATUS_UNSAFE": "unsafe",
            "URL_RETRIEVAL_STATUS_PAYWALL": "paywall",
        }.get(item.url_retrieval_status, "unknown")
        if records.get(item.retrieved_url) not in ("failed", "unsafe", "paywall", "unknown"):
            records[item.retrieved_url] = status
    grounding = candidate.grounding_metadata
    chunks = grounding.grounding_chunks or [] if grounding else []
    supports = grounding.grounding_supports or [] if grounding else []
    for support in supports:
        for index in support.grounding_chunk_indices or []:
            if 0 <= index < len(chunks) and chunks[index].web:
                url = chunks[index].web.uri
                if url in allowed:
                    records.setdefault(url, "cited")
    return [SourceRetrieval(url=url, status=status) for url, status in sorted(records.items())]
