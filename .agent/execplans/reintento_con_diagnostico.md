# Reintento con diagnóstico

## Purpose / Big Picture

Cuando el motor rechaza la salida de un agente con modelo, cobra el intento y la
vuelve a pedir exactamente igual: el agente no sabe qué falló y suele repetir el
error. Ejemplo real (video de Wall Street, 2026-10-14): Claim Auditor entregó tres
veces extractos con huecos (`claim_excerpt_not_literal` en `claim_002` y
`claim_006`) y el video se bloqueó con `OUTPUT_REJECTED`.

Al terminar, cada reintento lleva una nota de rechazo con el código del motor y
los identificadores concretos de la salida que fallaron (afirmaciones, escenas,
campos). El reintento sigue siendo el mismo trabajo: cuenta dentro de
`max_attempts_per_work`, no cobra doble y el recibo conserva la nota. Ninguna
instrucción de agente cambia, así que no se revisan perfiles de ejecución.

## Progress

- [x] 2026-10-14 — Plan acordado con el usuario.
- [x] 2026-10-15 — H1 — Campo `retry_note` fuera de la huella del trabajo; OpenAI
  y Gemini lo envían como `previous_rejection` (`agents/retry_note.py`). Por ahora
  la nota es solo el código: `output_schema_invalid` o el de `INCOMPLETE_OUTPUT`.
  Prueba en `tests/test_retry_note.py`.
- [x] 2026-10-15 — H2 — Rechazos del motor con detalle (`domain/output_rejection.py`).
  Se reintentan además los 17 códigos de `CORRECTABLE_OUTPUT`. Pruebas en
  `tests/test_rejection_detail.py` y una aserción en `tests/test_music_guide.py`.
  Las pruebas de H1 y H2 se compactaron a tres por pedido del usuario; suite: 607.
- [ ] H3 — Pospuesto (2026-10-15). Errores de esquema con la ruta del campo.
- [ ] H4 — Pospuesto (2026-10-15). Al reanudar tras un bloqueo, el primer intento
  nuevo recibe la nota.
- [x] 2026-10-15 — Plan cerrado con H1 y H2; razones en el Decision Log.

## Surprises & Discoveries

- Hoy solo se reintentan, tras `validate_output`, los códigos de
  `INCOMPLETE_OUTPUT` (`known_failures.py`), todos de Claim Auditor. Otros
  rechazos del motor (por ejemplo, la guía musical que no cubre todos los cortes)
  no se reintentan: el recibo se registra y el flujo se bloquea con
  `OUTPUT_REJECTED`. Los errores de esquema sí se reintentan porque llegan como
  `ModelBehaviorError` (OpenAI) o `gemini_invalid_result` (Gemini).

## Decision Log

- 2026-10-14 — **La nota va fuera de la huella del trabajo.** `work_key` hoy es la
  huella de toda la solicitud salvo `request_id` y `revision`; la nota se excluye
  también. Si cambiara la huella, cada reintento contaría como trabajo nuevo y se
  saltaría el límite de intentos y de revisiones.
- 2026-10-14 — **Sin cambios de instrucciones.** La nota se explica sola («tu salida
  anterior fue rechazada por…; corrige solo eso y conserva lo demás»). Cambiar
  instrucciones obligaría a revisar el perfil de cada video en curso.
- 2026-10-14 — **La nota solo lleva códigos del motor e identificadores de la
  salida del propio agente.** Nunca texto ni cuerpo del proveedor, prompts ni
  credenciales, igual que `safe_diagnostic`.
- 2026-10-15 — **Una caída del servidor no genera nota.** `rejection_note` solo
  responde a rechazos de la salida (esquema o cobertura). Un 5xx no le dice nada
  al modelo; si llega después de un rechazo, el siguiente intento conserva la nota
  anterior.
- 2026-10-15 — **Sin nota, la solicitud se serializa igual que antes.** El campo se
  omite cuando es `None`, así que `request_id` y los recibos existentes no cambian.

