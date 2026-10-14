"""Vistas humanas derivadas; los JSON del agente siguen siendo canónicos."""


def host_view(output):
    sections = []
    for segment in (output.intro, *output.camera_segments, output.outro):
        cuts = ", ".join(segment.linked_cut_ids) or "Fuera de los cortes"
        sections.append(
            f"## {segment.segment_id}\n\n**Ubicación:** {cuts}\n\n"
            f"**Texto exacto hablado:**\n\n{segment.spoken_text}\n\n"
            f"**Duración estimada:** {segment.estimated_seconds} s\n\n"
            f"**Dirección para GeminiFlow:** {segment.framing}; {segment.tone}; "
            f"{segment.gesture}; {segment.environment}. Mantener literalmente el texto hablado.\n"
        )
    return (
        "# Segmentos del conductor\n\n"
        + "\n".join(sections)
        + (
            f"\n## Transiciones\n\n- Entrada al corte 1: {output.first_cut_transition}"
            f"\n- Salida del último corte: {output.last_cut_transition}\n"
        )
    )


def lyria_view(criteria):
    return "".join(f"- {line}\n" for line in criteria.lines())


def music_view(output):
    sections = []
    for scene in output.scenes:
        sections.append(
            f"## {scene.scene_id} — {scene.title}\n\n"
            f"Cortes: {', '.join(scene.cut_ids)}\n\n"
            f"- Función narrativa: {scene.narrative_purpose}\n"
            f"- Intención musical: {scene.intention}\n- Energía: {scene.energy}\n"
            f"- Tempo: {scene.tempo}\n- Instrumentación: {', '.join(scene.instrumentation)}\n"
            f"- Atmósfera: {scene.atmosphere}\n- Buscar: {', '.join(scene.search_terms)}\n"
            f"- Filtros: {', '.join(scene.filters)}\n- Evitar: {', '.join(scene.avoid)}\n"
            f"- Transición: {scene.transition_notes}\n- Nivel: {scene.relative_level}\n"
            f"- Bajo conductor: {'sí' if scene.continues_under_host else 'no'}\n\n"
            f"Para Lyria:\n\n{lyria_view(scene.lyria)}"
        )
    table = (
        "## Selección del usuario\n\n| Escena | Pista | Artista | Enlace | Atribución |\n"
        "| :--- | :--- | :--- | :--- | :--- |\n"
        + "".join(f"| {scene.scene_id} |  |  |  |  |\n" for scene in output.scenes)
    )
    return "# Guía musical\n\n" + "\n".join(sections) + "\n" + table


def packaging_view(output):
    options = [("Principal", output.primary)] + [
        (f"Alternativa {i}", option) for i, option in enumerate(output.alternatives, 1)
    ]
    sections = [f"# Empaque de YouTube\n\n**Promesa central:** {output.central_promise}\n"]
    for label, option in options:
        sections.append(
            f"## {label}\n\n- Título: {option.title}\n- Texto de miniatura: "
            f"{option.thumbnail_text}\n- Composición: {option.thumbnail_spec}\n"
            f"- Complementariedad: {option.complementarity}\n"
            f"- Defensa factual: {option.factual_defense}\n"
        )
    return "\n".join(sections)


def metadata_view(output):
    chapters = "\n".join(f"- {c.timestamp} {c.title}" for c in output.chapters) or "Pendientes"
    notes = "\n".join(f"- {note}" for note in output.upload_notes) or "- Ninguna"
    return (
        f"# Metadatos de YouTube\n\n## Descripción\n\n{output.description}\n\n"
        f"## Hashtags\n\n{' '.join(output.hashtags)}\n\n"
        f"## Etiquetas\n\n{', '.join(output.tags)}\n\n"
        f"## Capítulos\n\n{chapters}\n\n## Notas de carga\n\n{notes}\n"
    )


def render(role, output):
    return {
        "host_segments_writer": host_view,
        "music_producer": music_view,
        "packaging_producer": packaging_view,
        "metadata_producer": metadata_view,
    }[role](output)
