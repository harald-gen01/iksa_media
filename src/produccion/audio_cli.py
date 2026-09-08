"""Preflight visible y confirmación humana del consumo de audio."""

from enum import StrEnum
from typing import Annotated

import typer

from produccion.agents.registry import AgentRegistry
from produccion.config import Settings, system_root
from produccion.domain.fingerprints import fingerprint
from produccion.integrations.elevenlabs import ElevenLabsSynthesizer, SimulatedSynthesizer
from produccion.orchestration.audio import AudioCoordinator
from produccion.orchestration.audio_join import AudioJoiner
from produccion.project_cli import RootOption, show, user_errors
from produccion.storage.audio_review_store import AudioReviewStore

audio_app = typer.Typer(no_args_is_help=True)


class SynthChoice(StrEnum):
    simulated = "simulado"
    elevenlabs = "elevenlabs"


SynthOption = Annotated[SynthChoice, typer.Option("--sintetizador")]
RetryOption = Annotated[list[str] | None, typer.Option("--reintentar-corte")]


def synthesizer(choice):
    if choice == SynthChoice.elevenlabs:
        return ElevenLabsSynthesizer(Settings.load(system_root()))
    return SimulatedSynthesizer()


def display(preflight):
    typer.echo(f"Sintetizador: {preflight.backend} | Lote SHA-256: {preflight.batch_sha256}")
    if preflight.backend == "simulated":
        typer.echo("SIMULACIÓN: archivos silenciosos de prueba, sin narración ni consumo.")
    typer.echo(
        f"Voz/configuración: {preflight.voice.model_dump() if preflight.voice else 'pendiente'}"
    )
    typer.echo(
        f"Cortes: {preflight.total_cuts} | Caracteres totales: {preflight.total_characters}\n"
        f"Terminados: {len(preflight.complete_cuts)} | Pendientes: {len(preflight.pending_files)}\n"
        f"Nuevas llamadas: {len(preflight.call_files)} | "
        f"Caracteres a enviar: {preflight.call_characters}"
    )
    for path in preflight.pending_files:
        typer.echo(f"Pendiente: {path}")
    if preflight.recoverable_cuts:
        typer.echo(f"Recuperación local: {', '.join(preflight.recoverable_cuts)}")
    if preflight.unknown_cuts:
        typer.echo(f"UNKNOWN_EXTERNAL_RESULT: {', '.join(preflight.unknown_cuts)}")
    for blocker in preflight.blockers:
        typer.echo(blocker)


@audio_app.command("preflight")
def prepare_audio(ruta: RootOption, sintetizador: SynthOption = SynthChoice.simulated):
    """Prepara el manifiesto de pendientes; no llama a ElevenLabs."""
    with user_errors():
        coordinator = AudioCoordinator(AgentRegistry(system_root()))
        synth = synthesizer(sintetizador)
        state = coordinator.prepare(ruta, synth)
        display(coordinator.preflight(ruta, synth))
        typer.echo(f"Manifiesto: {state.root / state.artifacts[state.active_audio_id].path}")


@audio_app.command("generar")
def generate_audio(
    ruta: RootOption,
    sintetizador: SynthOption = SynthChoice.simulated,
    reintentar_corte: RetryOption = None,
    por: Annotated[str, typer.Option("--por")] = "usuario",
):
    """Sintetiza pendientes autorizados y recupera respuestas ya recibidas."""
    with user_errors():
        coordinator = AudioCoordinator(AgentRegistry(system_root()))
        synth = synthesizer(sintetizador)
        retry = reintentar_corte or []
        state = coordinator.prepare(ruta, synth)
        preflight = coordinator.preflight(ruta, synth, retry_cuts=retry)
        display(preflight)
        if preflight.call_files and not preflight.blockers and not preflight.authorized:
            if not typer.confirm(
                "¿Autorizas el consumo de este lote de ElevenLabs?", default=False
            ):
                typer.echo("Sin autorización; no se llamó al servicio.")
                return
            coordinator.authorize(
                ruta, synth, state.revision, fingerprint(preflight), por, retry_cuts=retry
            )
        state = coordinator.run(ruta, synth, retry_cuts=retry)
        show(state)
        report = coordinator.report(ruta)
        typer.echo(report.department_status)
        if any(p.startswith("Audio:") for p in report.pending):
            typer.echo(
                "Revisa los pendientes; los resultados inciertos requieren --reintentar-corte."
            )
            raise typer.Exit(1)


@audio_app.command("unir")
def join_audio(ruta: RootOption):
    """Crea una narración continua adicional sin recodificar los cortes."""
    with user_errors():
        state, result = AudioJoiner().join(ruta)
        show(state)
        typer.echo(f"Narración: {state.root / result.output_path}")
        typer.echo(f"Duración: {result.duration_seconds:.3f} s | Modo: {result.mode}")


@audio_app.command("aprobar-union")
def approve_joined_audio(
    ruta: RootOption,
    confirmar: Annotated[bool, typer.Option("--confirmar")] = False,
):
    """Registra la escucha humana de la unión vigente sin modificar el MP3."""
    with user_errors():
        if not confirmar:
            raise ValueError("La validación auditiva exige --confirmar.")
        state = AudioReviewStore().approve(ruta)
        show(state)
        typer.echo("Narración continua validada por el usuario y ligada a su hash.")
