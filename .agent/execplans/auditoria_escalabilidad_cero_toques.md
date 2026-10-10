# Auditar y simplificar el motor para producir desde una idea sin checkpoints humanos

Estado: **EN CURSO** — el corredor comercial ya no pide aprobar el brief; faltan
auditoría, núcleo único, retiro del modo supervisado y entrada por idea.

Este ExecPlan se mantiene conforme a [`.agent/PLANS.md`](../PLANS.md). La
adquisición escalonada de fuentes se separó en
[`adquisicion_fuentes.md`](./adquisicion_fuentes.md).

## Purpose / Big Picture

Después de configurar una vez canal, proveedores, presupuesto y carpeta de
proyectos, el usuario entrega solamente una idea. El motor crea el proyecto,
investiga, autoriza el brief mediante controles automáticos, escribe, audita,
produce y entrega `READY_FOR_EDIT`. No pide aprobar brief, guion, audio, visuales
ni miniatura.

Quitar checkpoints humanos no quita controles. Validator, Claim Auditor,
Production Reviewer y Production Validator siguen siendo barreras
independientes. Credenciales ausentes, cuota agotada, resultado externo incierto,
evidencia inaccesible o archivos corruptos son incidentes operativos: dejan el
proyecto bloqueado, y repetir el mismo comando reanuda sin duplicar gasto.

Demostración final por video:

    cd /ruta/local/produccion3
    uv run produccion producir --idea "IDEA DEL VIDEO"

La salida muestra la ruta creada y termina en `READY_FOR_EDIT` o en un bloqueo
explícito y recuperable. No se automatizan iMovie ni la publicación en YouTube.

## Progress

- [x] 2026-10-05 — Línea base: 480 pruebas, 172 archivos y 13,786 líneas de
  producto; `engine.py` con 796 líneas y 26 dependencias internas.
- [x] 2026-10-08 — El corredor comercial sustituye la aprobación humana del brief
  por `BriefAuthorization` (`10_manifiestos/autorizacion_brief_vNNN.json`),
  ligada a proyecto, versión y hash; en real exige preflight. 483 pruebas.
- [x] 2026-10-09 — Primer video real sin aprobaciones humanas: `ia_quita_empleo`
  llegó a `READY_FOR_EDIT` (12:55 de narración, 34 visuales, 0 `ApprovalRecord`).
  Se detuvo cuatro veces por causas operativas, ya corregidas de forma general:
  URLs no consultadas vuelven a Research con diagnóstico
  (`orchestration/research_feedback.py`), Visual Producer conoce los límites de
  la receta y la política canónica permite 50 imágenes.
- [x] 2026-10-09 — `REVIEW_LIMIT` tiene salida automática: tres rechazos abren un
  único replanteamiento del autor (`orchestration/review_reframing.py`); solo
  agotar la segunda ronda bloquea.
- [x] 2026-10-09 — Video base ensamblado localmente tras `READY_FOR_EDIT`, con
  Ken Burns por reglas, guía de escenas y mezcla nivelada de las pistas que
  coloque el usuario (`arquitectura/video_base.md`). Probado con un video real.
- [ ] Añadir la revisión independiente del brief (conflicto, evidencia, límites)
  antes de Editorial; hoy los controles son contrato, hash y preflight.
- [x] 2026-10-08 — La segunda tanda de Investigación se abre por política
  (`policy_batch_if_exhausted`, autoridad `commercial_policy`); solo agotar
  ambas tandas bloquea.
- [ ] Decidir si el modo `supervisado`, `aprobar brief/guion` y
  `ejecutar --hasta-checkpoint` se retiran o quedan como compatibilidad.
- [ ] Publicar el inventario de módulos, transiciones y pruebas en
  `.agent/audits/escalabilidad_cero_toques/`.
- [ ] Construir un núcleo único de transición y reanudación.
- [x] 2026-10-09 — `produccion configurar` y `produccion producir --idea` crean el
  proyecto y corren hasta `READY_FOR_EDIT` o un bloqueo
  (`orchestration/idea_production.py`, `produce_cli.py`). Sin prueba real todavía.
- [ ] Consolidar módulos y pruebas según la auditoría.
- [ ] Validar con recorrido simulado, multiproveedor interceptado y piloto real.

## Surprises & Discoveries

- Las 480 pruebas no son duplicados literales: modelan combinaciones de
  reanudación, integridad, consumo y revisiones sobre varias rutas de
  orquestación. Reducirlas con seguridad exige consolidar primero el producto.
- `src/produccion/orchestration/` concentra 5,280 líneas, casi 38 % del
  producto. `WorkflowEngine`, `AutomationRunner` y `ProductionCoordinator`
  deciden por separado qué sigue y cómo bloquearse.
