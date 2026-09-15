"""Construcción compartida por todas las entradas CLI."""

from produccion.agents.executor import SimulatedExecutor
from produccion.config import Settings, system_root


def executor_for(choice, registry):
    if choice == "simulado":
        return SimulatedExecutor(registry)
    settings = Settings.load(system_root())
    if choice == "configurado":
        from produccion.agents.router import ProviderRouter

        return ProviderRouter(registry, settings)
    if choice == "gemini":
        from produccion.agents.gemini_executor import GeminiExecutor

        return GeminiExecutor(registry, settings)
    from produccion.agents.openai_executor import OpenAIExecutor

    return OpenAIExecutor(registry, settings)
