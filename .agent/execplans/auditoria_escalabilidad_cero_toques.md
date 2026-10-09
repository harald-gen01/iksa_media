# Auditar y simplificar el motor para producir desde una idea sin checkpoints humanos

Estado: **EN CURSO — el checkpoint humano del brief ya no existe en el corredor
comercial; auditoría, núcleo único, adquisición y entrada por idea pendientes**.

Este ExecPlan es un documento vivo y debe mantenerse conforme a
`.agent/PLANS.md`. Complementa el plan ya completado
`.agent/execplans/automatizacion_comercial.md`: aquel demostró el recorrido con
una aprobación humana del Research Brief; este plan elimina esa aprobación del
recorrido ordinario y reduce la complejidad acumulada antes de seguir ampliando
el producto.

## Purpose / Big Picture

El resultado buscado es que, después de una configuración inicial del canal,
proveedores, presupuesto y carpeta autorizada de proyectos, el usuario entregue
solamente una idea. El motor debe crear el proyecto, investigar, decidir si el
brief es utilizable mediante controles automáticos independientes, escribir,
auditar, producir y entregar `READY_FOR_EDIT`. No debe pedir al usuario aprobar
el brief, el guion, el audio, los visuales ni la miniatura.

La adquisición de fuentes forma parte de ese recorrido autónomo. No se presupone
que una URL pública pueda descargarse con HTTP directo. El motor escala de acceso
directo a navegador, extracción desde una sesión pública y snapshot verificable;
si una fuente no puede adquirirse, Research Producer busca una alternativa
equivalente antes de solicitar cualquier intervención. Nunca se eluden login,
CAPTCHA, suscripción, permisos, controles de acceso ni restricciones técnicas.

La eliminación de checkpoints humanos no elimina controles. Validator, Claim
Auditor, Production Reviewer y Production Validator siguen siendo barreras
independientes. Una autorización automática se registra como decisión técnica de
política ligada a versión y hash; nunca se fabrica una `ApprovalRecord` humana.
Credenciales ausentes, cuota agotada, resultado externo incierto, evidencia
inaccesible tras agotar alternativas o corrupción de archivos son incidentes
operativos. Pueden dejar el proyecto en `blocked`, pero no son validaciones
editoriales solicitadas al usuario. Corregido el incidente, repetir el mismo
comando debe reanudar sin duplicar llamadas ni gasto.

La demostración final por video será una sola invocación equivalente a:

    cd /ruta/local/produccion3
    uv run produccion producir --idea "IDEA DEL VIDEO"

La configuración persistente determina el perfil de canal, la ejecución real,
la política de consumo y una raíz previamente autorizada bajo
`/ruta/local/proyectos_videos`. La salida muestra la ruta única creada y
termina en `READY_FOR_EDIT` o en un bloqueo explícito y recuperable. Una segunda
invocación con el identificador devuelto reanuda el mismo proyecto.

Este trabajo no automatiza iMovie ni la publicación en YouTube.

## Progress

- [x] 2026-10-05 00:20Z — Se levantó la línea base sin modificar código: 480
  pruebas pasan en 237.20 segundos; 172 archivos Python de producto contienen
  13,786 líneas y 91 archivos de pruebas contienen 7,991 líneas.
- [x] 2026-10-05 00:20Z — Se identificó el cuello arquitectónico inicial:
  `src/produccion/orchestration/engine.py` tiene 796 líneas, 26 dependencias
  internas y comparte el control del flujo con `automation.py`, coordinadores y
  coordinadores de producción.
- [x] 2026-10-05 00:20Z — Se confirmó que la repetición principal es semántica,
  no copia literal: el análisis AST encontró un solo par de funciones idénticas
  en producto y dos pares en pruebas.
- [x] 2026-10-05 00:20Z — Se localizó el acoplamiento del checkpoint vigente:
  Research siempre termina en `AWAITING_BRIEF_APPROVAL`, Editorial exige un
  brief `approved`, el corredor se detiene ante cualquier estado `AWAITING` y la
  aprobación humana inicia el ciclo editorial.
- [ ] Congelar y publicar el inventario de módulos, transiciones, pruebas y
  tiempos en `.agent/audits/escalabilidad_cero_toques/`.
