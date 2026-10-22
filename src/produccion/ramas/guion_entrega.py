"""Guiones y posts aprobados de la rama, escritos con su hash dentro de la rama."""

import json

KIND = "shorts"
LINK = "¿Quieres ver el video completo? Dale aquí 👉 {}"


def script_text(short):
    return "\n\n".join(f"[{b.block.upper()}]\n{b.spoken_text}" for b in short.blocks) + "\n"


def post_text(short, fixed_hashtags, link=None):
    sources = list(dict.fromkeys(f.long_source for f in short.figures))
    lines = [short.post_hook, short.post_curiosity, short.post_question, ""]
    lines += [LINK.format(link), ""] if link else []
    lines += ["Fuentes: " + "; ".join(sources), ""]
    lines.append(" ".join([*fixed_hashtags, short.variable_hashtag]))
    return "\n".join(lines) + "\n"


def save_shorts(store, state, shorts):
    """Versiona el JSON aprobado y deja el guion y el post vigentes de cada short."""
    data = json.dumps(shorts.model_dump(mode="json"), ensure_ascii=False, indent=2).encode()
    versions = sorted(k for k, a in state.artifacts.items() if a.kind == KIND)
    if versions and store.read(state, versions[-1]) == data:
        return state
    # Si la versión nueva trae menos shorts, los de más dejan de ser vigentes.
    for stale in [k for k in state.artifacts if k.startswith("short_")]:
        if int(stale[6:8]) > len(shorts.shorts):
            state.artifacts.pop(stale)
    key = f"shorts_v{len(versions) + 1:03d}"
    state = store.write(state, key, f"guion/{key}.json", KIND, data)
    for n, short in enumerate(shorts.shorts, 1):
        name = f"short_{n:02d}"
        files = {
            "guion": script_text(short),
            "post": post_text(short, state.profile.fixed_hashtags),
        }
        for kind, text in files.items():
            path = f"guion/{name}_{kind}.txt"
            state = store.write(state, f"{name}_{kind}", path, f"short_{kind}", text.encode())
    return state
