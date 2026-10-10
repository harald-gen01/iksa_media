"""Guía legible de escenas y cortes del video base para colocar la música."""

from produccion.domain.video_assembly import FPS, timecode

MOTION = {"static": "fija", "zoom_in": "acercamiento", "zoom_out": "alejamiento"}


def scenes_guide(manifest):
    lines = [
        "# Escenas del video base",
        "",
        f"Video: `{manifest.output_path}` · duración {timecode(manifest.duration_seconds)}",
        "",
        "Para añadir música, guarda una pista por escena con el nombre indicado y vuelve a",
        "ejecutar `produccion video ensamblar`. La pista se repite si es más corta que la",
        "escena, queda atenuada bajo la voz y termina con un desvanecimiento. Una escena sin",
        "archivo queda sin música.",
        "",
        "| Escena | Inicio | Fin | Archivo de la pista | Atmósfera |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for scene in manifest.scenes:
        lines.append(
            f"| {scene.number} | {timecode(scene.start_seconds)} | {timecode(scene.end_seconds)} "
            f"| `07_musica/{scene.scene_id}_pista.mp3` | {scene.atmosphere} |"
        )
    lines += ["", "## Cortes", "", "| Corte | Inicio | Duración | Visual | Movimiento |",
              "| :--- | :--- | :--- | :--- | :--- |"]
    for segment in manifest.segments:
        lines.append(
            f"| {segment.cut_id} | {timecode(segment.start_seconds)} "
            f"| {segment.frames / FPS:.2f} s | {segment.visual_id} | {MOTION[segment.motion]} |"
        )
    return "\n".join(lines) + "\n"
