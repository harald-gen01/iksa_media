"""Aceptación del plan: cobertura, fuentes, rutas y límites del especialista."""

import csv
import json

import pytest

from produccion.agents.executor import SimulatedExecutor
from produccion.config import Settings
from produccion.domain.states import WorkflowState
from produccion.orchestration.engine import WorkflowEngine
from produccion.orchestration.visual import VisualCoordinator


def test_shared_cuts_grouping_csv_pending_and_repeat(visual_project, monkeypatch):
    department, root, engine, executor = visual_project()
    state = department.store.load(root)
    assert state.stage == WorkflowState.PRODUCTION
    assert state.visual_coverage == {
        "corte_001": ["visual_001"],
        "corte_002": ["visual_001"],
        "corte_003": ["visual_002"],
    }
    assert any(a.kind == "audio" and a.status == "pending" for a in state.artifacts.values())
    assert len(state.approvals) == 2
    data = department.plan_input(state)
    assert data.plan_ref.artifact_id == state.active_visual_plan_id
    path = root / state.artifacts[state.active_visual_plan_id + "_lectura"].path
    rows = list(csv.DictReader(path.open()))
    assert rows[0]["cut_ids"] == "corte_001;corte_002"
    assert all(v.status == "Pendiente" for v in data.plan.visuals)
    before = (root / "project.json").read_bytes()
    monkeypatch.setattr(executor, "run", lambda _: pytest.fail("No repetir modelo"))
    assert engine.run(root, "visual_producer", None, executor) == state
    assert (root / "project.json").read_bytes() == before
    assert department.store.verify(root)[1] == []
    assert list((root / "06_visuales").iterdir()) == []


@pytest.mark.parametrize(
    "failure",
    [
        "missing_cut",
        "unknown_cut",
        "duplicate_cut",
        "overlapping_cut",
        "too_many_cuts",
        "nonconsecutive_cuts",
        "duplicate_id",
        "duplicate_name",
        "path",
        "fake_status",
        "missing_source",
        "invented_source",
        "fact_without_source",
        "unknown_act",
    ],
)
def test_invalid_plan_never_advances(audio_project, failure):
    text = "Uno dos. Tres cuatro. Cinco seis. Siete ocho. Nueve diez. Once doce."
    audio, root, _ = audio_project(text=text)
    engine = WorkflowEngine(audio.registry)

    class Invalid(SimulatedExecutor):
        def run(self, request):
            result = super().run(request)
            visuals = result.output["visuals"]
            first = visuals[0]
            if failure == "missing_cut":
                visuals.pop()
            elif failure == "unknown_cut":
                first["cut_ids"].append("corte_999")
            elif failure == "duplicate_cut":
                first["cut_ids"].append(first["cut_ids"][0])
            elif failure == "overlapping_cut":
                visuals[1]["cut_ids"].append(first["cut_ids"][0])
            elif failure == "too_many_cuts":
                first["cut_ids"] = engine.store.load(root).cut_ids[:5]
            elif failure == "nonconsecutive_cuts":
                first["cut_ids"] = engine.store.load(root).cut_ids[::2][:2]
            elif failure == "duplicate_id":
                visuals[1]["visual_id"] = first["visual_id"]
            elif failure == "duplicate_name":
                visuals[1]["filename"] = first["filename"]
            elif failure == "path":
                first["filename"] = "../escape.png"
            elif failure == "fake_status":
                first["status"] = "Verificado"
            elif failure == "missing_source":
                first["type"] = "Evidencia real"
            elif failure == "invented_source":
                first["required_source"] = "https://inventada.invalid/"
            elif failure == "unknown_act":
                first["act"] = "Acto no identificado"
            else:
                first["exact_fact"] = "100 millones"
            return result

    before = (root / "project.json").read_bytes()
    with pytest.raises(ValueError, match="rechazada"):
        engine.run(root, "visual_producer", None, Invalid(audio.registry))
    assert (root / "project.json").read_bytes() == before
    assert not list((root / "05_plan_visual").iterdir())
    assert not engine.store.load(root).visual_coverage


def test_evidence_requires_existing_brief_source(audio_project):
    audio, root, _ = audio_project()
    engine = WorkflowEngine(audio.registry)
    state = engine.store.load(root)
    executor = SimulatedExecutor(audio.registry)
    request = engine.prepare(
        state, "visual_producer", engine.build_payload(state, "visual_producer"), executor
    )
    result = executor.run(request)
    first = result.output["visuals"][0]
    first.update(
        type="Evidencia real",
        required_source="https://example.invalid/demo",
        filename="visual_001_evidencia_prueba.png",
        exact_fact="SIMULACIÓN",
    )
    saved = engine.apply_result(state, request, result)
    department = VisualCoordinator(audio.registry)
    prepared = department.prepare(root)
    manifest = department.load_assets(prepared, department.plan_input(saved))
    assert manifest.resources[0].prompt is None
    assert manifest.resources[0].required_source == first["required_source"]
    assert manifest.resources[0].status == "pending"


def test_visual_model_comes_only_from_model_env(tmp_path):
    (tmp_path / ".env").write_text("OPENAI_MODEL_VISUAL_PRODUCER=wrong-file\n")
    with pytest.raises(ValueError, match="OPENAI_MODEL_VISUAL_PRODUCER"):
        Settings.load(tmp_path, {}).model_for("visual_producer")
    (tmp_path / ".env_modelos").write_text("OPENAI_MODEL_VISUAL_PRODUCER=chosen-model\n")
    assert Settings.load(tmp_path, {}).model_for("visual_producer") == "chosen-model"
    settings = Settings.load(tmp_path, {"OPENAI_MODEL_VISUAL_PRODUCER": "override-model"})
    assert settings.model_for("visual_producer") == "override-model"


def test_csv_formulas_are_inert(visual_project):
    from produccion.storage.visual_store import plan_csv

    department, root, _, _ = visual_project()
    plan = department.plan_input(department.store.load(root)).plan
    plan.visuals[0].description = '=HYPERLINK("https://example.invalid/")'
    rows = list(csv.DictReader(plan_csv(plan).splitlines()))
    assert rows[0]["description"].startswith("'=")
    assert json.loads(plan.model_dump_json())["visuals"][0]["description"].startswith("=")
