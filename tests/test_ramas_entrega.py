"""Entrega: paquete por short publicado por renombrado; nunca pisa una entrega tocada."""

import json

import pytest
from test_ramas import branch, one_short

from produccion.domain.states import WorkflowState
from produccion.ramas.consumo import BranchBlocked
from produccion.ramas.contratos import ShortsOutput
from produccion.ramas.entrega import deliver
from produccion.ramas.guion_entrega import save_shorts
from produccion.ramas.perfil import load_branch_profile


def test_delivery_publishes_once_archives_previous_and_detects_changes(tmp_path):
    platform, canal, project, store = branch(tmp_path)
    project.stage = WorkflowState.READY_FOR_EDIT
    state = store.open(
        project, platform, *load_branch_profile(canal, platform, project.channel_id), "real"
    )
    state = save_shorts(
        store, state, ShortsOutput.model_validate({"shorts": [one_short("40%", "40%")]})
    )
    state = store.write(state, "short_01_video", "video/short_01.mp4", "short_video", b"mp4")
    state = store.write(state, "short_01_cover", "portadas/short_01.jpg", "cover", b"jpg")
    shorts_id = next(k for k, a in state.artifacts.items() if a.kind == "shorts")
    assembly = {
        "shorts_id": shorts_id,
        "shorts": [{"duration_seconds": 36.0, "warning": None}],
    }
    covers = {"shorts_id": shorts_id}
    state.youtube_url = "https://youtu.be/abc"
    inventory, state = deliver(store, store.save(state), assembly, covers)
    final = store.root(state) / "READY_FOR_EDIT"
    assert (final / "short_01/short.mp4").read_bytes() == b"mp4"
    assert (final / "short_01/portada.jpg").read_bytes() == b"jpg"
    # El link va solo en el post de la entrega, antes de los hashtags.
    post = (final / "short_01/post.txt").read_text()
    assert "Dale aquí 👉 https://youtu.be/abc\n\n#Uno" in post
    assert "Dale aquí" not in (store.root(state) / "guion/short_01_post.txt").read_text()
    assert json.loads((final / "inventario.json").read_text()) == inventory
    # Repetir sin cambios no publica otra vez.
    again, state = deliver(store, state, assembly, covers)
    assert again == inventory and not (store.root(state) / "entregas").exists()
    # Otro link publica una entrega nueva y conserva la anterior completa.
    state.youtube_url = "https://youtu.be/xyz"
    _, state = deliver(store, store.save(state), assembly, covers)
    assert "xyz" in (final / "short_01/post.txt").read_text()
    assert "abc" in (store.root(state) / "entregas/v001/short_01/post.txt").read_text()
    # Una entrega modificada por fuera detiene sin sobrescribir.
    (final / "short_01/post.txt").write_text("editado")
    with pytest.raises(BranchBlocked, match="DELIVERY_MODIFIED"):
        deliver(store, state, assembly, covers)
    assert (final / "short_01/post.txt").read_text() == "editado"