- [ ] Aprobar en los contratos del repositorio el objetivo idea →
  `READY_FOR_EDIT` sin checkpoints editoriales humanos por video.
- [ ] Construir un núcleo único de transición y reanudación y migrar el flujo
  comercial a él sin reescritura total.
- [x] 2026-10-08 — El corredor comercial sustituye la aprobación humana del brief
  por `BriefAuthorization` (`10_manifiestos/autorizacion_brief_vNNN.json`),
  ligada a proyecto, versión y hash; en real exige preflight de fuentes. No crea
  `ApprovalRecord`. 483 pruebas y Ruff pasan con `uv run python -m pytest`.
- [ ] Añadir la revisión independiente del brief (conflicto, evidencia, límites)
  antes de Editorial; hoy los controles son contrato, hash y preflight.
- [ ] Volver decisión de política la segunda tanda de Investigación; sigue
  requiriendo `flujo autorizar-segunda-investigacion`.
- [ ] Decidir si el modo `supervisado`, `aprobar brief/guion` y
  `ejecutar --hasta-checkpoint` se retiran o quedan como compatibilidad.
- [ ] Sustituir el downloader único por un resolver escalonado de adquisición y
  sustitución de fuentes, con procedencia y estados explícitos.
- [ ] Entregar la interfaz de una sola invocación con configuración inicial
  reusable.
- [ ] Consolidar módulos y pruebas según evidencia de la auditoría.
- [ ] Validar el recorrido simulado, el multiproveedor interceptado y un piloto
  real autorizado desde idea hasta `READY_FOR_EDIT`.

## Surprises & Discoveries

- 2026-10-05: El número de pruebas no proviene principalmente de duplicados
  literales. Las 480 pruebas modelan muchas combinaciones de reanudación,
  integridad, consumo y revisiones alrededor de varias rutas de orquestación. La
  reducción segura requiere consolidar primero los caminos de producto.
- 2026-10-05: `src/produccion/orchestration/` concentra 5,280 líneas, casi el
  38% del producto. `WorkflowEngine`, `AutomationRunner` y
  `ProductionCoordinator` deciden por separado qué sigue y cómo bloquearse.
- 2026-10-05: La suite completa es verde, pero los recorridos integrales se
  reconstruyen muchas veces. La prueba más lenta tarda 14.24 segundos y la suite
  completa 237.20 segundos en la máquina de referencia.
- 2026-10-05: El contrato actual no permite simplemente “saltar” el checkpoint.
  `EditorialCoordinator.payload()` exige `approved=True`, `record_approval()`
  incrementa `editorial_cycle` y reinicia rondas, y `ProjectStore` protege la
  transición. La nueva autoridad debe ser un concepto de dominio explícito.
- 2026-10-05: La adquisición documental vigente presupone HTTP directo: exige
  respuesta 200 sin redirecciones, no ejecuta JavaScript y trata HTML dinámico o
  tipos no soportados como fallo. Una página puede ser pública y visible en un
  navegador legítimo sin satisfacer esas condiciones.
- 2026-10-05: El contrato actual mezcla dos necesidades diferentes. Claim
  Auditor necesita evidencia factual procesable; producción visual necesita una
  representación legítima y trazable. Un snapshot puede servir como derivado
  visual y aun así no ser el original descargado, mientras una referencia sin
  copia no basta para aprobar una afirmación material.
- 2026-10-08: El script `.venv/bin/pytest` de una copia del repositorio conserva
  el intérprete de la carpeta original, por lo que `uv run python -m pytest` prueba el
  código de otra carpeta. Usar `uv run python -m pytest`.
- 2026-10-05: El árbol de trabajo ya contiene cambios no relacionados en
  evidencia documental, visuales, documentación y pruebas. La ejecución de este
  plan debe preservarlos y partir del commit que el usuario decida consolidar;
  ningún hito puede asumir un árbol limpio ni revertir esas modificaciones.

## Decision Log

- Decisión: no hacer una reescritura total. Razón: la suite verde demuestra que
  el sistema ya contiene invariantes valiosas de integridad, consumo y
  recuperación; se migrarán por fronteras con pruebas de caracterización.
  Fecha: 2026-10-05.
