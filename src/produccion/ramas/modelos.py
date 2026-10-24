"""Modelos de los agentes de una rama, leídos de `.env_modelos_<plataforma>`."""

from dotenv import dotenv_values

from produccion.config import system_root

# Proveedor y variable por función de la rama; el modelo exacto lo decide el usuario.
KEYS = {
    "short_writer": ("openai", "OPENAI_MODEL_SHORT_WRITER"),
    "short_reviewer": ("gemini", "GEMINI_MODEL_SHORT_REVIEWER"),
    "voice": ("elevenlabs", "ELEVENLABS_MODEL_ID"),
    "image_generator": ("openai", "OPENAI_MODEL_IMAGE_GENERATOR"),
    "scene_reviewer": ("gemini", "GEMINI_MODEL_IMAGE_REVIEWER"),
    "cover_producer": ("openai", "OPENAI_MODEL_COVER_PRODUCER"),
    "cover_reviewer": ("gemini", "GEMINI_MODEL_COVER_REVIEWER"),
}


def branch_model(platform_id, agent_id, root=None):
    provider, key = KEYS[agent_id]
    name = f".env_modelos_{platform_id}"
    path = (root or system_root()) / name
    values = dotenv_values(path, interpolate=False) if path.is_file() else {}
    model = (values.get(key) or "").strip()
    if not model:
        raise ValueError(f"Configura {key} en {name}.")
    return provider, model