- `WorkflowEngine.advance` (comando `ejecutar`) todavía se detiene en el brief
  aun en modo comercial; solo `AutomationRunner` lo autoriza.
- En una copia del repositorio, `.venv/bin/pytest` conserva el intérprete de la
  carpeta original. Usar `uv run python -m pytest`.

## Decision Log

- No hacer una reescritura total: la suite verde contiene invariantes valiosas
  de integridad, consumo y recuperación; se migra por fronteras.
- «Cero validaciones» significa cero aprobaciones editoriales por video. Los
  bloqueos por secretos, presupuesto, evidencia imposible o estado externo
  incierto siguen siendo explícitos.
- Una autorización técnica nunca se guarda como aprobación humana.
- La autorización del brief se aplica en `AutomationRunner`, no en
  `WorkflowEngine.advance`, para no cambiar proyectos supervisados. Un proyecto
  comercial antiguo detenido en el brief se autoriza solo cuando alguien ejecuta
  de nuevo `flujo automatico`; abrirlo o consultarlo no lo modifica.
- La limpieza no persigue un número de pruebas o módulos. Cada prueba que
  sobreviva protege una conducta única.
- Los manifiestos históricos siguen siendo legibles y verificables. No se
  mantienen dos núcleos de negocio.

## Outcomes & Retrospective

El recorrido comercial simulado llega de la idea a `READY_FOR_EDIT` con cero
`ApprovalRecord`. Falta todo lo demás del plan.

## Context and Orientation

`src/produccion/domain/` contiene estados y contratos persistentes;
`storage/` protege manifiestos, hashes y publicación atómica; `agents/` define
contratos y adaptadores; `integrations/` son fronteras con servicios y
renderers; `orchestration/` coordina todo.

`InvestigationCoordinator.accept()` deja cada brief en
`AWAITING_BRIEF_APPROVAL`. En modo comercial, `AutomationRunner` ejecuta la
acción `autorizar_brief` (`orchestration/brief_authorization.py`), que escribe
la autorización, incrementa `editorial_cycle` y pasa a `WRITING`.
`storage/authorization.py` acepta esa autorización o una aprobación humana, y
`ProjectStore` protege la transición. En modo supervisado,
`WorkflowEngine.record_approval()` sigue registrando `ApprovalRecord`.
`orchestration/research_authorization.py` abre por política la única segunda
tanda de fuentes; el comando `flujo autorizar-segunda-investigacion` queda solo
para proyectos antiguos.

El recorrido del usuario está fragmentado: crear perfil y proyecto, fijar
ejecución, escribir un JSON de idea y ejecutar el corredor. La configuración
inicial reusable debe separarse de la entrada por video, que es solo la idea.

## Plan of Work

### Hito 0 — Inventario antes de borrar

Crear `.agent/audits/escalabilidad_cero_toques/` con `modulos.csv` (capa,
líneas, fan-in, fan-out, responsabilidad y disposición), `pruebas.csv` (conducta
protegida, riesgo, duración y disposición), `transiciones.md` (flujo actual y
objetivo) e `informe.md` (diez problemas máximos por impacto). Se genera con
herramientas de solo lectura. No se elimina ningún archivo productivo.

### Hito 1 — Cerrar la autoridad del brief

Añadir la revisión independiente del brief antes de Editorial y registrarla
entre los `controls` de `BriefAuthorization`. Si falla, el diagnóstico vuelve a
Research Producer dentro del presupuesto. La segunda tanda de Investigación se
abre ya por política; al agotar ambas el proyecto queda bloqueado con evidencia
y siguiente acción. Toda autorización se invalida si cambia el
hash del brief, la política o el perfil.

### Hito 2 — Un solo núcleo de decisiones

Extraer de `WorkflowEngine`, `AutomationRunner` y `ProductionCoordinator` una
máquina de pasos única. Dado un estado devuelve una sola decisión: ejecutar
especialista, ejecutar operación local, terminar o bloquear. La decisión no
escribe; el ejecutor aplica el paso mediante `ProjectStore`. Se migra una etapa
a la vez (Investigación, Editorial, Audio, Visual y Hito 7, Control y Entrega) y
la rama vieja se elimina solo cuando pasan sus pruebas.

### Hito 3 — Retirar el recorrido supervisado

Según la decisión pendiente: eliminar `aprobar brief/guion`,
`ejecutar --hasta-checkpoint` y el modo `supervisado` para proyectos nuevos,
conservando la lectura y verificación de manifiestos históricos.

### Hito 4 — Entrada única por idea

