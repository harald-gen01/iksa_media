"""Resolver cada especialista al proveedor configurado; clientes creados bajo demanda."""

from produccion.domain.execution_profile import build_profile


class ProviderRouter:
    name = "configured"

    def __init__(self, registry, settings):
        self.registry, self.settings = registry, settings

    def for_role(self, state, role):
        provider = self.settings.provider_for(role)
        if provider == "gemini":
            from produccion.agents.gemini_executor import GeminiExecutor

            executor = GeminiExecutor(self.registry, self.settings, project_root=state.root)
        else:
            from produccion.agents.openai_executor import OpenAIExecutor

            executor = OpenAIExecutor(self.registry, self.settings)
        executor.execution_profile = build_profile(state, self.registry, self.settings)
        return executor
