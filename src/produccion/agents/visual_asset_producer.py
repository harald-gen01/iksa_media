"""Especialista local: preparar solicitudes y recibir recursos, nunca verificarlos."""

from produccion.domain.layout import contained_path
from produccion.domain.visual_assets import VisualAsset, VisualAssets, VisualAssetsInput
from produccion.storage.project_store import ProjectStore


class VisualAssetProducer:
    def prepare(self, data: VisualAssetsInput, instruction_hash):
        resources = []
        for visual in data.plan.visuals:
            evidence = visual.type == "Evidencia real"
            explanatory = visual.type == "Visual explicativo"
            prompt = (
                None
                if evidence or explanatory
                else (
                    f"{'SIMULACIÓN. ' if data.simulated else ''}Formato horizontal 16:9. "
                    f"Escena narrativa posible y fotografiada. {visual.description}\n"
                    "Estética documental sobria, personas y entorno naturales. Sin texto "
                    "legible, cifras, gráficas, interfaces, documentos, logotipos ni pantallas "
                    "generados. Sin hologramas, metáforas monumentales ni clichés financieros. "
                    "No presentar la recreación como acontecimiento real. Sin nombre de canal."
                )
            )
            render_spec = (
                (
                    f"Formato horizontal 16:9. {visual.description}\n"
                    f"Función: {visual.function}. Dato verificado: "
                    f"{visual.exact_fact or 'No corresponde'}. Fuente: "
                    f"{visual.required_source or 'No corresponde'}. Una idea por visual; "
                    "composición editorial simple. Todo texto, cifra, gráfica, mapa, diagrama "
                    "e interfaz se construye como capa determinística, nunca con IA generativa."
                )
                if explanatory
                else None
            )
            resources.append(
                VisualAsset(
                    visual_id=visual.visual_id,
                    cut_ids=visual.cut_ids,
                    target_path=f"06_visuales/{visual.filename}",
                    acquisition=(
                        "source_only"
                        if evidence
                        else "deterministic_render"
                        if explanatory
                        else "narrative_generation"
                    ),
                    prompt=prompt,
                    render_spec=render_spec,
                    required_source=visual.required_source,
                    blocker="Falta obtener material real de la fuente indicada."
                    if evidence
                    else "Renderer determinístico pendiente."
                    if explanatory
                    else "Generador narrativo no conectado; prompt listo, imagen pendiente.",
                )
            )
        return VisualAssets(
            plan_id=data.plan_ref.artifact_id,
            plan_sha256=data.plan_ref.sha256,
            instruction_sha256=instruction_hash,
            simulated=data.simulated,
            resources=resources,
        )

    def receive(self, root, plan, manifest, receipt):
        if receipt.simulated != manifest.simulated:
            raise ValueError("No se mezclan recursos simulados y reales.")
        resource = next((r for r in manifest.resources if r.visual_id == receipt.visual_id), None)
        if resource is None:
            raise ValueError("El recurso no pertenece al plan vigente.")
        visual = next(v for v in plan.visuals if v.visual_id == receipt.visual_id)
        if visual.type == "Evidencia real" and (
            receipt.origin_kind != "real" or str(receipt.source_url) != visual.required_source
        ):
            raise ValueError("La evidencia exige material real y la fuente exacta del plan.")
        if visual.type == "Escena realista" and receipt.origin_kind != "generated":
            raise ValueError("La escena narrativa exige generación y procedencia registradas.")
        if visual.type == "Visual explicativo" and receipt.origin_kind != "rendered":
            raise ValueError("El explicativo exige un renderer determinístico registrado.")
        path = contained_path(root, resource.target_path)
        if not path.is_file() or not path.stat().st_size:
            raise ValueError("El archivo visual no existe o está vacío.")
        if ProjectStore.file_digest(path) != receipt.sha256:
            raise ValueError("El hash del archivo no corresponde al revisado.")
        if resource.receipt:
            if resource.status == "rejected":
                if resource.receipt == receipt:
                    raise ValueError("Un recurso rechazado requiere un archivo corregido.")
                candidate = manifest.model_copy(deep=True)
                target = next(r for r in candidate.resources if r.visual_id == receipt.visual_id)
                target.status, target.receipt = "produced", receipt
                target.verification, target.blocker = None, None
                return candidate
            if resource.receipt != receipt:
                raise ValueError("El recurso ya se registró con otra procedencia; no se sustituye.")
            return manifest
        candidate = manifest.model_copy(deep=True)
        target = next(r for r in candidate.resources if r.visual_id == receipt.visual_id)
        target.status, target.receipt, target.blocker = "produced", receipt, None
        return candidate