- Decisión: “cero validaciones mías” significa cero aprobaciones editoriales
  rutinarias por video. Los bloqueos por secretos, presupuesto, evidencia
  imposible o estado externo incierto continúan siendo explícitos. Razón: fingir
  éxito en esos casos rompería el control de gasto o la veracidad. Fecha:
  2026-10-05.
- Decisión: una autorización técnica automática no se guarda como aprobación
  humana. Razón: conservar procedencia y no inventar actos del usuario. Fecha:
  2026-10-05.
- Decisión: el objetivo de Source Acquisition es obtener evidencia utilizable y
  trazable, no forzar siempre la descarga del archivo original. Razón: contenido
  público puede requerir JavaScript, cookies ordinarias o navegación, y un
  derivado fiel puede ser suficiente para auditoría o edición. La procedencia
  debe declarar si el archivo es original o derivado. Fecha: 2026-10-05.
- Decisión: una fuente alternativa nunca reemplaza silenciosamente la fuente de
  un brief. Research Producer crea una versión nueva del brief con la URL
  alternativa, y la autorización técnica se recalcula. Razón: preservar el mapa
  entre afirmación, fuente y evidencia. Fecha: 2026-10-05.
- Decisión: login, CAPTCHA, paywall, suscripción o permiso insuficiente no
  habilitan evasión. El resolver intenta primero sustitución aceptable y solo al
  agotarla produce un incidente de acción humana opcional. Fecha: 2026-10-05.
- Decisión: la autorización técnica del brief se aplica en `AutomationRunner`, no
  en `WorkflowEngine.advance`. Razón: el corredor es el recorrido comercial
  canónico y así los proyectos supervisados e históricos no cambian. Un proyecto
  comercial antiguo detenido en el brief se autoriza solo cuando alguien ejecuta
  de nuevo `flujo automatico`; abrirlo o consultarlo no lo modifica. Fecha:
  2026-10-08.
- Decisión: el objetivo de la limpieza no será un número arbitrario de pruebas o
  módulos. Cada prueba sobreviviente debe proteger una conducta única; el éxito
  se medirá por matriz de conductas, caminos de ejecución, tiempo y facilidad de
  cambio. Fecha: 2026-10-05.
- Decisión: los manifiestos históricos deben seguir siendo legibles y
  verificables. Los proyectos nuevos usarán el recorrido autónomo canónico; la
  auditoría decidirá si los comandos interactivos antiguos quedan como capa de
  compatibilidad o se retiran. No se mantendrán dos núcleos de negocio. Fecha:
  2026-10-05.

## Outcomes & Retrospective

El recorrido comercial simulado llega de la idea a `READY_FOR_EDIT` con cero
`ApprovalRecord`. Falta todo lo demás del plan. Esta sección debe actualizarse al cerrar cada hito
con módulos eliminados o fusionados, pruebas retiradas, tiempos medidos, riesgos
que permanecen y evidencia del recorrido extremo a extremo.

## Context and Orientation

`src/produccion/domain/` contiene estados y contratos persistentes.
`src/produccion/storage/` protege manifiestos, hashes, bitácoras y publicación
atómica. `src/produccion/agents/` define contratos y adaptadores de especialistas.
`src/produccion/integrations/` contiene fronteras con servicios o renderers.
`src/produccion/orchestration/` coordina todo lo anterior.

Actualmente `InvestigationCoordinator.accept()` coloca cada brief en
`AWAITING_BRIEF_APPROVAL`. `WorkflowEngine.record_approval()` marca el artefacto
como aprobado, registra `ApprovalRecord`, incrementa `editorial_cycle` y mueve a
`WRITING`. `EditorialCoordinator.payload()` solo acepta un brief autorizado.
`AutomationRunner._run()` se detiene ante cualquier estado cuyo nombre empiece
por `AWAITING`. Además, `research_authorization.py` exige una autorización humana
para una segunda tanda de fuentes. Estos puntos forman una sola política humana
repartida entre dominio, orquestación, almacenamiento, CLI y pruebas.

La adquisición vigente vive principalmente en
`src/produccion/integrations/source_fetch.py` y
`src/produccion/orchestration/document_evidence.py`. `SourceFetcher` solo hace
HTTP(S) directo, rechaza redirecciones, exige PDF o HTML estático y no ejecuta
JavaScript. `arquitectura/evidencia_documental.md` declara que HTML no produce
captura visual y que una descarga fallida termina eventualmente en aporte manual.
El resolver nuevo reemplaza esa suposición sin rebajar las defensas SSRF, TLS,
tamaño, hashes, aislamiento e inmutabilidad.

