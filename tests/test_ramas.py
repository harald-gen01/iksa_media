"""La rama Facebook nace del video entregado sin tocar la rama YouTube."""

import json
from types import SimpleNamespace
from uuid import uuid4

import pytest

from produccion.domain.states import WorkflowState
from produccion.ramas.contratos import Evidence, ShortInput, SourceRef, VisualOption
from produccion.ramas.estado import BranchStore, branch_root
from produccion.ramas.guion_entrega import save_shorts
from produccion.ramas.perfil import load_branch_profile
from produccion.ramas.plataforma import load_platform
from produccion.ramas.revision import write_and_review

VOICE = {
    "voice_id": "VOZ",
    "stability": 0.5,
    "similarity_boost": 1.0,
    "language_code": "es",
    "output_format": "mp3_44100_192",
}


def branch(tmp_path):
    platform, channel = load_platform("facebook"), uuid4()
    profile = {"channel_id": str(channel), "platform_id": "facebook", "version": 1}
    profile |= {"fixed_hashtags": ["#Uno", "#Dos"], "voice": VOICE, "voice_tempo": 1.2}
    profile |= {k: str(tmp_path / k) for k in ("data_background", "intro_card", "intro_sound")}
    (tmp_path / "canal.facebook.json").write_text(json.dumps(profile))
    project = SimpleNamespace(
        root=tmp_path / "video",
        project_id=uuid4(),
        channel_id=channel,
        stage=WorkflowState.PRODUCTION,
    )
    return platform, tmp_path / "canal.json", project, BranchStore()


def test_branch_opens_after_delivery_with_platform_limits(tmp_path):
    platform, canal, project, store = branch(tmp_path)
    with pytest.raises(ValueError, match="otro canal"):
        load_branch_profile(canal, platform, uuid4())
    loaded, sha = load_branch_profile(canal, platform, project.channel_id)
    # Sin READY_FOR_EDIT de YouTube no se crea nada.
    with pytest.raises(ValueError, match="READY_FOR_EDIT"):
        store.open(project, platform, loaded, sha, "simulada")
    assert not (project.root / "ramas").exists()
    project.stage = WorkflowState.READY_FOR_EDIT
    state = store.open(project, platform, loaded, sha, "simulada")
    assert state.policies[0].limits == platform.limits
    assert state.policies[0].registered_by == "configuracion_automatica"
    assert (branch_root(project.root, "facebook") / "rama.json").is_file()
    # Cambiar limites.json registra una versión nueva sin perder la anterior.
    raised = platform.limits.model_copy(update={"max_attempts_per_work": 9})
    hashes = {**platform.sha256, "limites.json": "0" * 64}
    edited = SimpleNamespace(**{**platform.__dict__, "limits": raised, "sha256": hashes})
    state = store.open(project, edited, loaded, sha, "simulada")
    assert [p.version for p in state.policies] == [1, 2]
    assert state.policies[1].limits.max_attempts_per_work == 9
    with pytest.raises(ValueError, match="simulada y real"):
        store.open(project, platform, loaded, sha, "real")


class Fake:
    model = "MODELO"

    def __init__(self, provider, *outputs):
        self.provider, self.outputs, self.calls = provider, list(outputs), []

    def run(self, agent_id, instructions, payload, output_type, note):
        self.calls.append((payload, note))
        return self.outputs.pop(0)


def one_short(consequence, excerpt):
    spoken = {
        "hook": "Una cifra que nadie esperaba.",
        "dato_1": "La empresa A invirtió 329 mil millones de dólares.",
        "dato_2": "La empresa B gastó 12 mil millones de dólares.",
        "por_que_importa": f"Eso equivale a {consequence} de sus ingresos.",
        "pregunta": "¿Se puede pagar?",
    }
    figure = {"evidence_id": "e1", "source_id": "s1", "short_source": "F: A", "long_source": "A"}
    return {
        "blocks": [{"block": b, "spoken_text": t, "visual_ids": ["v1"]} for b, t in spoken.items()],
        "figures": [
            {**figure, "block": "dato_1", "display": "$329B", "excerpt": "329 mil millones"},
            {**figure, "block": "dato_2", "display": "$12B", "excerpt": "12 mil millones"},
            {**figure, "block": "por_que_importa", "display": consequence, "excerpt": excerpt},
        ],
        "hook_visual_id": "v1",
        "post_hook": "Gancho.",
        "post_curiosity": "Curiosidad.",
        "post_question": "¿Tú qué crees? 👇",
        "variable_hashtag": "#Tema",
    }


