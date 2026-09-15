"""Leer una única edición de texto y conservar el original recuperable."""

import json

from produccion.agents.contracts import ScriptOutput
from produccion.domain.layout import contained_path
from produccion.storage.project_store import digest


def amendment_input(state, issues):
    keys = [state.active_script_id + "_lectura"]
    if state.workflow_mode == "comercial_automatico" and state.active_promotion_id:
        keys.append(f"guion_aprobado_v{state.script_version:03d}")
    modified = []
    for key in keys:
        ref = state.artifacts[key]
        expected = f"Archivo modificado: {ref.path} ({ref.producer})"
        if expected in issues:
            modified.append((key, expected))
    if len(modified) != 1:
        raise ValueError("La enmienda requiere modificar únicamente un TXT vigente.")
    key, expected = modified[0]
    if any(
        issue != expected and not issue.startswith("Autorización comercial inválida:")
        for issue in issues
    ):
        raise ValueError("Hay cambios adicionales; sólo se admite el TXT vigente.")
    display = state.artifacts[key]
    path = contained_path(state.root, display.path)
    edited = path.read_bytes()
    script = ScriptOutput(script=edited.decode("utf-8").removesuffix("\n")).script
    source = state.artifacts[state.active_script_id]
    doc = json.loads(contained_path(state.root, source.path).read_text(encoding="utf-8"))
    original = ScriptOutput.model_validate(doc["output"]).script.encode() + b"\n"
    if digest(original) != display.sha256:
        raise ValueError("La versión canónica previa no permite restaurar el TXT.")
    return path, edited, script, original
