"""Salidas ficticias deterministas para aceptar el flujo del Hito 7 sin APIs."""

import json

from produccion.domain.cuts import CutManifest
from produccion.domain.hito7 import (
    HostOutput,
    MetadataOutput,
    MusicOutput,
    PackagingOutput,
    ProductionInput,
)


def cuts(payload):
    data = ProductionInput.model_validate(payload)
    return CutManifest.model_validate(json.loads(data.cuts.content)).cuts


def host(payload):
    items = cuts(payload)
    common = dict(
        tone="Natural e intrigante (SIMULACIÓN)",
        framing="Plano medio horizontal 16:9",
        gesture="Mirada a cámara y gesto sereno",
        environment="Estudio sobrio; material ficticio de prueba",
    )
    camera = []
    if len(items) > 2:
        camera.append(
            dict(
                segment_id="camara_001",
                kind="camera",
                linked_cut_ids=[items[len(items) // 2].cut_id],
                spoken_text="SIMULACIÓN: pausa personal para conectar las dos partes.",
                estimated_seconds=7,
                **common,
            )
        )
    return HostOutput(
        intro=dict(
            segment_id="intro_001",
            kind="intro",
            linked_cut_ids=[],
            spoken_text="SIMULACIÓN: hoy vamos a probar cómo abre esta historia. Acompáñame.",
            estimated_seconds=10,
            image_prompt="SIMULACIÓN: calle tranquila al amanecer, sin personas ni texto.",
            **common,
        ),
        camera_segments=camera,
        outro=dict(
            segment_id="outro_001",
            kind="outro",
            linked_cut_ids=[],
            spoken_text="SIMULACIÓN: conclusión ficticia para probar el motor. Seguimos.",
            estimated_seconds=10,
            image_prompt="SIMULACIÓN: ventana iluminada al anochecer, sin personas ni texto.",
            **common,
        ),
        first_cut_transition="Entrar al primer corte sin repetir su apertura.",
        last_cut_transition="Dejar terminar el último corte antes de la reflexión.",
    )


def music(payload):
    items = cuts(payload)
    groups = [items] if len(items) < 3 else [items[: len(items) // 2], items[len(items) // 2 :]]
    return MusicOutput(
        scenes=[
            dict(
                scene_id=f"escena_{number:03d}",
                title=f"Escena simulada {number}",
                cut_ids=[cut.cut_id for cut in group],
                narrative_purpose="SIMULACIÓN: desarrollar una unidad narrativa continua.",
                intention="SIMULACIÓN: sostener la progresión narrativa sin exagerarla.",
                energy="Media y contenida",
                tempo="80–100 BPM aproximados",
                instrumentation=["Piano discreto", "Textura electrónica suave"],
                atmosphere="Documental financiero sobrio",
                search_terms=["documentary", "business", "subtle tension"],
                filters=["Biblioteca de audio de YouTube", "Instrumental"],
                avoid=["Épica exagerada", "Percusión invasiva"],
                transition_notes="Fundido suave hacia la escena siguiente.",
                relative_level="Bajo la voz; nunca competir con ella.",
                continues_under_host=number in (1, len(groups)),
                lyria=dict(
                    genre=["Cinematic"],
                    mood=["Tense", "Ominous"],
                    intensity="low",
                    instrumentation=["sparse piano", "soft electronic texture"],
                    tempo="around 90 BPM",
                    style="SIMULATION: restrained documentary underscore",
                    atmosphere="sober financial documentary",
                    energy="medium and contained",
                    avoid=["exaggerated epic brass", "invasive percussion"],
                ),
            )
            for number, group in enumerate(groups, 1)
        ]
    )


def packaging(_payload):
    def option(number):
        return dict(
            title=f"SIMULACIÓN: la pregunta financiera que cambia todo {number}",
            thumbnail_text=f"¿QUÉ PASÓ? {number}",
            thumbnail_elements=["Pregunta", "Gráfica", "Texto"],
            thumbnail_spec="Composición 16:9 ficticia; recurso visual aún pendiente.",
            complementarity="El título plantea contexto y la miniatura abre curiosidad.",
            factual_defense="Propuesta ficticia limitada al material de prueba.",
        )

    return PackagingOutput(
        central_promise="SIMULACIÓN: entender una anomalía financiera ficticia.",
        primary=option(1),
        alternatives=[option(2), option(3)],
    )


def metadata(_payload):
    return MetadataOutput(
        description=(
            "SIMULACIÓN: descripción ficticia para probar la carga, no publicar. Resume el "
            "gancho, el tema y la pregunta central de un video de prueba local, con la "
            "longitud acordada para la descripción, sin hashtags ni datos reales del canal."
        ),
        hashtags=["#Simulacion", "#PruebaLocal"],
        tags=["simulación", "prueba local"],
        chapters=[],
        upload_notes=["No publicar: salida simulada.", "Agregar capítulos tras editar."],
    )


def result(agent_id, payload):
    return {
        "host_segments_writer": host,
        "music_producer": music,
        "packaging_producer": packaging,
        "metadata_producer": metadata,
    }[agent_id](payload)