El recorrido de usuario también está fragmentado. Hoy exige crear perfil y
proyecto, fijar ejecución, proporcionar un JSON de idea, ejecutar hasta el
checkpoint, aprobar el brief con versión y hash, y ejecutar de nuevo. La nueva
interfaz debe ser delgada: la configuración inicial reusable es distinta de la
entrada por video, que debe ser solamente la idea.

La línea base observada el 2026-10-05 es:

- producto: 172 archivos Python, 13,786 líneas, 536 funciones y 181 clases;
- pruebas: 91 archivos Python, 7,991 líneas y 480 casos recolectados;
- suite: 480 aprobadas en 237.20 segundos;
- orquestación: 5,280 líneas; almacenamiento: 2,382 líneas;
- `engine.py`: 796 líneas y 26 imports internos;
- duplicación AST exacta: dos funciones de producto y cuatro de pruebas
  repartidas en grupos duplicados.

La rama o commit base de implementación se fijará después de que el usuario
consolide el árbol de trabajo actual. La auditoría no debe mezclar las
modificaciones documentales/visuales existentes con eliminaciones estructurales.

## Plan of Work

### Hito 0 — Inventario verificable antes de borrar

Crear `.agent/audits/escalabilidad_cero_toques/` con cuatro artefactos:

1. `modulos.csv`: módulo, capa, líneas, fan-in, fan-out, responsabilidad,
   mutabilidad, frontera externa, propietario de invariantes y disposición
   propuesta (`conservar`, `fusionar`, `mover`, `eliminar`).
2. `pruebas.csv`: node id de pytest, conducta protegida, riesgo, capa, fixture,
   duración, llamadas de proceso/renderer y disposición propuesta.
3. `transiciones.md`: estado actual, evento, autoridad, efectos persistentes y
   estado destino; incluir una segunda tabla con el flujo objetivo.
4. `informe.md`: diez problemas máximos ordenados por impacto, evidencia y
   recomendación. Debe distinguir complejidad necesaria de complejidad accidental.

El inventario se genera con herramientas pequeñas de solo lectura, cada archivo
de código bajo el límite de 150 líneas. Se ejecuta la suite con duraciones y se
identifican fixtures que reconstruyen la misma etapa. Ningún archivo productivo
se elimina en este hito.

El criterio de cierre es que cada módulo de orquestación y cada prueba tenga una
responsabilidad o una disposición registrada. El informe debe identificar el
conjunto mínimo de pruebas de caracterización que protege el comportamiento
antes de mover código.

### Hito 1 — Fijar el contrato de autonomía

Actualizar `AGENTS.md`, `arquitectura/flujo_produccion.md`,
`arquitectura/operacion.md`, `README.md` y las instrucciones de Investigación
para distinguir tres conceptos:

- controles automáticos obligatorios;
- autorización técnica de política;
- intervención humana excepcional por incidente operativo.

El recorrido nuevo no debe contener `AWAITING_BRIEF_APPROVAL` ni
`AWAITING_SCRIPT_APPROVAL`. Los estados históricos se conservan para leer y
reanudar proyectos existentes. La política debe definir cómo se acepta un brief,
cuántas alternativas de Investigación pueden intentarse, qué diagnósticos vuelven
al especialista y cuándo un proyecto queda bloqueado. No puede autorizar gasto
adicional fuera de los límites ya configurados.

Antes de tocar el motor, agregar pruebas de aceptación fallidas que expresen:

- una idea válida llega a `READY_FOR_EDIT` sin `ApprovalRecord`;
- un brief inválido vuelve a Research Producer sin intervención humana;
- agotar alternativas produce un bloqueo técnico, no un checkpoint;
- reanudar conserva recibos y no repite consumo;
- un proyecto histórico detenido en un checkpoint no se autoautoriza por abrirlo
  con una versión nueva del motor.

### Hito 2 — Un solo núcleo de decisiones de flujo

