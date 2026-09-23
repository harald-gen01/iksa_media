"""Generación/adquisición con presupuesto, respuesta recuperable y procedencia."""

from produccion.domain.automation import AutomationFailure
from produccion.domain.fingerprints import fingerprint
from produccion.orchestration.asset_production import produce_asset
from produccion.orchestration.consumption_budget import reserve, settle
from produccion.storage.asset_responses import AssetResponses
from produccion.storage.consumption_documents import load_ledger
from produccion.storage.execution_profiles import load_profile


class AssetJobs:
    def __init__(self, store, services):
        self.store, self.services, self.responses = store, services, AssetResponses()

    def run(self, state, specification, mode, *, retry=False):
        route = specification["route"]
        paid = mode == "real" and route in ("narrative_generation", "thumbnail")
        attempt = None
        generator = None
        newly_reserved = False
        if paid:
            generator = self.services.images()
            profile = load_profile(state)
            if not profile or profile.image_model != generator.model:
                raise AutomationFailure(
                    "IMAGE_PROFILE_REQUIRED",
                    "Fija el modelo de imágenes en el perfil de ejecución.",
                )
            specification = {
                **specification,
                "image_model": generator.model,
                "instruction_sha256": profile.roles["visual_asset_producer"].instruction_sha256,
            }
        key = fingerprint(specification)
        if paid:
            attempt = next(
                (a for a in reversed(load_ledger(state).attempts) if a.work_key == key), None
            )
            cached = (
                self.responses.load(state.root, str(attempt.attempt_id), specification)
                if attempt
                else None
            )
            if not cached and (
                not attempt
                or attempt.status == "not_sent"
                or (attempt.status == "consumed" and retry)
            ):
                state, attempt = reserve(
                    self.store,
                    state,
                    work_key=key,
                    resource_key=fingerprint(
                        {"script": state.active_script_id, "resource": specification["target_id"]}
                    ),
                    agent_id="visual_asset_producer",
                    provider="openai",
                    resource="images",
                    quantity=1,
                )
                newly_reserved = True
            response_key = str(attempt.attempt_id)
        else:
            response_key = key
        response = self.responses.load(state.root, response_key, specification)
        if response is None:
            if attempt and not newly_reserved:
                raise AutomationFailure(
                    "UNKNOWN_EXTERNAL_RESULT",
                    "La imagen no tiene respuesta recuperable; revisa su reserva.",
                    attempt_id=str(attempt.attempt_id),
                )
            try:
                output, source, details = produce_asset(
                    specification, mode, generator, state, self.services
                )
            except Exception as error:
                rejected = paid and 400 <= getattr(error, "status_code", 0) < 500
                if attempt:
                    settle(
                        self.store,
                        state,
                        attempt.attempt_id,
                        "not_sent" if rejected else "uncertain",
                        actor="visual_asset_producer" if rejected else None,
                        reason="El proveedor rechazó la solicitud con HTTP 4xx."
                        if rejected
                        else None,
                    )
                code = (
                    "OUTPUT_REJECTED"
                    if rejected
                    else "UNKNOWN_EXTERNAL_RESULT"
                    if paid
                    else "SOURCE_INACCESSIBLE"
                    if route == "source_only"
                    else "RENDER_SPEC_REQUIRED"
                )
                prefix = (
                    "El proveedor rechazó la solicitud sin devolver imagen. "
                    if rejected
                    else "No se obtuvo el recurso; se conserva su procedencia "
                    "y el primer pendiente. "
                )
                status = getattr(error, "status_code", None)
                raise AutomationFailure(
                    code,
                    prefix + f"Diagnóstico: {type(error).__name__}"
                    + (f" HTTP {status}." if status else "."),
                    attempt_id=str(attempt.attempt_id) if attempt else None,
                ) from None
            response = self.responses.receive(
                state.root, response_key, specification, output, source, details
            )
        receipt_id = self.responses.register(state, response_key, response)
        if attempt and attempt.status in ("reserved", "uncertain"):
            state = settle(self.store, state, attempt.attempt_id, "received", receipt_id=receipt_id)
        elif receipt_id not in self.store.load(state.root).artifacts:
            state = self.store.save(state, state.revision)
        return state, response_key, response

    def _produce(self, specification, mode, generator, state):
        """Compatibilidad interna; la producción vive en su módulo especializado."""
        return produce_asset(specification, mode, generator, state, self.services)
