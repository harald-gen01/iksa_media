"""Registro transaccional de planes, vistas y manifiestos visuales versionados."""

import csv
import io

from produccion.domain.models import ArtifactRecord, TaskRecord
from produccion.domain.visual_assets import VisualAssets
from produccion.storage.production_files import add_text
from produccion.storage.visual_archive import archive, superseded_paths


def plan_csv(plan):
    stream = io.StringIO(newline="")
    columns = list(type(plan.visuals[0]).model_fields)
    writer = csv.DictWriter(stream, fieldnames=columns)
    writer.writeheader()
    for visual in plan.visuals:
        row = visual.model_dump()
        row["cut_ids"] = ";".join(visual.cut_ids)
        # Neutralizar fórmulas al abrir contenido de un modelo en una hoja de cálculo.
        row = {
            k: "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v
            for k, v in row.items()
        }
        writer.writerow(row)
    return stream.getvalue()


class VisualStore:
    def __init__(self, projects):
        self.projects = projects

    def plan(self, state, request, plan, key, files):
        state.active_visual_plan_id = key
        state.active_visual_assets_id = None
        state.visual_coverage = plan.coverage(state.cut_ids)
        view_id = key + "_lectura"
        add_text(
            state,
            files,
            view_id,
            f"05_plan_visual/{key}.csv",
            "visual_plan_display",
            "visual_producer",
            plan_csv(plan),
        )
        state.tasks[request.request_id].output_artifacts.append(view_id)
        state.pending = [p for p in state.pending if not p.startswith("Visual:")]
        state.pending.append("Visual: plan aceptado por contrato; preparar recursos pendientes.")
        return self.projects.save(state, state.revision, generated_files=files)

    def assets(self, state, manifest):
        manifest = VisualAssets.model_validate(manifest.model_dump())
        renamed = superseded_paths(state, manifest)
        state = state.model_copy(deep=True)
        files = {}
        key = f"visuales_v{state.revision + 1:06d}"
        add_text(
            state,
            files,
            key,
            f"10_manifiestos/{key}.json",
            "visual_assets",
            "visual_asset_producer",
            manifest.model_dump_json(indent=2) + "\n",
        )
        state.active_visual_assets_id = key
        for resource in manifest.resources:
            previous = state.artifacts.get(resource.visual_id)
            state.artifacts[resource.visual_id] = ArtifactRecord(
                path=resource.target_path,
                kind="visual_asset",
                producer="visual_asset_producer",
                status="produced" if resource.status == "verified" else "pending",
                sha256=resource.receipt.sha256
                if resource.receipt
                else (
                    previous.sha256
                    if state.production_e_started
                    and previous
                    and previous.path == resource.target_path
                    else None
                ),
            )
        pending = [r.visual_id for r in manifest.resources if r.status != "verified"]
        state.pending = [p for p in state.pending if not p.startswith("Visual:")]
        state.pending.extend(
            f"Visual: {key} pendiente de producción o revisión." for key in pending
        )
        if not pending:
            state.pending.append("Visual: recursos verificados; falta Control y Entrega.")
        state.tasks[f"recursos_{manifest.plan_id}"] = TaskRecord(
            agent_id="visual_asset_producer",
            status="pending" if pending else "completed",
            input_artifacts=[manifest.plan_id],
            output_artifacts=[key, *[r.visual_id for r in manifest.resources]],
            input_sha256=manifest.plan_sha256,
            instruction_sha256=manifest.instruction_sha256,
            executor="local",
        )
        saved = self.projects.save(state, state.revision, generated_files=files)
        # Solo tras registrar el nombre nuevo se retira el archivo del nombre anterior.
        archive(saved.root, renamed)
        return saved