Extraer de `WorkflowEngine`, `AutomationRunner` y `ProductionCoordinator` una
máquina de pasos única. Debe existir un registro explícito que, dado un estado,
devuelva una sola decisión: ejecutar especialista, ejecutar operación local,
terminar o bloquear. La decisión no escribe; el ejecutor aplica el paso mediante
`ProjectStore` y devuelve el nuevo estado.

La interfaz objetivo es conceptualmente:

    next_step(state: ProjectState) -> StepDecision
    execute_step(root: Path, decision: StepDecision, services: Services) -> ProjectState
    run_until_terminal(root: Path, services: Services, limit: int) -> RunResult

`StepDecision` debe incluir un identificador estable, entradas por hash y la
autoridad requerida. `RunResult` solo puede ser `READY_FOR_EDIT`, `BLOCKED` o
`ACTION_LIMIT`. Los coordinadores departamentales conservan verificación de
contratos, pero dejan de competir por la decisión global. El archivo actual
`engine.py` se reduce por extracción de responsabilidades, no por comprimirlo.

Cada migración se hace una etapa a la vez: Investigación, Editorial, Audio,
Visual/Hito 7 y Control/Entrega. Después de cada etapa pasan sus pruebas de
caracterización y el recorrido canónico. Solo entonces se elimina la rama vieja.

### Hito 3 — Autoridad técnica del brief y replanteamiento autónomo

Introducir un registro de autorización técnica separado de `ApprovalRecord`. La
forma exacta se decide al implementar, pero debe contener proyecto, artefacto,
versión, hash, política, perfil de ejecución, controles satisfechos, autoridad y
timestamp. `approved_by` humano no es válido para esta ruta.

Investigation Coordinator acepta un brief únicamente cuando cumple esquema,
procedencia, preflight de fuentes y reglas deterministas. Una revisión
independiente evalúa conflicto, evidencia y límites antes de iniciar Editorial.
Si falla, el diagnóstico vuelve a Research Producer dentro del presupuesto. La
segunda tanda deja de requerir el comando humano
`autorizar-segunda-investigacion`; se vuelve una decisión de política previamente
configurada. Al agotar el límite, queda `BLOCKED` con evidencia y siguiente
acción, sin inventar aprobación ni cambiar de URL fuera del brief producido.

`require_authorized_input()` debe aceptar autoridad humana para proyectos
supervisados/históricos y autoridad técnica válida para el recorrido nuevo. Toda
autorización queda invalidada si cambia el hash del brief, la política, el perfil
o las instrucciones relevantes.

### Hito 4 — Resolver escalonado de adquisición de fuentes

Reemplazar el concepto de downloader único por `SourceAcquisitionResolver`. Una
misma URL debe recorrer estrategias permitidas, en este orden:

1. `direct_download`: HTTP seguro del PDF, HTML o recurso original.
2. `browser_render`: abrir la URL en un navegador aislado, permitir JavaScript y
   comprobar que el contenido público esperado está visible.
3. `browser_session_extract`: obtener desde esa sesión pública el recurso que el
   navegador recibió, sin eludir controles ni reutilizar credenciales privadas no
   declaradas.
4. `browser_snapshot`: conservar DOM/texto normalizado, PDF de impresión, página
   renderizada o recorte de la región relevante, según la necesidad. Todo
   snapshot es derivado y nunca se marca como original.
5. `reference_only`: registrar existencia, URL y metadata cuando la fuente es
   visible pero no corresponde adquirir una copia. Este estado no satisface por
   sí solo una afirmación material ni un visual requerido.
6. `user_action_required`: solo después de que fallen adquisición automática y
   sustitución por una fuente aceptable. Incluye login, CAPTCHA, suscripción,
   permiso o una decisión de derechos que el sistema no puede tomar.

El resultado de cada intento distingue al menos `ACQUIRED`,
`ACCESSIBLE_NOT_ACQUIRED`, `INACCESSIBLE`, `BLOCKED_BY_ACCESS_CONTROL` y
`FAILED_TRANSIENT`. Registra método, URL, instante, MIME, hashes, si es original,
qué partes se capturaron, limitaciones dinámicas y política de uso aplicada.
Nunca registra una captura como `original.pdf` o `original_asset`.

