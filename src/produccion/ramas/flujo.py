"""Corrida completa de una rama: abrir → guion → voz → visuales → armado → portadas → entrega.

Cada paso reutiliza sus recibos y archivos vigentes, así que reanudar después de un
bloqueo no vuelve a pagar lo que ya se hizo. Solo hay ejecución real.
"""

from pathlib import Path

from produccion.config import Settings, system_root
from produccion.ramas.armado import assemble_shorts, youtube_music
from produccion.ramas.ejecutor_gemini import BranchGemini
from produccion.ramas.ejecutor_openai import BranchOpenAI
from produccion.ramas.entradas import short_input
from produccion.ramas.entrega import deliver
from produccion.ramas.estado import BranchStore
from produccion.ramas.guion_entrega import save_shorts
from produccion.ramas.imagenes import BranchImages
from produccion.ramas.locucion import voice_shorts
from produccion.ramas.modelos import branch_model
from produccion.ramas.perfil import load_branch_profile
from produccion.ramas.plataforma import load_platform
from produccion.ramas.portadas import make_covers
from produccion.ramas.revision import write_and_review
from produccion.ramas.visuales import build_frames, youtube_visuals
from produccion.ramas.voz import BranchVoice
from produccion.storage.project_store import ProjectStore


def secret(settings, name):
    value = getattr(settings, name)
    if value is None:
        raise ValueError(f"Configura {name.upper()} para la ejecución real.")
    return value


def run_branch(video: Path, platform_id: str, channel_profile: Path, youtube_url=None):
    """Devuelve (inventario de la entrega, estado); los bloqueos salen como BranchBlocked."""
    if youtube_url is not None and not youtube_url.startswith("https://"):
        raise ValueError("El link de YouTube debe empezar con https://.")
    project = ProjectStore().load(video)
    platform = load_platform(platform_id)
    profile, profile_sha = load_branch_profile(channel_profile, platform, project.channel_id)
    store = BranchStore()
    state = store.open(project, platform, profile, profile_sha, "real")
    # El link queda guardado; las siguientes corridas lo usan sin repetirlo.
    if youtube_url is not None and youtube_url != state.youtube_url:
        state.youtube_url = youtube_url
        state = store.save(state)
    settings = Settings.load(system_root())

    def model(agent_id):
        return branch_model(platform_id, agent_id)[1]

    openai, gemini = secret(settings, "openai_api_key"), secret(settings, "gemini_api_key")
    writer = BranchOpenAI(openai, model("short_writer"))
    reviewer = BranchGemini(gemini, model("short_reviewer"))
    rounds = platform.format.review_rounds
    data = short_input(project, platform, profile)
    shorts, state = write_and_review(store, state, data, writer, reviewer, rounds)
    state = save_shorts(store, state, shorts)
    voice = BranchVoice(
        secret(settings, "elevenlabs_api_key").get_secret_value(),
        model("voice"),
        state.profile.voice,
    )
    _, state = voice_shorts(store, state, voice)
    images = BranchImages(
        openai.get_secret_value(), model("image_generator"), platform.format.image_size
    )
    scenes = BranchGemini(gemini, model("scene_reviewer"))
    visuals = youtube_visuals(project)
    _, state = build_frames(store, state, platform, visuals, images, scenes)
    assembly, state = assemble_shorts(store, state, platform, youtube_music(project))
    cover_team = (
        BranchOpenAI(openai, model("cover_producer")),
        images,
        BranchGemini(gemini, model("cover_reviewer")),
    )
    covers, state = make_covers(store, state, platform, cover_team)
    return deliver(store, state, assembly, covers)
