"""Corregir un recurso no repite la producción ni la revisión de los demás."""

from types import SimpleNamespace

from produccion.domain.visual_assets import VisualAssets
from produccion.orchestration import visual_inheritance as vi

SHA = "a" * 64


def resource(number, **extra):
    name = f"visual_{number:03d}"
    return dict(
        visual_id=name,
        cut_ids=[f"corte_{number:03d}"],
        target_path=f"06_visuales/{name}.png",
        acquisition="deterministic_render",
        prompt=None,
        render_spec="card",
        required_source=None,
        blocker=None,
        **extra,
    )


def produced(number):
    name = f"visual_{number:03d}"
    receipt = dict(
        visual_id=name,
        sha256=SHA,
        origin_kind="rendered",
        origin="r",
        renderer="v1",
        registered_by="visual_asset_producer",
    )
    return resource(number, status="produced", receipt=receipt)


def manifest(plan_id, resources):
    return VisualAssets(
        plan_id=plan_id,
        plan_sha256=SHA,
        instruction_sha256=SHA,
        simulated=True,
        resources=resources,
    )


def scenario(monkeypatch, tmp_path, verdicts):
    plans = {
        "plan_v1": [{"visual_id": "visual_001", "d": "a"}, {"visual_id": "visual_002", "d": "a"}],
        "plan_v2": [{"visual_id": "visual_001", "d": "a"}, {"visual_id": "visual_002", "d": "b"}],
    }
    old = manifest("plan_v1", [produced(1), produced(2)])
    documents = {"visuales_v000001": old.model_dump(mode="json")}
    documents |= {key: {"output": {"visuals": visuals}} for key, visuals in plans.items()}
    documents |= {
        f"review_{key}": {"script_id": "guion", "output": {"verdict": verdict}}
        for key, verdict in verdicts.items()
    }
    (tmp_path / "06_visuales").mkdir()
    for name in ("visual_001", "visual_002"):
        (tmp_path / f"06_visuales/{name}.png").write_bytes(b"x")
    monkeypatch.setattr(vi, "artifact_document", lambda _, key: documents[key])
    monkeypatch.setattr(vi.ProjectStore, "file_digest", staticmethod(lambda _: SHA))
    return SimpleNamespace(
        root=tmp_path,
        active_script_id="guion",
        artifacts={"visuales_v000001": SimpleNamespace(kind="visual_assets")},
        production_reviews={key: f"review_{key}" for key in verdicts},
    )


def test_only_identical_resources_inherit_their_receipt(monkeypatch, tmp_path):
    state = scenario(monkeypatch, tmp_path, {"visual_001": "APROBADO"})
    result = vi.inherit(state, manifest("plan_v2", [resource(1), resource(2)]))
    assert [r.status for r in result.resources] == ["produced", "pending"]
    assert result.resources[0].receipt.sha256 == SHA and result.resources[1].receipt is None


def test_a_rejected_resource_is_never_inherited(monkeypatch, tmp_path):
    state = scenario(monkeypatch, tmp_path, {"visual_001": "CORREGIR"})
    result = vi.inherit(state, manifest("plan_v2", [resource(1), resource(2)]))
    assert [r.status for r in result.resources] == ["pending", "pending"]


def test_prompt_key_follows_content_and_keeps_legacy_keys():
    state = SimpleNamespace(artifacts={})
    one = {**resource(1), "prompt": "p"}
    key = vi.prompt_key(state, "plan_v1", one)
    assert key == vi.prompt_key(state, "plan_v2", one)
    assert key != vi.prompt_key(state, "plan_v2", {**one, "prompt": "q"})
    state.artifacts["prompt_plan_v1_visual_001"] = object()
    assert vi.prompt_key(state, "plan_v1", one) == "prompt_plan_v1_visual_001"
