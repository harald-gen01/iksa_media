"""Snapshots y derivados documentales verificables por proyecto y brief."""

from typing import Literal

from pydantic import Field

from produccion.domain.models import Digest, Record, Text

SOURCE_INPUT_LIMIT = 14_000_000


class EvidenceFile(Record):
    path: Text
    sha256: Digest
    size: int = Field(gt=0, le=20_000_000)
    kind: Literal["original", "markdown", "page"]
    page: int | None = Field(default=None, ge=1, le=1000)


class DocumentSource(Record):
    url: Text
    source_id: Text
    accessed_at: Text
    pages: int = Field(ge=0, le=100)
    files: list[EvidenceFile] = Field(min_length=2, max_length=102)
    mime_type: Literal["application/pdf", "text/html"] = "application/pdf"
    acquisition: Literal["download", "manual", "browser"] = "download"
    provided_by: Text | None = None


class DocumentEvidence(Record):
    schema_version: Literal[1] = 1
    processor: Literal["pdfium-pages-v1", "documents-v2"] = "pdfium-pages-v1"
    project_id: Text
    brief_id: Text
    brief_sha256: Digest
    sources: list[DocumentSource] = Field(min_length=1, max_length=20)
