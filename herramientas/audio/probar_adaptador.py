"""Prueba manual acotada del adaptador nuevo; no ejecuta el flujo editorial."""

import argparse
from pathlib import Path

from produccion.agents.registry import AgentRegistry
from produccion.config import Settings, system_root
from produccion.diagnostics.audio_probe import run_probe
from produccion.integrations.elevenlabs import ElevenLabsSynthesizer


def confirm(view):
    print(f"PRUEBA TÉCNICA: {view.total_cuts} corte; {view.total_characters} caracteres.")
    print(f"Modelo: {view.voice.model_id} | Formato: {view.voice.output_format}")
    print(f"Lote SHA-256: {view.batch_sha256}")
    return input("¿Autorizas una única llamada a ElevenLabs? (s/n): ").strip().lower() == "s"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--por", required=True)
    parser.add_argument("--interrumpir-tras-respuesta", action="store_true")
    args = parser.parse_args()
    try:
        root = system_root()
        status, result = run_probe(
            args.entrada,
            args.salida,
            ElevenLabsSynthesizer(Settings.load(root)),
            AgentRegistry(root).instruction_hash("audio_producer"),
            args.por,
            confirm,
            interrupt=args.interrumpir_tras_respuesta,
        )
    except Exception:
        print("Prueba detenida. Revisa configuración, entrada e intento; no reintentes consumo.")
        return 1
    print(status)
    if result:
        print(f"Audio: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
