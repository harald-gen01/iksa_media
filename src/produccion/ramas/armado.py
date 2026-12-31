"""Armado de los shorts vigentes: cuadros, voz y música de YouTube en un MP4 vertical.

Lee los cuadros de R4 y la voz de R3. La música es la pista de YouTube de la escena
que contiene el primer dato; queda bajo la voz como en YouTube y, si falta, la rama
se detiene. Repetir sin cambios no vuelve a renderizar.
"""

import hashlib
import json
import tempfile
from dataclasses import replace
from pathlib import Path

from produccion.domain.fingerprints import fingerprint
from produccion.domain.layout import contained_path
from produccion.domain.video_assembly import FPS, MUSIC_FADE_OUT
from produccion.ramas.consumo import BranchBlocked
from produccion.ramas.linea_tiempo import timeline
from produccion.ramas.locucion import current_shorts
from produccion.ramas.montaje import Mix, Montage
from produccion.storage.authorization import artifact_document

RENDERER = "branch-assembly-v1"
KEY = "armado"


def youtube_music(project):
    """Cortes de cada visual y escenas musicales de YouTube, con la carpeta del video."""
    assets = artifact_document(project, project.active_visual_assets_id)["resources"]
    scenes = artifact_document(project, project.active_music_id)["output"]["scenes"]
    cuts = {asset["visual_id"]: asset["cut_ids"] for asset in assets}
    return {"root": str(project.root), "cuts": cuts, "scenes": scenes}


def music_track(short, fmt, music):
    """Pista de la escena que contiene el corte del primer visual del primer dato."""
    block = next(b for b in short.blocks if b.block == fmt.figure_blocks[0])
    cut = music["cuts"][block.visual_ids[0]][0]
    scene = next((s for s in music["scenes"] if cut in s["cut_ids"]), None)
    if scene is None:
        raise BranchBlocked("MUSIC_SCENE_MISSING", f"Ninguna escena musical contiene {cut}.")
    path = Path(music["root"]) / "07_musica" / f"{scene['scene_id']}_pista.mp3"
    if not path.is_file():
        raise BranchBlocked("MUSIC_MISSING", f"Falta la pista {path}.")
    return scene["scene_id"], path


def document_of(store, state, key, shorts_id):
    data = json.loads(store.read(state, key))
    if data["shorts_id"] != shorts_id:
        raise BranchBlocked("STALE_INPUT", f"{key} no corresponde a los shorts vigentes.")
    return data


def assemble_shorts(store, state, platform, music, montage=None):
    """Devuelve (documento del armado, estado); un MP4 modificado por fuera detiene."""
    fmt, montage = platform.format, montage or Montage()
    shorts_id, shorts = current_shorts(store, state)
    frames = document_of(store, state, "cuadros", shorts_id)
    voice = document_of(store, state, "locucion", shorts_id)
    previous = json.loads(store.read(state, KEY))["shorts"] if KEY in state.artifacts else []
    root, results = store.root(state), []
    sting = Path(state.profile.intro_sound) if fmt.intro_seconds else None
    if sting and not sting.is_file():
        raise BranchBlocked("INTRO_SOUND_MISSING", f"No existe el logo sonoro {sting}.")
    sting_sha = sting and hashlib.sha256(sting.read_bytes()).hexdigest()
    tempo = state.profile.voice_tempo
    for n, short in enumerate(shorts.shorts, 1):
        entries, name = frames["shorts"][n - 1], f"short_{n:02d}"
        blocks = {e["block"]: voice["blocks"][f"{name}_{e['block']}"] for e in entries}
        # Los tiempos se miden sobre la voz ya acelerada.
        durations = {block: item["duration_seconds"] / tempo for block, item in blocks.items()}
        intro = frames["intro"]
        shots, starts, total = timeline(entries, durations, fmt, intro and intro["path"])
        scene_id, track = music_track(short, fmt, music)
        source = {
            "renderer": RENDERER,
            "constants": [FPS, MUSIC_FADE_OUT],
            "levels": [
                fmt.music_below_voice_lu,
                fmt.music_fade_in_seconds,
                fmt.intro_sound_below_voice_lu,
            ],
            "format": [
                fmt.intro_seconds,
                fmt.lead_in_seconds,
                fmt.hook_pause_seconds,
                fmt.dissolve_seconds,
                fmt.tail_seconds,
            ],
            "frames": [intro and intro["sha256"], *(e["sha256"] for e in entries)],
            "voice": {block: item["sha256"] for block, item in blocks.items()},
            "voice_tempo": tempo,
            "track": hashlib.sha256(track.read_bytes()).hexdigest(),
            "intro_sound": sting_sha,
        }
        key, digest = f"{name}_video", fingerprint(source)
        old = previous[n - 1] if n <= len(previous) else None
        if old and old["input_sha256"] == digest and key in state.artifacts:
            store.read(state, key)
            results.append(old)
            continue
        with tempfile.TemporaryDirectory(dir=root) as folder:
            wav, mp4 = Path(folder) / "voz.wav", Path(folder) / "short.mp4"
            placed = [(contained_path(root, blocks[b]["path"]), at) for b, at in starts.items()]
            montage.voice(placed, total, wav, tempo)
            voice_lufs, music_lufs = montage.loudness(wav), montage.loudness(track)
            # Nivela pista y logo bajo la voz como en YouTube; nunca se amplifican.
            gain = min(0.0, voice_lufs - fmt.music_below_voice_lu - music_lufs)
            below = fmt.intro_sound_below_voice_lu
            sting_gain = min(0.0, voice_lufs - below - montage.loudness(sting)) if sting else 0.0
            # La música entra con la voz; antes suena el logo sobre la portada.
            start = fmt.lead_in_seconds if sting else 0.0
            mix = Mix(track, gain, start, fmt.music_fade_in_seconds, sting, sting_gain)
            absolute = [replace(shot, path=str(contained_path(root, shot.path))) for shot in shots]
            montage.render(absolute, wav, mix, total, fmt.dissolve_seconds, mp4)
            state = store.write(state, key, f"video/{name}.mp4", "short_video", mp4.read_bytes())
        seconds = total / FPS
        results.append(
            {
                "path": f"video/{name}.mp4",
                "sha256": state.artifacts[key].sha256,
                "input_sha256": digest,
                "duration_seconds": seconds,
                "music": {"scene_id": scene_id, "path": str(track), "sha256": source["track"]},
                "voice_lufs": voice_lufs,
                "music_lufs": music_lufs,
                "gain_db": round(gain, 2),
                "intro_sound": {"path": str(sting), "sha256": sting_sha} if sting else None,
                "warning": "max_seconds_exceeded" if seconds > fmt.max_seconds else None,
            }
        )
    document = {"shorts_id": shorts_id, "renderer": RENDERER, "shorts": results}
    data = json.dumps(document, ensure_ascii=False, indent=2).encode() + b"\n"
    if KEY in state.artifacts and store.read(state, KEY) == data:
        return document, state
    return document, store.write(state, KEY, "video/armado.json", "assembly_manifest", data)