Claim Auditor y Visual Asset Producer consumen vistas distintas del mismo
registro. Para auditoría factual se exige texto, página o imagen que permita
comprobar la afirmación exacta. Para visual documental se permite un snapshot o
recorte fiel con procedencia visible cuando la política de uso lo admite. Un
`reference_only` puede orientar a Research Producer, pero obliga a buscar otra
fuente si el claim o el plan visual necesita bytes verificables.

Si una URL termina sin evidencia suficiente, el resolver devuelve un diagnóstico
estructurado a Research Producer. El especialista puede proponer una fuente
equivalente; eso crea un brief nuevo, repite preflight y autorización técnica y
conserva el historial. No se cambia la URL dentro del manifiesto de evidencia de
un brief ya fijado.

El navegador debe ejecutarse fuera del proceso del motor, con aislamiento,
timeouts, límites de bytes, red pública validada y sin secretos del sistema salvo
los estrictamente configurados para esa estrategia. No resuelve ni intenta
evadir desafíos. Los adapters de navegador local, navegador cloud y transporte
directo implementan la misma interfaz y se prueban con transportes interceptados.

Registrar dos métricas separadas: tasa de adquisición automática y
`manual_intervention_rate`. La segunda divide los trabajos elegibles que
requirieron acción humana entre todos los trabajos de adquisición elegibles. La
meta comercial inicial es igual o menor a 5% sobre al menos 100 trabajos reales,
reportando aparte paywalls, fuentes privadas y decisiones legales no elegibles.

### Hito 5 — Entrada única por idea

Separar configuración inicial de ejecución por video. La configuración inicial
registra una raíz autorizada de proyectos, perfil de canal, perfil de ejecución y
política de consumo. No copia secretos al manifiesto. Para cada idea, el comando
`produccion producir` crea un identificador y una carpeta únicos, escribe una
entrada canónica, fija las instantáneas de configuración y ejecuta el mismo
corredor hasta terminar o bloquearse.

La creación de carpeta debe ser atómica y no debe reutilizar una carpeta ocupada.
El título provisional puede derivarse de la salida de Idea Producer, pero el ID y
la carpeta no cambian después. La ruta queda siempre dentro de la raíz autorizada
en `/ruta/local/proyectos_videos`. Una opción de reanudación recibe el
ID o la ruta exacta y nunca crea un segundo proyecto.

La CLI solo adapta argumentos a un servicio de aplicación; no contiene reglas de
flujo. Debe ofrecer salida humana y `--json`, con códigos distintos para completo,
bloqueado y error local.

### Hito 6 — Consolidar módulos y pruebas con la matriz

Aplicar las disposiciones del Hito 0 después de que el núcleo nuevo cubra cada
conducta. Prioridades:

1. fusionar módulos de orquestación que solo pasan argumentos o repiten guardas;
2. centralizar resolución de artefactos activos, hashes y autoridad;
3. eliminar ramas exclusivas de hitos históricos que ya no representan una
   capacidad pública;
4. conservar adapters de proveedor y almacenamiento como fronteras separadas;
5. reemplazar fixtures que construyen un proyecto completo por builders de estado
   mínimo cuando la prueba no ejercita persistencia;
6. parametrizar variantes del mismo contrato y conservar una sola prueba de
   integración por frontera y clase de fallo;
7. dejar pocos recorridos completos: uno simulado, uno multiproveedor
   interceptado, uno de reanudación y el piloto real autorizado.

Una prueba solo se elimina si la matriz muestra otra prueba que protege la misma
conducta al mismo o mayor nivel, o si la conducta desapareció del producto. No se
considera válido borrar pruebas para alcanzar una cifra. Como presupuesto de
regresión, la suite local completa debe quedar por debajo de 120 segundos en la
misma máquina donde la línea base fue 237.20 segundos, sin red ni APIs reales.

### Hito 7 — Endurecimiento, migración y piloto

Ejecutar validación estática, pruebas dirigidas, suite completa y un ensayo en un
directorio temporal. Verificar apertura de manifiestos históricos de ambos modos,
reanudar interrupciones en cada frontera externa y comprobar que dos procesos no
ejecutan el mismo paso.

El piloto real requiere autorización explícita para consumir proveedores, pero no
aprobaciones editoriales durante el video. Se inicia con una idea y debe terminar
en `READY_FOR_EDIT` con cero `ApprovalRecord` humanos. El informe final enumera
consumo, reintentos, bloqueos recuperados, tiempo total, artefactos y cualquier
intervención operativa. Solo después se cambia la documentación principal para
presentar el recorrido autónomo como predeterminado.

