"""Consultar evidencia y registrar aportes manuales sin consumo de modelos."""

import json
from typing import Annotated

import typer

from produccion.domain.document_evidence import DocumentSource
from produccion.domain.layout import contained_path
from produccion.orchestration.document_import import contributable_sources, import_pdf
from produccion.project_cli import RootOption, user_errors
from produccion.storage.document_snapshots import read_verified
from produccion.storage.project_store import ProjectStore, digest

sources_app = typer.Typer(no_args_is_help=True)


@sources_app.command("estado")
def status(ruta: RootOption):
    """Lista fuentes aprobadas y snapshots locales; no descarga ni modifica."""
    with user_errors():
        state, issues = ProjectStore().verify(ruta)
        if issues:
            raise ValueError("SOURCE_PROJECT_INTEGRITY")
        brief, sources, _ = contributable_sources(state)
        items = []
        for source in sources:
            key = digest((brief.sha256 + "\n" + source.source_id + "\n" + source.url).encode())
            metadata = contained_path(state.root, f"01_investigacion/fuentes/{key}/snapshot.json")
            label = "SIN_SNAPSHOT"
            if metadata.exists():
                document = DocumentSource.model_validate_json(metadata.read_bytes())
                if (document.source_id, document.url) != (source.source_id, source.url):
                    raise ValueError("SOURCE_IDENTITY_CHANGED")
                for ref in document.files:
                    read_verified(state.root, ref)
                label = "APORTE_MANUAL" if document.acquisition == "manual" else "DESCARGADA"
            items.append(dict(source_id=source.source_id, url=source.url, status=label))
        typer.echo(json.dumps(dict(brief_sha256=brief.sha256, sources=items), ensure_ascii=False))
        typer.echo(
            "Si la descarga falló, puedes aportar el PDF original de la URL aprobada en "
            "01_investigacion/aportes/ y registrarlo con fuentes aportar --help. "
            "SIN_SNAPSHOT no demuestra que una URL sea inaccesible."
        )


@sources_app.command("aportar")
def contribute(
    ruta: RootOption,
    fuente: Annotated[str, typer.Option("--fuente")],
    brief_sha256: Annotated[str, typer.Option("--brief-sha256")],
    archivo: Annotated[str, typer.Option("--archivo", help="Ruta relativa dentro de aportes.")],
    sha256: Annotated[str, typer.Option("--sha256")],
    aportado_por: Annotated[str, typer.Option("--aportado-por")],
    confirmar_origen: Annotated[bool, typer.Option("--confirmar-origen")] = False,
):
    """Declara que el PDF fue obtenido de la URL aprobada; no aprueba hechos."""
    with user_errors():
        if not confirmar_origen:
            raise ValueError(
                "Confirma que obtuviste el archivo de la URL aprobada: --confirmar-origen."
            )
        state = import_pdf(
            ProjectStore(),
            ruta,
            source_id=fuente,
            brief_sha256=brief_sha256,
            file=archivo,
            sha256=sha256,
            provided_by=aportado_por,
        )
        typer.echo(
            f"Aporte registrado con hash. Revisión {state.revision}. Origen declarado por usuario."
        )
        typer.echo(
            "Reanuda tu ejecución habitual; en flujo automatico usa --reintentar-seguro "
            "si existe un bloqueo. No se realizó ninguna llamada de modelo."
        )