- 2026-10-15 — **Qué rechazos se reintentan (acordado con el usuario).** Además de
  los cuatro de cobertura del Claim Auditor:
  - guía musical que no cubre cada corte una vez y en orden;
  - cobertura, fuentes y recetas del plan visual;
  - cortes repetidos o inexistentes de Host Segments;
  - capítulos de Metadata sin tiempos;
  - veredicto del Validator que no corresponde a su pasada;
  - identificadores, fuentes y URLs de cada afirmación del Claim Auditor, incluidas
    `claim_source_not_retrieved` y `claim_inaccessible_without_retrieval_failure`.
    Las copias entregadas las registra el motor y el modelo no puede inventarlas;
    el reintento pasa por las mismas barreras.
- 2026-10-15 — **Siguen bloqueando.** `claim_retrieval_not_in_brief`, porque sería
  una falla del motor, y las fuentes del Research Producer, que ya tienen su propio
  camino de regreso. Tampoco se reintenta una cuarta pasada del Validator.
- 2026-10-15 — **El Claim Auditor reporta todas las afirmaciones fallidas.** Antes
  se detenía en la primera. Se revisa código por código, en el mismo orden de
  gravedad, y se reportan todas las afirmaciones que fallan el primer código
  afectado.
- 2026-10-15 — **Identificadores seguros.** Solo pasan identificadores de hasta 40
  caracteres sin espacios (`safe_ids`), como máximo 12. Las afirmaciones se
  numeran por el motor; un identificador libre del modelo con espacios se descarta.

- 2026-10-15 — **H3 pospuesto, sin evidencia.** En las bitácoras de consumo de
  todos los videos hay cero `ModelBehaviorError` y cero `gemini_invalid_result`:
  los proveedores ya fuerzan el esquema. H1 cubre el caso con la nota genérica
  `output_schema_invalid`. El usuario prefiere prevenir con esquemas precisos,
  como el de Lyria (listas cerradas como `enum`), antes que corregir después.
  Se descartó auditar todos los esquemas por sobreingeniería. **Se retoma** cuando
  la bitácora registre uno de esos errores; entonces se corrige el esquema de ese
  agente, verificando en la documentación oficial qué acepta su proveedor.
- 2026-10-15 — **H4 pospuesto, caso raro.** Tras tres intentos rechazados,
  `reserve` ya no admite otro intento del mismo trabajo. Reanudarlo exige que el
  usuario suba `max_attempts_per_work` y use `--reintentar-seguro`. El bloqueo de
  Wall Street no era este caso: se resolvió cambiando instrucciones, lo que crea
  una huella y un trabajo nuevos. Sin nota, ese intento extra queda igual que
  antes de H1. **Se retoma** si un video llega a reanudarse de esa forma. La
  versión mínima toma la nota del rechazo que detecta la revisión del recibo, sin
  leer la bitácora.

## Outcomes & Retrospective

Cerrado el 2026-10-15 con H1 y H2.

- Cada reintento de un mismo trabajo lleva la nota del rechazo anterior. La nota
  trae el código del motor y las partes que fallaron (afirmaciones, cortes,
  visuales, segmentos). Nunca lleva texto del proveedor.
- Además de los cuatro rechazos de cobertura del Claim Auditor, se reintentan 17
  códigos corregibles (`CORRECTABLE_OUTPUT`). Antes bloqueaban al primer intento.
- El caso que motivó el plan, extractos con huecos en dos afirmaciones de Wall
  Street, hoy produciría un reintento con la nota
  `claim_excerpt_not_literal: claim_002, claim_006`. Es una deducción a partir de
  las pruebas; no se volvió a correr ese video.
- Pendiente de comprobar en el siguiente video real: que el recibo del reintento
  muestre la nota (criterio de aceptación de este plan).

Lección: dos hitos se pensaron para casos que no se habían visto. Antes de
construir, revisar en las bitácoras reales si el problema ocurre.

## Context and Orientation