El piloto registra también cada estrategia de adquisición, sustituciones de
fuente, trabajos `ACCESSIBLE_NOT_ACQUIRED` y acciones humanas. No se considera
listo para SaaS hasta medir la tasa de intervención sobre una muestra suficiente;
un único video no demuestra la meta de 5%.

## Concrete Steps

Todos los comandos se ejecutan desde `/ruta/local/produccion3` y dentro
de `.venv` mediante `uv run`.

Línea base repetible:

    uv sync --locked
    uv run produccion doctor
    uv run python -m pytest --collect-only -q
    uv run python -m pytest -q --durations=50
    uv run ruff check .
    git diff --check

El Hito 0 agregará comandos auditables, con nombres definitivos registrados en
este plan, para producir los CSV y el informe. Las salidas deben incluir el commit
base, fecha, versión de Python y duración. Los scripts no importan credenciales ni
abren proyectos reales.

Durante la migración, ejecutar primero la familia tocada. Ejemplos mínimos:

    uv run python -m pytest -q tests/test_automation_runner.py tests/test_commercial_mode.py
    uv run python -m pytest -q tests/test_projects.py tests/test_consumption_recovery.py
    uv run python -m pytest -q tests/test_metered_production.py

Al final de cada hito ejecutar la suite completa. Registrar aquí el conteo y el
tiempo, no solo “pasa”. Si un comando genera caché o temporales, debe mantenerlos
dentro del repositorio o de `/tmp` y nunca dentro de un proyecto real.

## Validation and Acceptance

El plan se considera terminado solamente si se observan todas estas conductas:

1. Con configuración inicial válida, una sola idea crea un proyecto nuevo y llega
   a `READY_FOR_EDIT` sin pedir confirmaciones editoriales.
2. El manifiesto final no contiene una aprobación humana inventada; contiene
   decisiones técnicas vigentes ligadas a hashes y políticas.
3. Validator, Claim Auditor, Production Reviewer y Production Validator siguen
   siendo independientes del autor que revisan.
4. Un rechazo editorial o factual vuelve automáticamente al especialista correcto
   respetando límites; no abre una cuarta ronda.
5. Un fallo de proveedor después de reservar o recibir respuesta reanuda sin
   repetir llamada ni gasto.
6. Una fuente imposible, presupuesto agotado o secreto ausente produce `BLOCKED`
   con código seguro y acción concreta. No degrada evidencia real ni declara un
   archivo inexistente.
7. Una fuente pública que falla por HTTP directo puede resolverse mediante
   navegador o snapshot, conservando método, hash y `is_original_asset=false`.
8. `ACCESSIBLE_NOT_ACQUIRED` nunca se presenta como evidencia factual o visual
   adquirida; dispara sustitución automática antes de acción humana.
9. Login, CAPTCHA, paywall o permisos no se evaden. Tras agotar sustituciones se
   reporta un bloqueo seguro y trazable.
10. Una fuente sustituta genera un brief nuevo y una autorización nueva; nunca
    muta la lista de fuentes del brief anterior.
11. Repetir el comando sobre un proyecto completo no cambia bytes, revisiones,
   recibos ni consumo.
12. Dos procesos concurrentes no ejecutan el mismo paso.
13. Los proyectos históricos conservan bytes e integridad al leerse; ninguno se
   autoautoriza durante una migración.
14. El paquete final contiene exactamente las versiones vigentes y pasa
    `proyecto verificar`.
15. Ruff, `git diff --check` y toda la suite pasan; la suite queda por debajo de
    120 segundos en la máquina de referencia.
16. La matriz de pruebas no contiene dos casos con la misma conducta, riesgo,
    frontera y resultado esperado sin una justificación escrita.
17. La tasa de intervención manual se informa por método y causa; la puerta
    comercial de 5% solo se evalúa tras al menos 100 trabajos elegibles.

## Idempotence and Recovery

Los inventarios de auditoría se regeneran de forma determinista y pueden
compararse por diff. Las migraciones de manifiesto nunca sobrescriben el original:
primero escriben una transacción recuperable y conservan la serialización heredada
cuando no es necesario agregar campos.

