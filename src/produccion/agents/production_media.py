"""Adjuntos multimodales exactos, verificados dentro de la raíz autorizada."""

import hashlib
import json

from google.genai import types

from produccion.domain.layout import contained_path
from produccion.domain.production_review import ProductionReviewInput


def review_contents(request, root):
    data = ProductionReviewInput.model_validate(request.input)
    parts = [
        types.Part.from_text(
            text=json.dumps(
                {
                    "channel_profile": request.channel.model_dump(mode="json"),
                    "material": data.material,
                    "context": data.context,
                },
                ensure_ascii=False,
            )
        )
    ]
    return parts + media_parts(data, root)


def media_parts(data, root):
    parts, total = [], 0
    for media in data.media:
        if root is None:
            raise ValueError("La revisión multimodal requiere raíz de proyecto.")
        path = contained_path(root, media.path)
        total += path.stat().st_size
        if total > 12_000_000:
            raise ValueError("El adjunto supera el límite local de revisión.")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != media.sha256:
            raise ValueError("El adjunto cambió después de preparar la revisión.")
        parts.append(types.Part.from_bytes(data=raw, mime_type=media.mime_type))
    return parts