- `src/produccion/orchestration/metered_execution.py` — `execute_metered`: reserva,
  llama al ejecutor, valida y registra. Los reintentos ocurren en su ciclo
  `while result is None` mediante `charge_and_retry` (cobra el intento y repite).
  Dos fuentes de rechazo: la excepción del ejecutor (`known_failure`) y el
  `ValueError` de `engine.validate_output` (`retryable_output`).
- `src/produccion/storage/consumption_receipts.py` — `work_key(request)` y el
  recibo que guarda solicitud y resultado.
- `src/produccion/agents/contracts.py` — `AgentRequest`, el sobre que reciben los
  ejecutores.
- `src/produccion/agents/openai_executor.py` y `gemini_executor.py` — arman el
  mensaje al modelo con `agent_id` y la entrada; `safe_diagnostic` y
  `gemini_invalid_result` describen fallas sin texto remoto.
- `src/produccion/orchestration/known_failures.py` — qué fallas se cobran y
  repiten.
- Validadores del motor: `orchestration/claims.py` (`ClaimAuditViolation`),
  `music_guide.py`, `hito7.py`, `visual.py`, `engine.py` (`ContractViolation`).
- Huella: identificador de un trabajo calculado sobre la solicitud; con ella se
  cuentan intentos y se reutilizan recibos.

## Plan of Work

**H1 — El sobre.** `AgentRequest` gana `retry_note: str | None = None`.
`work_key` lo excluye. `engine.prepare` acepta la nota. En `execute_metered`,
cuando `charge_and_retry` concede otro intento, la siguiente solicitud lleva la
nota del rechazo (por ahora el motivo que ya existe). OpenAI y Gemini añaden al
mensaje un campo `previous_rejection` solo si hay nota. Pruebas: un ejecutor que
falla una vez y luego acierta; el segundo `request` trae la nota, `work_key` es
igual en ambos y el registro de consumo queda `consumed, received`.

**H2 — Detalle de los rechazos del motor.** Las violaciones llevan, además del
código, una lista corta de identificadores (`claim_002`, `escena_003`, cortes
faltantes). Se decide con el usuario qué rechazos pasan a reintentarse (al menos
la cobertura de la guía musical). La nota resultante, por ejemplo:
`claim_excerpt_not_literal: claim_002, claim_006 — el extracto debe ser un solo
tramo continuo del guion`.

**H3 — Errores de esquema.** Investigar si el error del SDK de OpenAI expone las
rutas de campo de Pydantic sin el cuerpo de la respuesta; en Gemini el motor ya
valida con `model_validate_json` y puede tomar `loc`. Si OpenAI no lo permite de
forma segura, la nota queda genérica («no cumplió el esquema»). Criterio para
conservar el prototipo: ninguna prueba encuentra texto de la respuesta en la nota.

**H4 — Entre ejecuciones.** El motivo del intento cobrado se guarda en la bitácora
(`resolution_reason`); al reanudar un trabajo cuyo último intento fue cobrado por
rechazo, la primera solicitud nueva lleva esa nota.

## Concrete Steps

Desde `/ruta/local/produccion3`:

    uv run python -m pytest -q tests/test_retry_note.py
    uv run ruff check src tests
    uv run python -m pytest -q

Resultado esperado: todas las pruebas pasan y ruff no reporta errores.

## Validation and Acceptance

- Un rechazo reintentable produce un segundo intento con la nota y el mismo
  `work_key`; el tercer rechazo bloquea como hoy.
- La nota nunca contiene texto del proveedor (prueba con un cuerpo marcado
  `PRIVATE_REMOTE_BODY`).
- En el siguiente video real, el recibo del reintento muestra la nota.

## Idempotence and Recovery

Los recibos existentes siguen reproduciéndose: la nota no forma parte de la
huella. Revertir un hito no deja datos incompatibles porque el campo es opcional.

## Artifacts and Notes

Ninguno todavía.

## Interfaces and Dependencies

- `AgentRequest.retry_note: str | None`.
- `WorkflowEngine.prepare(state, agent_id, payload, executor, retry_note=None)`.
- `rejection_note(error) -> str | None` en `known_failures.py`.
- Sin dependencias nuevas.
