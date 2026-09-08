import hashlib
import json

from produccion.domain.models import Record


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def fingerprint(value: Record | dict) -> str:
    data = value.model_dump(mode="json") if isinstance(value, Record) else value
    return content_hash(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
