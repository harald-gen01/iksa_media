"""Cuadros verticales de los shorts vigentes: escenas generadas y datos dibujados.

Cada toma (imagen + cifra) queda como un cuadro fijo a la medida de la plataforma;
el armado los une con difuminados. Las fuentes son las de YouTube, sin modificarlas:
de las escenas, su prompt revisado; de los datos, su receta verificada.
"""

import hashlib
import json
from pathlib import Path

from PIL import Image

from produccion.domain.layout import contained_path
from produccion.integrations.production_render import png
from produccion.ramas.consumo import BranchBlocked
from produccion.ramas.cuadros import fill_frame, with_figure
from produccion.ramas.escenas import generate_scene
from produccion.ramas.graficas import bars, card, evidence
from produccion.ramas.guion import figure_number
from produccion.ramas.linea_tiempo import takes
from produccion.ramas.locucion import current_shorts
from produccion.storage.authorization import artifact_document

SCENE, EVIDENCE = "Escena realista", "Evidencia real"
KEY = "cuadros"


def youtube_visuals(project):
    """Visuales verificados de YouTube con su tipo, descripción, receta, prompt y archivo."""
    plan = artifact_document(project, project.active_visual_plan_id)["output"]["visuals"]
    plan = {v["visual_id"]: v for v in plan}
    assets = artifact_document(project, project.active_visual_assets_id)["resources"]
    return {
        a["visual_id"]: {
            "visual_id": a["visual_id"],
            "type": plan[a["visual_id"]]["type"],
            "description": plan[a["visual_id"]]["description"],
            "recipe": plan[a["visual_id"]]["render_recipe"],
            "prompt": a["prompt"],
            "path": str(Path(project.root) / a["target_path"]),
        }
        for a in assets
        if a["status"] == "verified" and a["visual_id"] in plan
    }


def keep(store, state, key, relative, kind, data):
    """Escribe solo si cambió; un archivo modificado por fuera detiene sin sobrescribir."""
    if key in state.artifacts and store.read(state, key) == data:
        return state
    return store.write(state, key, relative, kind, data)


def data_frame(plain, visual, take, fmt):
    if visual["type"] == EVIDENCE:
        return evidence(plain.copy(), Image.open(visual["path"]), fmt)
    recipe = visual["recipe"]
    if recipe is None:
        raise BranchBlocked("RECIPE_MISSING", f"{visual['visual_id']} no tiene receta.")
    if recipe["kind"] == "bars":
        highlight = figure_number(take.figure[0]) if take.figure else None
        return bars(plain.copy(), recipe, highlight, fmt)
    return card(plain.copy(), recipe, fmt)


def build_frames(store, state, platform, visuals, images=None, reviewer=None, root=None):
    """Devuelve (documento de cuadros, estado); repetir no vuelve a pagar escenas."""
    fmt = platform.format
    shorts_id, shorts = current_shorts(store, state)
    background = Path(state.profile.data_background)
    if not background.is_file():
        raise BranchBlocked("BACKGROUND_MISSING", f"No existe el fondo {background}.")
    plain = fill_frame(Image.open(background), fmt)
    intro = None
    if fmt.intro_seconds:
        card = Path(state.profile.intro_card)
        if not card.is_file():
            raise BranchBlocked("INTRO_MISSING", f"No existe la portada {card}.")
        data = png(fill_frame(Image.open(card), fmt))
        state = keep(store, state, "portada", "cuadros/portada.png", "short_frame", data)
        intro = {"path": "cuadros/portada.png", "sha256": state.artifacts["portada"].sha256}
    scenes, frames = {}, []
    for n, short in enumerate(shorts.shorts, 1):
        entries = []
        for k, take in enumerate(takes(short, fmt), 1):
            visual = visuals.get(take.visual_id)
            if visual is None:
                raise BranchBlocked("VISUAL_UNKNOWN", f"{take.visual_id} no está verificado.")
            if visual["type"] == SCENE:
                if take.visual_id not in scenes:
                    scenes[take.visual_id], state = generate_scene(
                        store, state, images, reviewer, visual, root
                    )
                path = contained_path(store.root(state), scenes[take.visual_id]["path"])
                base = fill_frame(Image.open(path), fmt)
            else:
                base = data_frame(plain, visual, take, fmt)
            name = f"short_{n:02d}_toma_{k:02d}"
            data = png(with_figure(base, take.figure, fmt))
            state = keep(store, state, name, f"cuadros/{name}.png", "short_frame", data)
            entries.append(
                {
                    "block": take.block,
                    "visual_id": take.visual_id,
                    "figure": take.figure[0] if take.figure else None,
                    "path": f"cuadros/{name}.png",
                    "sha256": state.artifacts[name].sha256,
                }
            )
        frames.append(entries)
    document = {
        "shorts_id": shorts_id,
        "shorts_sha256": state.artifacts[shorts_id].sha256,
        "background": {"path": str(background), "sha256": file_sha(background)},
        "intro": intro,
        "scenes": scenes,
        "shorts": frames,
    }
    data = json.dumps(document, ensure_ascii=False, indent=2).encode() + b"\n"
    return document, keep(store, state, KEY, "cuadros/cuadros.json", "frames_manifest", data)


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
