# Ninguna afirmación de hecho sin fuente llega a la voz

Estado: **ACTIVO** — hitos 1 a 3 terminados; falta la prueba en un video nuevo.

Este ExecPlan se mantiene conforme a [`.agent/PLANS.md`](../PLANS.md).

## Purpose / Big Picture

Un video entregado dijo «SpaceX es una empresa privada» sin que ninguna fuente lo
respaldara. La frase nació en la sección Límites del brief, que no exige fuente,
y el Claim Auditor no la revisó porque nada lo obliga a cubrir oraciones sin
cifras. El resultado buscado es que toda oración del guion quede clasificada por
el auditor y que el estado actual de una empresa provenga siempre de una fuente
fechada, nunca de la memoria del modelo.

Demostración: un guion con una oración factual que el auditor no mapea deja de
aprobarse; la auditoría se repite sola y, si la oración no tiene respaldo, el
guion vuelve al Writer.

## Progress

- [x] 2026-10-11 — Causa identificada y plan acordado con el usuario.
- [x] 2026-10-11 — Hito 1: el auditor clasifica todas las oraciones del guion; una
  auditoría incompleta se cobra y se repite sola, y bloquea solo al agotar intentos.
- [x] 2026-10-11 — Hito 2: límites tipados (`sin_evidencia` o `hecho` con fuente),
  sección `Protagonistas` con fuente obligatoria, y Writer limitado a afirmar
  solo lo que el brief respalda con fuente. La fecha de cada dato es del hito 3.
- [x] 2026-10-11 — Hito 3: `published_on` en cada fuente, `as_of` en cada hecho,
  fecha de referencia para Research Producer, Writer y Claim Auditor, y fuente
  fechada obligatoria para el estado de un protagonista.
- [ ] Hito 4 — Prueba en un video nuevo.

## Surprises & Discoveries

- El brief exige fuente solo en `datos_brutales`, `hechos_sorprendentes` y
  `contradicciones`; `limites` y las cinco secciones narrativas son texto libre.
- El auditor mapeó 15 afirmaciones para 39 cortes. El código solo le exige cubrir
  los números escritos con dígitos (`orchestration/claim_coverage.py`).
- Una auditoría que incumple una regla de cobertura bloqueaba el video con
  `OUTPUT_REJECTED` en vez de repetirse.
- El candado garantiza que ninguna oración quede sin clasificar; no garantiza que
  el modelo clasifique bien. Declarar narrativa una oración factual sigue siendo
  posible y solo lo frenan las instrucciones.
- Las fuentes guardan `accessed_on`, no la fecha de publicación, y ningún agente
  recibe la fecha actual.

## Decision Log

- 2026-10-11 — **La cobertura se deriva de los extractos literales.** Una oración
  queda cubierta cuando todas sus letras y cifras caen dentro del `script_excerpt`
  de alguna afirmación, o cuando el auditor la declara narrativa por su
  identificador. Razón: obliga a citar la oración factual completa y no añade un
  segundo mapa que mantener.
- 2026-10-11 — **Una auditoría incompleta se cobra y se repite** dentro de
  `max_attempts_per_work`; solo al agotar los intentos bloquea. Razón: la omisión
  es del auditor y no debe detener el video ni devolver el guion al Writer.
- 2026-10-11 — **La antigüedad máxima de una fuente no es un candado.** Una
  ventana fija rechazaría briefs válidos y detendría videos; se exige fecha y se
  obliga a decirla en la voz. Se reconsidera si un video real lo amerita.
- 2026-10-11 — **No se diseña compatibilidad con videos anteriores.**

## Outcomes & Retrospective

Sin resultados todavía.

## Context and Orientation

`agentes/departamentos/editorial/claim_auditor.md` instruye al auditor.
`src/produccion/domain/claims.py` define `ClaimAuditInput` y `ClaimAudit`.
`src/produccion/orchestration/claims.py: ClaimAuditCoordinator.validate` aplica las
reglas deterministas y lanza `ClaimAuditViolation` con un código cerrado.
`src/produccion/orchestration/metered_execution.py: execute_metered` reserva,
ejecuta y registra cada llamada comercial. Una *oración* es el tramo del guion
entre dos signos de cierre seguidos de espacio, o entre párrafos.

## Plan of Work

**Hito 1.** `orchestration/claim_coverage.py` divide el guion en oraciones con
identificador `oNNN` y calcula las que no quedan cubiertas. `ClaimAuditInput`
entrega esa lista al auditor y `ClaimAudit` gana `narrative_sentence_ids`. El
coordinador rechaza con `sentence_not_classified` o `narrative_sentence_unknown`.
`execute_metered` valida la salida antes de registrarla y repite la llamada
cuando el código es de cobertura. Las instrucciones del auditor explican la
clasificación, que el estado actual de una empresa es un hecho material aunque no
lleve cifras, y que `RESPALDADA` exige respaldo de todo lo afirmado en el extracto.

**Hito 2.** `agents/contracts.py`: `EvidenceLimit`, `EntityProfile` y
`ResearchOutput.sourced_facts()`. Las instrucciones de Research Producer prohíben
escribir de memoria el estado actual y meter hechos en secciones narrativas; las
del Writer le impiden afirmar lo que el brief no respalda con fuente. Ninguna
revisión independiente lee el brief: que un límite factual se declare
`sin_evidencia` solo lo frenan las instrucciones y, después, el auditor del guion.

**Hito 3.** `ResearchSource.published_on` y `EvidenceFact.as_of` en
`agents/contracts.py`. La fecha de referencia es la de creación del proyecto
(`orchestration/departments.py: reference_date`), para que reanudar otro día no
cambie las entradas ya registradas. El contrato exige que cada hecho de
`Protagonistas` cite al menos una fuente con fecha. Qué tan reciente debe ser la
fuente no se exige en código: lo piden las instrucciones y lo juzga el auditor.

## Validation and Acceptance

- Una auditoría que omite una oración no se registra como recibida y se repite.
- Una oración declarada narrativa con un identificador inexistente se rechaza.
- Un extracto que cita solo parte de una oración factual no la cubre.
- La suite completa y Ruff pasan.

## Idempotence and Recovery

La repetición usa la misma reserva y el mismo trabajo; cada intento se cobra y
cuenta contra `max_attempts_per_work`. Al agotarse, el bloqueo conserva el
diagnóstico y `--reanudar` permite un reintento seguro, como hoy.

## Interfaces and Dependencies

- `claim_coverage.sentences(script) -> list[(id, inicio, fin, texto)]`.
- `claim_coverage.uncovered_sentences(script, excerpts, narrative_ids) -> list[id]`.
- `ClaimAuditInput.sentences: list[ScriptSentence]`.
- `ClaimAudit.narrative_sentence_ids: list[Text]`.
- `known_failures.retryable_output(error) -> str | None`.
- Sin dependencias nuevas.