def test_writer_and_reviewer_correct_with_detail_and_never_pay_twice(tmp_path):
    platform, canal, project, store = branch(tmp_path)
    project.stage = WorkflowState.READY_FOR_EDIT
    state = store.open(
        project, platform, *load_branch_profile(canal, platform, project.channel_id), "real"
    )
    fmt = platform.format
    source = SourceRef(source_id="s1", title="A", url="https://a.example", published_on="2025")
    text = "A invirtió 329 mil millones de dólares; B gastó 12 mil millones, 40% del total."
    data = ShortInput(
        platform_id="facebook",
        rules=platform.rules,
        rules_sha256=platform.sha256["reglas.md"],
        max_shorts=fmt.max_shorts,
        max_words=fmt.max_words,
        blocks=fmt.blocks,
        fact_blocks=fmt.fact_blocks,
        optional_fact_blocks=fmt.optional_fact_blocks,
        figure_blocks=fmt.figure_blocks,
        forbidden_phrases=fmt.forbidden_phrases,
        fixed_hashtags=["#Uno", "#Dos"],
        reference_date="2026-10-19",
        channel_tone="Claro",
        topic="Tema",
        evidence=[Evidence(evidence_id="e1", text=text, as_of="2025", sources=[source])],
        visuals=[VisualOption(visual_id="v1", type="Escena realista", description="Escena")],
    )
    good, fixed = (one_short("40%", "40% del total") for _ in range(2))
    fixed["blocks"][0]["spoken_text"] = "Un gasto que nadie esperaba."
    # El porqué importa repite la cifra del dato 2: el motor lo rechaza con detalle.
    first = one_short("12", "12 mil")
    writer = Fake("openai", *({"shorts": [x]} for x in (first, good, fixed)))
    finding = {"block": "dato_1", "problem": "Dos temas.", "fix": "Una sola idea."}
    rejected = {"short_number": 1, "verdict": "RECHAZADO", "findings": [finding]}
    approved = {"short_number": 1, "verdict": "APROBADO", "findings": []}
    reviewer = Fake("gemini", {"shorts": [rejected]}, {"shorts": [approved]})
    output, state = write_and_review(store, state, data, writer, reviewer, fmt.review_rounds)
    notes = [note for _, note in writer.calls]
    assert notes == [None, "short_fact_repeated: short_01.dato_2, short_01.por_que_importa", None]
    # La corrección lleva la revisión de Gemini al guionista.
    assert writer.calls[2][0]["review"]["shorts"][0]["findings"] == [finding]
    assert [a.status for a in state.ledger.attempts] == ["consumed"] + ["received"] * 4
    state = save_shorts(store, state, output)
    post = (store.root(state) / "guion/short_01_post.txt").read_text()
    assert "Fuentes" not in post and post.endswith("#Uno #Dos #Tema\n")
    # Repetir el mismo trabajo reutiliza los recibos sin otra llamada.
    again, _ = write_and_review(
        store, store.load(project.root, "facebook"), data, Fake("openai"), Fake("gemini"), 3
    )
    assert again == output


def test_branch_rejects_paths_outside_and_links(tmp_path):
    platform, channel, project, store = branch(tmp_path)
    profile, sha = load_branch_profile(channel, platform, project.channel_id)
    project.stage = WorkflowState.READY_FOR_EDIT
    state = store.open(project, platform, profile, sha, "simulada")
    state = store.write(state, "uno", "textos/uno.txt", "texto", b"hola")
    secret = tmp_path / "secreto.txt"
    secret.write_bytes(b"hola")
    file = store.root(state) / "textos/uno.txt"
    file.unlink()
    file.symlink_to(secret)
    with pytest.raises(ValueError, match="Enlace"):
        store.read(state, "uno")
    state.artifacts["uno"].path = "../../../secreto.txt"
    with pytest.raises(ValueError, match="relativa"):
        store.read(state, "uno")


def test_manifest_from_another_folder_is_rejected(tmp_path):
    platform, channel, project, store = branch(tmp_path)
    profile, sha = load_branch_profile(channel, platform, project.channel_id)
    project.stage = WorkflowState.READY_FOR_EDIT
    store.open(project, platform, profile, sha, "simulada")
    moved = tmp_path / "copia"
    project.root.rename(moved)
    with pytest.raises(ValueError, match="otra carpeta"):
        store.load(moved, "facebook")
    project.root = moved
    with pytest.raises(ValueError, match="otra carpeta"):
        store.open(project, platform, profile, sha, "simulada")
    assert not (tmp_path / "video").exists()
