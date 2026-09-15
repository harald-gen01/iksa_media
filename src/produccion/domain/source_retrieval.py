"""Evidencia de transporte normalizada, distinta de URLs declaradas por el modelo."""

from typing import Literal
from urllib.parse import urlsplit

from pydantic import field_validator

from produccion.domain.models import Record, Text


class SourceRetrieval(Record):
    url: Text
    status: Literal["retrieved", "cited", "failed", "unsafe", "paywall", "unknown"]

    @field_validator("url")
    @classmethod
    def public_url(cls, value):
        parsed = urlsplit(value)
        if parsed.scheme not in ("https", "http") or not parsed.hostname or parsed.username:
            raise ValueError("URL de procedencia inválida.")
        return value
