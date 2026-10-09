"""Corredor persistente: una acción por turno y bloqueo recuperable explícito."""

from produccion.domain.automation import AutomationFailure, AutomationState
from produccion.domain.layout import contained_path
from produccion.storage.execution_profiles import load_profile
from produccion.storage.files import file_lock


class AutomationRunner:
    def __init__(self, engine, executor_factory, production_services=None):
        self.engine, self.store = engine, engine.store
        self.executor_factory = executor_factory
        from produccion.orchestration.production_coordinator import ProductionCoordinator

        self.production = ProductionCoordinator(engine, executor_factory, production_services)

    def record(self, root, execution, **fields):
        with file_lock(contained_path(root, ".execution.lock")):
            operation = AutomationState(execution=execution, **fields)
            return self.store.record_automation(root, operation)

    def run(self, root, *, execution="simulada", max_actions=20, initial_input=None, retry=False):
        if max_actions < 1 or max_actions > 1000:
            raise ValueError("El límite operativo debe estar entre 1 y 1000 acciones.")
        state = self.store.load(root)
        with file_lock(contained_path(state.root, ".automation.lock")):
            return self._run(state.root, execution, max_actions, initial_input, retry)

    def _run(self, root, execution, max_actions, initial_input, retry):
        action = None
        try:
            state, issues = self.store.verify(root)
            if issues:
                raise AutomationFailure(
                    "INTEGRITY_ERROR", "Verifica o recupera los archivos del proyecto."
                )
            if state.workflow_mode != "comercial_automatico":
                raise ValueError("El corredor automático requiere modo comercial.")
            if execution not in ("simulada", "real"):
                raise ValueError("Ejecución desconocida.")
            if execution == "real" and not state.consumption_policy_id:
                from produccion.default_consumption import ensure_canonical_policy

                state = ensure_canonical_policy(root, store=self.store)
            profile = load_profile(state)
            modes = {t.executor for t in state.tasks.values()} - {None, "local"}
            simulated = execution == "simulada"
            if (
                profile
                and (profile.execution == "simulated") != simulated
                or modes
                and (bool(modes - {"simulated"}) == simulated)
                or state.automation
                and state.automation.execution != execution
            ):
                execution = (
                    state.automation.execution
                    if state.automation
                    else "simulada"
                    if (profile and profile.execution == "simulated") or modes == {"simulated"}
                    else "real"
                )
                raise AutomationFailure(
                    "EXECUTION_MISMATCH", "La ejecución difiere del modo fijado del proyecto."
                )
            if (
                execution == "real"
                and retry
                and state.stage.value == "AUDITING_CLAIMS"
                and state.automation
                and state.automation.block
                and state.automation.block.code == "SOURCE_EVIDENCE_BLOCKED"
            ):
                from produccion.orchestration.research_preflight import preflight_brief

                state = preflight_brief(self.store, state)
            from produccion.orchestration.manual_source_recovery import resume_if_available

            state = resume_if_available(self.store, state, execution, retry)
            if execution == "real":
                from produccion.orchestration.research_authorization import (
                    policy_batch_if_exhausted,
                    preflight_with_policy_batch,
                )

                policy_batch_if_exhausted(self.store, state)
            for _ in range(max_actions):
                state = self.store.load(root)
                if state.stage.value == "READY_FOR_EDIT":
                    from produccion.orchestration.automatic_delivery import automatic_delivery

                    automatic_delivery(self.store, root)
                    return self.record(root, execution, status="complete", reason="READY_FOR_EDIT")
                if state.stage.value == "AWAITING_BRIEF_APPROVAL":
                    from produccion.orchestration.brief_authorization import authorize_brief

                    action = "autorizar_brief"
                    self.record(root, execution, status="running", action=action)
                    authorize_brief(self.store, self.store.load(root), execution)
                    continue
                if state.stage.name.startswith("AWAITING"):
                    return self.record(root, execution, status="idle", reason=state.stage.value)
                actions = self.engine.next_actions(state)
                if state.stage.value == "PRODUCTION" and state.active_cuts_id:
                    step = self.production.next_action(state, execution, retry)
                    action = ":".join(step)
                    self.record(root, execution, status="running", action=action)
                    self.production.run(root, step, execution, retry)
                    continue
                if not actions:
                    raise AutomationFailure("NO_ACTION", "La etapa no tiene una acción habilitada.")
                action = actions[0].agent_id
                payload = initial_input if action == "idea_producer" else None
                if action == "idea_producer" and payload is None:
                    raise AutomationFailure(
                        "INPUT_REQUIRED", "Falta la idea inicial; indica --entrada con su JSON."
                    )
                self.record(root, execution, status="running", action=action)
                executor = None
                if action != "script_cutter":
                    try:
                        executor = self.executor_factory(execution)
                        if hasattr(executor, "for_role"):
                            # Preflight de configuración y credenciales antes de reservar consumo.
                            executor.for_role(self.store.load(root), action)
                    except ValueError:
                        raise AutomationFailure(
                            "CONFIGURATION_REQUIRED",
                            "Revisa modelos, proveedores y credenciales locales.",
                            agent_id=action,
                        ) from None
                state = self.engine.run(root, action, payload, executor, retry=retry)
                if execution == "real" and state.stage.value == "AWAITING_BRIEF_APPROVAL":
                    preflight_with_policy_batch(self.store, state)
            state = self.store.load(root)
            if state.stage.value == "READY_FOR_EDIT":
                return self.record(root, execution, status="complete", reason="READY_FOR_EDIT")
            reason = (
                state.stage.value if state.stage.name.startswith("AWAITING") else "ACTION_LIMIT"
            )
            return self.record(root, execution, status="idle", reason=reason)
        except AutomationFailure as error:
            return self.record(root, execution, status="blocked", action=action, block=error.block)
        except ValueError:
            error = AutomationFailure(
                "ACTION_REJECTED",
                "La acción no pudo aplicarse; revisa configuración, entradas y estado.",
                agent_id=action,
            )
            return self.record(root, execution, status="blocked", action=action, block=error.block)
