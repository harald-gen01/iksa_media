"""Paquetes documentales atómicos dentro de la raíz exclusiva del proyecto."""

from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from produccion.domain.document_evidence import DocumentSource, EvidenceFile
from produccion.domain.layout import contained_path
from produccion.integrations.browser_fetch import BrowserRenderer, extract_html_source
from produccion.integrations.pdf_extract import extract_pdf
from produccion.integrations.source_fetch import SourceFetcher
from produccion.storage.files import atomic_write, sync_directory
from produccion.storage.project_store import digest


def read_verified(root, ref):
    path = contained_path(root, ref.path)
    if path.stat().st_size != ref.size:
        raise ValueError("SOURCE_SIZE_CHANGED")
    data = path.read_bytes()
    if digest(data) != ref.sha256:
        raise ValueError("SOURCE_HASH_CHANGED")
    return data


def snapshot(
    root, brief_sha, source, fetcher=None, *, supplied=None, supplied_mime=None, provided_by=None,
    facts=(), renderer=None,
):
    identity = brief_sha + "\n" + source.source_id + "\n" + source.url
    key = digest(identity.encode())
    parent = contained_path(root, "01_investigacion/fuentes")
    parent.mkdir(exist_ok=True)
    destination = contained_path(root, f"01_investigacion/fuentes/{key}")
    metadata = contained_path(root, f"01_investigacion/fuentes/{key}/snapshot.json")
    if destination.exists():
        saved = DocumentSource.model_validate_json(metadata.read_bytes())
        if (saved.url, saved.source_id) != (source.url, source.source_id):
            raise ValueError("SOURCE_IDENTITY_CHANGED")
        for ref in saved.files:
            read_verified(root, ref)
        if supplied is not None:
            original = next(f for f in saved.files if f.kind == "original")
            if original.sha256 != digest(supplied):
                key = digest((identity + "\nmanual\n" + digest(supplied)).encode())
                destination = contained_path(root, f"01_investigacion/fuentes/{key}")
                metadata = contained_path(root, f"{destination.relative_to(root)}/snapshot.json")
            else:
                return saved, metadata
        else:
            return saved, metadata
    if destination.exists():
        saved = DocumentSource.model_validate_json(metadata.read_bytes())
        if (saved.url, saved.source_id) != (source.url, source.source_id):
            raise ValueError("SOURCE_IDENTITY_CHANGED")
        for ref in saved.files:
            read_verified(root, ref)
        return saved, metadata
    if supplied is None:
        data, mime = (fetcher or SourceFetcher()).fetch(source.url, document_only=True)
    else:
        if not provided_by or not provided_by.strip():
            raise ValueError("SOURCE_MANUAL_AUTHOR_REQUIRED")
        data, mime = supplied, supplied_mime or "application/pdf"
    if not data or len(data) > 20_000_000 or mime not in ("application/pdf", "text/html"):
        raise ValueError("SOURCE_TYPE_INVALID")
    if mime == "application/pdf" and not data.startswith(b"%PDF-"):
        raise ValueError("SOURCE_PDF_REQUIRED")
    original_name = "original.pdf" if mime == "application/pdf" else "original.html"
    # Publicar original y derivados juntos; un paquete incompleto nunca se reutiliza.
    with TemporaryDirectory(prefix=".snapshot-", dir=parent) as temporary:
        staging = Path(temporary)
        atomic_write(staging / original_name, data)
        rendered = False
        if mime == "application/pdf":
            pages, derived = extract_pdf(staging / original_name, facts)
        else:
            # El navegador solo actúa sobre una descarga real hecha con el transporte por defecto.
            if renderer is None and supplied is None and fetcher is None:
                renderer = BrowserRenderer()
            pages, derived, rendered = extract_html_source(data, source.url, renderer, facts)
        header = f"# Fuente documental\n\nURL: {source.url}\nSHA-256: {digest(data)}\n\n"
        derived["contenido.md"] = header.encode() + derived["contenido.md"]
        refs = []
        for name, content in {original_name: data, **derived}.items():
            if name != original_name:
                atomic_write(staging / name, content)
            kind = (
                "original"
                if name == original_name
                else "markdown"
                if name.endswith(".md")
                else "page"
            )
            refs.append(
                EvidenceFile(
                    path=f"01_investigacion/fuentes/{key}/{name}",
                    sha256=digest(content),
                    size=len(content),
                    kind=kind,
                    page=int(name[7:-4]) if kind == "page" else None,
                )
            )
        saved = DocumentSource(
            url=source.url,
            source_id=source.source_id,
            accessed_at=datetime.now(timezone.utc).isoformat(),
            pages=pages,
            files=refs,
            mime_type=mime,
            acquisition="manual" if supplied is not None else "browser" if rendered else "download",
            provided_by=provided_by,
        )
        atomic_write(staging / "snapshot.json", saved.model_dump_json(indent=2).encode())
        staging.rename(destination)
        sync_directory(parent)
    return saved, metadata