Cada paso autónomo usa una clave derivada de proyecto, etapa, artefactos de entrada,
instrucciones, perfil y política. Si ya existe un resultado recibido o aplicado,
se reutiliza. Un estado externo incierto permanece bloqueado hasta reconciliarlo;
ni `--reintentar-seguro` ni una ampliación de presupuesto borran el recibo anterior.

La creación por idea reserva la carpeta mediante operación exclusiva. Una
interrupción antes del manifiesto deja una reserva reconocible y recuperable; una
interrupción posterior reanuda el mismo ID. `READY_FOR_EDIT` se publica mediante
renombrado atómico y una entrega previa íntegra se archiva antes de sustituirse.

Si un hito falla, se conserva el camino anterior hasta que las pruebas de
caracterización y aceptación del camino nuevo pasen. No se usa `git reset`, no se
eliminan artefactos históricos y no se corrige un árbol sucio revirtiendo cambios
ajenos.

## Artifacts and Notes

Evidencia inicial:

    480 passed in 237.20s
    producto: 172 archivos / 13,786 líneas
    pruebas: 91 archivos / 7,991 líneas
    orchestration: 5,280 líneas
    engine.py: 796 líneas / 26 dependencias internas

Archivos de auditoría previstos:

    .agent/audits/escalabilidad_cero_toques/modulos.csv
    .agent/audits/escalabilidad_cero_toques/pruebas.csv
    .agent/audits/escalabilidad_cero_toques/transiciones.md
    .agent/audits/escalabilidad_cero_toques/informe.md

No se debe guardar en este repositorio ninguna idea, fuente, audio, visual,
miniatura, manifiesto de video ni paquete `READY_FOR_EDIT`. Los proyectos del
piloto y sus artefactos viven exclusivamente bajo una carpeta propia en
`/ruta/local/proyectos_videos`.

## Interfaces and Dependencies

El núcleo final debe exponer tipos equivalentes a:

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

    def execute_step(
        root: Path,
        decision: StepDecision,
        services: ProductionServices,
    ) -> ProjectState: ...

    def run_until_terminal(
        root: Path,
        services: ProductionServices,
        *,
        max_steps: int,
    ) -> RunResult: ...

La autoridad técnica del brief debe tener modelo propio o una generalización
inequívoca de promoción; no puede sobrecargar `ApprovalRecord`. `ProjectStore`
continúa siendo la única frontera de persistencia de estado. Los adapters OpenAI,
Gemini y ElevenLabs continúan detrás de interfaces inyectables para que ninguna
prueba local consuma red.

La adquisición debe exponer una interfaz equivalente a:

    class AcquisitionResult:
        status: Literal[
            "ACQUIRED",
            "ACCESSIBLE_NOT_ACQUIRED",
            "INACCESSIBLE",
            "BLOCKED_BY_ACCESS_CONTROL",
            "FAILED_TRANSIENT",
        ]
        method: Literal[
            "direct_download",
            "browser_render",
            "browser_session_extract",
            "browser_snapshot",
            "reference_only",
        ]
        original_url: str
        local_files: list[EvidenceFile]
        is_original_asset: bool
        limitations: list[str]

    class SourceAcquisitionResolver:
        def acquire(self, request: AcquisitionRequest) -> AcquisitionResult: ...

Un resultado `ACQUIRED` exige bytes y hashes locales. Un resultado
`ACCESSIBLE_NOT_ACQUIRED` exige evidencia de accesibilidad y cero archivos
presentados como adquiridos. La implementación puede registrar intentos internos,
pero la API de dominio no expone cuerpos remotos ni secretos.

No se añade una dependencia de producción para hacer la auditoría. Si se decide
incorporar una herramienta de cobertura o análisis como dependencia de desarrollo,
la decisión, versión, costo y comando reproducible se registran primero en este
plan y en `uv.lock`.

Revisión 2026-10-05: creación del ExecPlan a partir de la línea base de 480
pruebas y del objetivo explícito de eliminar todas las validaciones humanas por
video entre la idea y `READY_FOR_EDIT`.

Revisión 2026-10-05: incorporación del resolver de adquisición escalonado,
snapshots derivados, sustitución automática de fuentes y métrica de intervención
manual como condiciones para un flujo comercial realmente autónomo.
