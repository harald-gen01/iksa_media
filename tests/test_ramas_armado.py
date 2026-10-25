"""Armado: cuadros con difuminados, voz en su segundo y música; repetir no re-renderiza."""

import io
import json
import subprocess

import pytest
from PIL import Image
from test_ramas import branch, one_short

from produccion.domain.states import WorkflowState
from produccion.domain.video_assembly import FPS
from produccion.integrations.ffmpeg import FFmpeg
from produccion.ramas.armado import assemble_shorts
from produccion.ramas.consumo import BranchBlocked
from produccion.ramas.contratos import ShortsOutput
from produccion.ramas.guion_entrega import save_shorts
from produccion.ramas.perfil import load_branch_profile


def tone(path, seconds, frequency):
    media = FFmpeg()
    source = f"sine=frequency={frequency}:duration={seconds}"
    media.execute([media.executable, "-y", "-f", "lavfi", "-i", source, "-f", "mp3", str(path)])


def png(color):
    buffer = io.BytesIO()
    Image.new("RGB", (1080, 1920), color).save(buffer, format="PNG")
    return buffer.getvalue()


class Idle:
    def voice(self, *args):
        raise AssertionError("No debe volver a armar.")

    render = loudness = voice


def test_assembly_places_voice_and_music_and_never_renders_twice(tmp_path):
    platform, canal, project, store = branch(tmp_path)
    project.stage = WorkflowState.READY_FOR_EDIT
    state = store.open(
        project, platform, *load_branch_profile(canal, platform, project.channel_id), "real"
    )
    short = one_short("40%", "40% del total")
    short["blocks"][1]["visual_ids"] = ["v2"]
    state = save_shorts(store, state, ShortsOutput.model_validate({"shorts": [short]}))
    shorts_id = next(k for k, a in state.artifacts.items() if a.kind == "shorts")
    root, frames, blocks = store.root(state), [], {}
    (root / "voz").mkdir()
    for n, block in enumerate(platform.format.blocks):
        path = f"voz/short_01_{block}.mp3"
        tone(root / path, 0.6, 300 + 100 * n)
        sha = store.write(state, block, path, "short_voice", (root / path).read_bytes())
        blocks[f"short_01_{block}"] = {
            "path": path,
            "sha256": sha.artifacts[block].sha256,
            "duration_seconds": 0.6,
        }
        state = store.write(state, f"c{n}", f"cuadros/{n}.png", "short_frame", png((n * 40, 0, 0)))
        frames.append({"block": block, "path": f"cuadros/{n}.png", "sha256": "0" * 64})
    state = store.write(state, "portada", "cuadros/p.png", "short_frame", png((0, 0, 255)))
    intro = {"path": "cuadros/p.png", "sha256": "1" * 64}
    cuadros = {"shorts": [frames], "intro": intro}
    for key, data in {"locucion": {"blocks": blocks}, "cuadros": cuadros}.items():
        text = json.dumps({"shorts_id": shorts_id, **data}).encode()
        state = store.write(state, key, f"{key}.json", key, text)
    music = {
        "root": str(tmp_path / "video"),
        "cuts": {"v2": ["corte_003"]},
        "scenes": [{"scene_id": "escena_001", "cut_ids": ["corte_003"]}],
    }
    tone(tmp_path / "intro_sound", 0.4, 880)
    # Todo video de YouTube tiene música: sin la pista, la rama se detiene.
    with pytest.raises(BranchBlocked, match="MUSIC_MISSING"):
        assemble_shorts(store, state, platform, music)
    (tmp_path / "video/07_musica").mkdir(parents=True)
    tone(tmp_path / "video/07_musica/escena_001_pista.mp3", 2.0, 220)
    document, state = assemble_shorts(store, store.load(project.root, "facebook"), platform, music)
    video = document["shorts"][0]
    # Portada en el aire de 0.5 s, cinco bloques de 0.6 s acelerados a 0.5 s, pausa de
    # 0.5 s y 1 s de aire.
    assert video["duration_seconds"] == pytest.approx(4.5, abs=1 / FPS)
    assert video["music"]["scene_id"] == "escena_001" and video["gain_db"] <= 0
    assert video["intro_sound"]["path"] == str(tmp_path / "intro_sound")
    mp4 = root / video["path"]
    assert FFmpeg().duration(mp4) == pytest.approx(4.5, abs=0.05)
    probe = subprocess.run([FFmpeg().executable, "-i", str(mp4)], capture_output=True, text=True)
    assert "1080x1920" in probe.stderr
    # El video abre con la portada antes de que entre la voz.
    first = tmp_path / "primero.png"
    FFmpeg().execute([FFmpeg().executable, "-y", "-i", str(mp4), "-frames:v", "1", str(first)])
    red, _, blue = Image.open(first).getpixel((540, 960))
    assert blue > 200 and red < 50
    again, _ = assemble_shorts(store, store.load(project.root, "facebook"), platform, music, Idle())
    assert again == document
