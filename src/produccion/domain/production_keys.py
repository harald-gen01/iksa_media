"""Nombres estables para derivados ligados a una versión de guion."""


def cut_artifact_id(script_version: int, cut_id: str) -> str:
    return cut_id if script_version == 1 else f"v{script_version:03d}_{cut_id}"


def audio_artifact_id(script_version: int, cut_id: str) -> str:
    return "audio_" + cut_artifact_id(script_version, cut_id)


def cut_path(script_version: int, cut_id: str) -> str:
    prefix = "" if script_version == 1 else f"v{script_version:03d}_"
    return f"03_cortes/{prefix}{cut_id}.txt"


def audio_path(script_version: int, cut_id: str) -> str:
    prefix = "" if script_version == 1 else f"v{script_version:03d}_"
    return f"04_audio/{prefix}{cut_id}.mp3"
