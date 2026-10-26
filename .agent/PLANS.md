# ExecPlans del sistema de producción

Este documento establece cómo planear y ejecutar trabajo de ingeniería amplio en este repositorio. Un ExecPlan es una especificación viva que permite a una persona o a un agente implementar una capacidad completa, verificarla y reanudarla sin depender del historial de conversación.

Cuando una tarea implique una capacidad nueva, un cambio transversal, una migración o una refactorización significativa, se debe crear o actualizar un ExecPlan antes de modificar el código. Los arreglos pequeños y locales no requieren uno.

## Requisitos obligatorios

Cada ExecPlan debe ser autosuficiente. Debe explicar el objetivo, el estado actual del repositorio, las palabras especializadas que use, los archivos relevantes, el orden de trabajo, los comandos y la evidencia observable de que la capacidad funciona. No puede depender de enlaces externos ni de conocimiento implícito para que una persona nueva ejecute el plan.

El plan describe comportamiento comprobable. No basta con enumerar clases, módulos o cambios internos: debe explicar qué podrá hacer el usuario después y cómo demostrarlo.

El plan es un documento vivo. Quien lo ejecute debe mantener actualizadas las secciones `Progress`, `Surprises & Discoveries`, `Decision Log` y `Outcomes & Retrospective`. Cada pausa debe dejar el documento listo para reanudar el trabajo sin reconstruir lo ocurrido desde el chat.

Un ExecPlan describe el estado presente y lo que falta; no es una bitácora. El historial vive en Git. Véase «Tamaño y vigencia».

Las rutas se escriben relativas a la raíz del repositorio. Los comandos incluyen su directorio de ejecución. Las referencias a símbolos nombran el módulo y el símbolo. Cuando se agrega una dependencia, el plan explica para qué se necesita.

El trabajo avanza de un hito al siguiente mientras no exista un checkpoint humano definido en `AGENTS.md`, una entrada indispensable ausente o un bloqueo real. Las decisiones rutinarias de implementación se registran y se resuelven dentro del plan.

## Formato del documento

Un archivo dedicado exclusivamente a un ExecPlan usa Markdown normal, sin envolver todo su contenido en un bloque de código. Debe contener las secciones siguientes.

### Purpose / Big Picture

Explica el problema y el resultado visible para el usuario. Incluye una demostración breve de la conducta final.

### Progress

Lista con casillas y fechas. Refleja hechos, no intenciones. Si una tarea queda a medias, divide lo terminado de lo pendiente.

Formato:

    - [x] 2026-09-06 01:40Z — Resultado terminado.
    - [ ] Resultado pendiente.

### Surprises & Discoveries

Registra comportamientos inesperados, restricciones encontradas y evidencia breve. Si no hay hallazgos, se indica expresamente.

### Decision Log

Registra cada decisión material con su razón y fecha. Incluye alternativas solo cuando ayudan a entender el costo o la consecuencia de la decisión tomada.

### Outcomes & Retrospective

Compara el resultado con el propósito original al terminar un hito grande o el plan completo. Registra capacidades entregadas, trabajo pendiente y lecciones aplicables.

### Context and Orientation

Describe el estado relevante del repositorio como si el lector nunca lo hubiera visto. Define términos locales, explica cómo se relacionan los componentes y nombra los archivos existentes que condicionan el trabajo.

### Plan of Work

Expone la secuencia de cambios en prosa. Divide una capacidad grande en hitos que produzcan resultados verificables e independientes. Cada hito debe indicar alcance, archivos esperados, comportamiento y prueba.

### Concrete Steps

Proporciona comandos exactos, su directorio de trabajo y la salida esperada. Los comandos deben poder repetirse o deben explicar cómo recuperarse de una ejecución parcial.

### Validation and Acceptance

Define aceptación mediante entradas y resultados observables. Incluye pruebas automatizadas cuando validen conducta importante y una demostración de extremo a extremo para el flujo principal.

### Idempotence and Recovery

Explica qué operaciones son seguras de repetir, cómo se conservan datos aprobados, qué escrituras requieren atomicidad y cómo recuperar una ejecución interrumpida sin duplicar trabajo ni consumo externo.

### Artifacts and Notes

Conserva fragmentos cortos de salidas, diffs o evidencia que ayuden a revisar el resultado. Evita volcar registros extensos.

### Interfaces and Dependencies

Define dependencias, protocolos, modelos y firmas que deben existir al terminar. Las interfaces deben ser específicas para que distintas implementaciones compatibles produzcan el mismo comportamiento.

## Reglas de mantenimiento

Al modificar un ExecPlan se debe actualizar también `Progress` y, cuando corresponda, el registro de decisiones y descubrimientos. Un cambio de dirección debe explicar por qué se tomó.

Los hitos pueden incluir trabajo exploratorio o un prototipo cuando reduzcan una incertidumbre técnica. Ese trabajo debe tener una forma clara de ejecución, un criterio para conservarlo o descartarlo y una conclusión registrada.

Las pruebas se colocan cerca de la capacidad que justifican. Se priorizan transiciones de estado, contratos, reanudación, escrituras seguras e integraciones externas; no se crean pruebas que solo repitan literalmente la implementación.

## Tamaño y vigencia

Un ExecPlan se reescribe, no se alarga. Cada edición sustituye el texto que dejó
de ser cierto en lugar de agregar un párrafo debajo. Reglas:

- `Progress` contiene lo pendiente y lo terminado del hito en curso. Al cerrar un
  hito, sus entradas se reducen a una sola línea con fecha y resultado.
- `Surprises & Discoveries` y `Decision Log` conservan únicamente lo que sigue
  condicionando trabajo pendiente. Una decisión sustituida se elimina. Una
  decisión que ya es una regla permanente del sistema se traslada a
  `AGENTS.md` o a `arquitectura/` y se borra del plan.
- `Outcomes & Retrospective` es un solo resumen vigente; se reescribe en cada
  cierre de hito.
- No se agregan notas de revisión, bitácoras de sesión, relatos de pilotos ni
  conteos de pruebas históricos. `git log` y `git show` son el historial.
- Un plan activo no supera 300 líneas. Si las necesita, el trabajo se divide en
  otro plan.
- Al completarse, el plan se reduce a un acta de cierre de 60 líneas como máximo:
  qué entregó, dónde quedó documentado de forma permanente, qué quedó fuera y el
  commit donde puede consultarse la versión íntegra.

## Planes

- [`execplans/motor_produccion.md`](./execplans/motor_produccion.md) — cerrado.
- [`execplans/automatizacion_comercial.md`](./execplans/automatizacion_comercial.md)
  — cerrado.
- [`execplans/auditoria_escalabilidad_cero_toques.md`](./execplans/auditoria_escalabilidad_cero_toques.md)
  — activo.
- [`execplans/adquisicion_fuentes.md`](./execplans/adquisicion_fuentes.md) —
  planificado.
- [`execplans/musica_generada.md`](./execplans/musica_generada.md) —
  activo.
- [`execplans/afirmaciones_con_fuente.md`](./execplans/afirmaciones_con_fuente.md)
  — activo.
- [`execplans/reintento_con_diagnostico.md`](./execplans/reintento_con_diagnostico.md)
  — cerrado.
- [`execplans/facebook_reel.md`](./execplans/facebook_reel.md) — cerrado.
- [`execplans/portadas_shorts.md`](./execplans/portadas_shorts.md) — activo.
- [`execplans/intro_outro_youtube.md`](./execplans/intro_outro_youtube.md) —
  cerrado.
- [`execplans/portada_conductor.md`](./execplans/portada_conductor.md) — cerrado.
