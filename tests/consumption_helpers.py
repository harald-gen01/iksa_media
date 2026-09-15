"""Límites explícitos para pruebas locales sin llamadas a proveedores."""

LIMITS = dict(
    providers=["openai", "gemini", "elevenlabs"],
    openai_calls=30,
    gemini_calls=30,
    elevenlabs_characters=100000,
    images=10,
    max_attempts_per_work=3,
    max_resource_revisions=3,
    provider_terms_accepted=True,
)


def policy(root, **overrides):
    from produccion.orchestration.consumption_policy import register_policy

    return register_policy(root, {**LIMITS, **overrides}, "prueba", "Presupuesto ficticio")