`produccion producir` crea un identificador y una carpeta únicos dentro de la
raíz autorizada en `/ruta/local/proyectos_videos`, escribe la entrada
canónica, fija las instantáneas de configuración y ejecuta el corredor. La
creación de carpeta es atómica y nunca reutiliza una ocupada. Una opción de
reanudación recibe el ID o la ruta y nunca crea un segundo proyecto. La CLI
ofrece salida humana y `--json`, con códigos distintos para completo, bloqueado
y error local.

### Hito 5 — Consolidar módulos y pruebas

Aplicar las disposiciones del Hito 0: fusionar módulos que solo pasan
argumentos o repiten guardas, centralizar la resolución de artefactos activos y
autoridad, parametrizar variantes del mismo contrato y dejar pocos recorridos
completos. Una prueba se elimina solo si otra protege la misma conducta o si la
conducta desapareció. La suite completa debe bajar de 120 segundos.

### Hito 6 — Piloto

Un piloto real, con autorización explícita para consumir proveedores, inicia con
una idea y termina en `READY_FOR_EDIT` con cero `ApprovalRecord`. El informe
enumera consumo, reintentos, bloqueos recuperados, tiempo y toda intervención
operativa.

## Concrete Steps

Desde `/ruta/local/produccion3`, siempre dentro de `.venv`:

    uv sync --locked
    uv run produccion doctor
    uv run ruff check .
    uv run python -m pytest -q --durations=50
    git diff --check

Durante la migración, ejecutar primero la familia tocada:

    uv run python -m pytest -q tests/test_brief_authorization.py tests/test_automation_runner.py
    uv run python -m pytest -q tests/test_commercial_mode.py tests/test_projects.py

Al cerrar cada hito se ejecuta la suite completa y se anota aquí conteo y tiempo.

## Validation and Acceptance

1. Con configuración inicial válida, una sola idea crea un proyecto y llega a
   `READY_FOR_EDIT` sin pedir confirmaciones editoriales.
2. El manifiesto final no contiene aprobaciones humanas inventadas; contiene
   decisiones técnicas ligadas a hashes y políticas.
3. Los cuatro revisores siguen siendo independientes del autor que revisan.
4. Un rechazo editorial o factual vuelve al especialista correcto respetando
   límites; no abre una cuarta ronda.
5. Un fallo de proveedor después de reservar o recibir respuesta reanuda sin
   repetir llamada ni gasto.
6. Presupuesto agotado o secreto ausente produce un bloqueo con código seguro y
   acción concreta.
7. Repetir el comando sobre un proyecto completo no cambia bytes, revisiones,
   recibos ni consumo, y dos procesos no ejecutan el mismo paso.
8. Los proyectos históricos conservan bytes e integridad al leerse.
9. Ruff, `git diff --check` y toda la suite pasan en menos de 120 segundos.

## Idempotence and Recovery

Cada paso autónomo usa una clave derivada de proyecto, etapa, artefactos de
entrada, instrucciones, perfil y política; un resultado ya recibido se
reutiliza. Un estado externo incierto permanece bloqueado hasta reconciliarlo.
La creación por idea reserva la carpeta mediante operación exclusiva. Si un hito
falla, se conserva el camino anterior hasta que pasen las pruebas del nuevo. No
se usa `git reset` ni se revierten cambios ajenos.

## Artifacts and Notes

    483 passed (2026-10-08, uv run python -m pytest)
    producto: 172 archivos / 13,786 líneas al 2026-10-05
    engine.py: 796 líneas / 26 dependencias internas

No se guarda en este repositorio ninguna idea, fuente, audio, visual,
manifiesto de video ni paquete `READY_FOR_EDIT`.

## Interfaces and Dependencies

    class StepDecision:
        step_id: str
        kind: Literal["agent", "local", "complete", "blocked"]
        actor: str | None
        input_hashes: dict[str, str]
        authority: str

    class RunResult:
        status: Literal["READY_FOR_EDIT", "BLOCKED", "ACTION_LIMIT"]
        project_root: Path
        project_revision: int
        block_code: str | None

    def next_step(state: ProjectState) -> StepDecision: ...
    def execute_step(root, decision, services) -> ProjectState: ...
    def run_until_terminal(root, services, *, max_steps: int) -> RunResult: ...

`BriefAuthorization` vive en `src/produccion/domain/promotion.py` y no
sobrecarga `ApprovalRecord`. `ProjectStore` sigue siendo la única frontera de
persistencia. Los adapters OpenAI, Gemini y ElevenLabs permanecen detrás de
interfaces inyectables. No se añade una dependencia de producción para la
auditoría.
