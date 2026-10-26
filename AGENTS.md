# Sistema multiagente de producción

**REGLA OBLIGATORIA DE ARCHIVOS:** Codex solo puede leer, crear, modificar,
mover o eliminar archivos dentro de `/ruta/local`. Tiene prohibido
tocar cualquier archivo o carpeta fuera de esa ruta, incluida
`/Users/usuario/.codex`, salvo que el usuario lo autorice explícitamente.

**CARPETA DE REFERENCIA, SOLO LECTURA:** `/ruta/local/produccion` (sin
sufijo) es una copia de mera referencia. Está prohibido crear, modificar, mover o
eliminar cualquier archivo ahí, y también ejecutar comandos desde esa carpeta o
con su `.venv`. Todo el trabajo se hace en `/ruta/local/produccion3`.
Las pruebas se ejecutan con `uv run python -m pytest`; `uv run pytest` usa el
intérprete de la carpeta de referencia.

**SEPARACIÓN OBLIGATORIA DE CÓDIGO Y ARTEFACTOS:** El código ejecutable, las
pruebas, la configuración, las instrucciones de agentes y la documentación
técnica del motor viven en `/ruta/local/produccion3`. Todos los
proyectos de video y sus artefactos generados deben vivir en una carpeta propia
dentro de `/ruta/local/proyectos_videos`. El motor no debe crear
proyectos, fuentes, audios, visuales, manifiestos, miniaturas, shootlists ni
paquetes `READY_FOR_EDIT` dentro de `/ruta/local/produccion3`.

Este archivo define el catálogo de agentes, sus responsabilidades, los contratos de entrada y salida, el estado compartido y los puntos de control del sistema de producción de videos.

`index.md` es el punto de entrada operativo. Este archivo es el contrato del sistema.

La organización obligatoria de los artefactos está definida en [`arquitectura/estructura_proyecto.md`](./arquitectura/estructura_proyecto.md).

## ExecPlans

Todo código Python, pruebas y herramientas del sistema deben ejecutarse dentro de `.venv`, preferentemente mediante `uv run`. Instalar dependencias con `uv sync`; nunca usar instalaciones globales ni otro ambiente. La preparación técnica y los comandos están en [`README.md`](./README.md).

Para capacidades nuevas, cambios transversales o refactorizaciones significativas, se debe usar un ExecPlan desde el diseño hasta la validación conforme a [`.agent/PLANS.md`](./.agent/PLANS.md).

### Tamaño y responsabilidad del código

Máximo 150 líneas físicas por archivo de código nuevo, incluidas pruebas, comentarios
y líneas en blanco. Cada módulo debe tener una responsabilidad clara. Primero se
elimina complejidad innecesaria; no se comprime código ni se divide arbitrariamente
para cumplir el límite. Si una excepción fuera necesaria, explicar su motivo al
usuario antes de implementarla. Esta regla se aplica desde el Hito 5; la revisión
de archivos anteriores que ya exceden el límite será un trabajo separado.

El orquestador general coordina orquestadores departamentales. Cada orquestador
departamental (también llamado coordinador) conecta especialistas y verifica sus
entregas; no ejecuta el trabajo del especialista. Adaptadores y registros de
archivos son herramientas de apoyo, no agentes adicionales.

El motor local de los Hitos 1–9 quedó cerrado en
[`.agent/execplans/motor_produccion.md`](./.agent/execplans/motor_produccion.md).
El ExecPlan activo para su evolución comercial es
[`.agent/execplans/auditoria_escalabilidad_cero_toques.md`](./.agent/execplans/auditoria_escalabilidad_cero_toques.md).
Debe actualizarse durante la implementación para que `Progress`, descubrimientos,
decisiones y resultados reflejen el estado real.

---

## Objetivo del sistema

El sistema es independiente del nombre comercial del canal. El nombre se obtiene
de configuración y no debe fijarse en código, instrucciones generales, comandos
ni rutas. `CHANNEL_NAME` es una configuración local opcional en el Hito 1.
Desde el Hito 2, cada proyecto debe referenciar un perfil de canal mediante un ID
estable, separado del nombre visible. Idioma, tono y reglas editoriales forman
parte del perfil. Cambiar el nombre no cambia el ID ni mueve archivos del video.
Las bitácoras históricas conservan la identidad usada al producirse.

Automatizar todo lo posible desde una idea inicial hasta entregar un paquete de producción listo para editar.

Dos actividades permanecen bajo control directo del usuario:

1. La edición final en iMovie.
2. La publicación y programación en YouTube.

El sistema puede preparar instrucciones de edición, título, miniatura, descripción, hashtags y etiquetas, pero no edita ni publica por cuenta propia.

---

## Catálogo de agentes activos

### Gobierno del sistema

| ID del agente | Archivo de instrucciones | Rol principal | Entrada | Salida |
| :--- | :--- | :--- | :--- | :--- |
| `orchestrator_general` | [`agentes/orchestrator_general.md`](./agentes/orchestrator_general.md) | Controla departamentos, estado y checkpoints | Solicitud + estado del proyecto | Estado actualizado + siguiente departamento |

### Departamento de Investigación

| ID del agente | Archivo de instrucciones | Rol principal |
| :--- | :--- | :--- |
| `coordinador_investigacion` | [`coordinador_investigacion.md`](./agentes/departamentos/investigacion/coordinador_investigacion.md) | Coordina la entrega de la idea al Research Brief |
| `idea_producer` | [`idea_producer.md`](./agentes/departamentos/investigacion/idea_producer.md) | Formula una pregunta investigable |
| `research_producer` | [`research_producer.md`](./agentes/departamentos/investigacion/research_producer.md) | Encuentra historia, evidencia y límites |

### Departamento Editorial

| ID del agente | Archivo de instrucciones | Rol principal |
| :--- | :--- | :--- |
| `coordinador_editorial` | [`coordinador_editorial.md`](./agentes/departamentos/editorial/coordinador_editorial.md) | Administra el ciclo Writer → Validator |
| `writer` | [`writer.md`](./agentes/departamentos/editorial/writer.md) | Convierte el brief en narrativa hablada |
| `validator` | [`validator.md`](./agentes/departamentos/editorial/validator.md) | Control adversario de retención y rigor |
| `claim_auditor` | [`claim_auditor.md`](./agentes/departamentos/editorial/claim_auditor.md) | Mapea afirmaciones materiales a fuentes antes de aprobar el guion |

### Departamento de Audio

| ID del agente | Archivo de instrucciones | Rol principal |
| :--- | :--- | :--- |
| `coordinador_audio` | [`coordinador_audio.md`](./agentes/departamentos/audio/coordinador_audio.md) | Coordina textos, consumo y audios |
| `script_cutter` | [`script_cutter.md`](./agentes/departamentos/audio/script_cutter.md) | Divide el guion aprobado en cortes |
| `audio_producer` | [`audio_producer.md`](./agentes/departamentos/audio/audio_producer.md) | Sintetiza la narración por corte |

### Departamento Visual

| ID del agente | Archivo de instrucciones | Rol principal |
| :--- | :--- | :--- |
| `coordinador_visual` | [`coordinador_visual.md`](./agentes/departamentos/visual/coordinador_visual.md) | Coordina el plan, la cobertura y los recursos |
| `visual_producer` | [`visual_producer.md`](./agentes/departamentos/visual/visual_producer.md) | Diseña el plan visual por cortes |
| `visual_asset_producer` | [`visual_asset_producer.md`](./agentes/departamentos/visual/visual_asset_producer.md) | Produce o reúne los recursos visuales |

### Departamento de Contenido Humano

| ID del agente | Archivo de instrucciones | Rol principal |
| :--- | :--- | :--- |
| `host_segments_writer` | [`host_segments_writer.md`](./agentes/departamentos/contenido_humano/host_segments_writer.md) | Escribe introducción, salida y segmentos del conductor |

### Departamento Musical

| ID del agente | Archivo de instrucciones | Rol principal |
| :--- | :--- | :--- |
| `coordinador_musical` | [`coordinador_musical.md`](./agentes/departamentos/musical/coordinador_musical.md) | Encarga y verifica la guía; reparte las escenas sin pista y verifica cada pista |
| `music_producer` | [`music_producer.md`](./agentes/departamentos/musical/music_producer.md) | Define el mapa y la guía musical por escena |
| `music_track_producer` | [`music_track_producer.md`](./agentes/departamentos/musical/music_track_producer.md) | Genera, si se pide, una pista instrumental por escena después de la entrega |

### Departamento de YouTube

| ID del agente | Archivo de instrucciones | Rol principal |
| :--- | :--- | :--- |
| `packaging_producer` | [`packaging_producer.md`](./agentes/departamentos/youtube/packaging_producer.md) | Crea título y miniatura como una promesa conjunta |
| `metadata_producer` | [`metadata_producer.md`](./agentes/departamentos/youtube/metadata_producer.md) | Prepara descripción, hashtags y etiquetas |

### Departamento de Postproducción

| ID del agente | Archivo de instrucciones | Rol principal |
| :--- | :--- | :--- |
| `coordinador_postproduccion` | [`coordinador_postproduccion.md`](./agentes/departamentos/postproduccion/coordinador_postproduccion.md) | Encarga el armado del video y verifica cada entrega |
| `video_assembler` | [`video_assembler.md`](./agentes/departamentos/postproduccion/video_assembler.md) | Arma el video completo, con apertura y cierre, y mezcla las pistas presentes |

### Departamento de Control y Entrega

| ID del agente | Archivo de instrucciones | Rol principal |
| :--- | :--- | :--- |
| `production_validator` | [`production_validator.md`](./agentes/departamentos/control_entrega/production_validator.md) | Comprueba integridad y cobertura |
| `production_reviewer` | [`production_reviewer.md`](./agentes/departamentos/control_entrega/production_reviewer.md) | Revisa textos e imágenes con Gemini, sin corregir ni aprobar en nombre del usuario |
| `production_packager` | [`production_packager.md`](./agentes/departamentos/control_entrega/production_packager.md) | Organiza el paquete `READY_FOR_EDIT` |

## Orquestador

Codex actúa como orquestador del flujo. No reemplaza el criterio especializado de los agentes.

Sus responsabilidades son:

- identificar la etapa actual;
- cargar solamente las instrucciones necesarias;
- entregar a cada agente los artefactos aprobados de la etapa anterior;
- registrar versiones, veredictos y aprobaciones;
- aplicar las rutas `REESCRIBIR` y `REPLANTEAR`;
- impedir una cuarta ronda Writer → Validator;
- detenerse en los checkpoints humanos;
- reanudar desde el último estado válido sin repetir trabajo terminado;
- preparar el paquete final para la edición humana.

El orquestador no debe investigar, escribir y validar una misma versión como si fueran una sola función. Cada etapa conserva su propio contrato.

---

## Flujo maestro

El diagrama canónico del flujo vive únicamente en [`arquitectura/flujo_produccion.md`](./arquitectura/flujo_produccion.md).

`AGENTS.md` define responsabilidades y contratos. El archivo de flujo define orden, dependencias, ciclos y convergencia de agentes.

---

## Puntos de control humanos

El modo `supervisado` es el predeterminado y conserva ambos checkpoints. Los
proyectos anteriores sin `workflow_mode` se interpretan como supervisados sin
reescribir sus manifiestos. El modo `comercial_automatico` se elige al crear el
proyecto y es inmutable. Desde D, la ejecución comercial real requiere perfil de
proveedores, credenciales y política de consumo registrada. El corredor prepara
el guion y los cortes. E coordina producción y revisiones; F entrega `READY_FOR_EDIT`
únicamente tras comprobar la cadena completa vigente.
La validación local usa proveedores ficticios o transportes interceptados. El
Hito G quedó validado con un piloto comercial real que llegó a `READY_FOR_EDIT`
con una sola aprobación humana del Research Brief.

### Checkpoint 1 — Research Brief

En `comercial_automatico` no existe checkpoint humano del brief. Cuando el brief
vigente cumple su contrato, conserva su hash y, en ejecución real, supera el
preflight de fuentes, el corredor registra una autorización técnica de política
en `10_manifiestos/autorizacion_brief_vNNN.json`, ligada al proyecto, versión y SHA-256, y abre el ciclo editorial. Esa
autorización nunca se guarda como `ApprovalRecord` ni se atribuye al usuario.
Validator, Claim Auditor, Production Reviewer y Production Validator siguen
siendo las barreras independientes.

Solo en modo `supervisado` el usuario aprueba la historia, el conflicto, la
evidencia y los límites antes de escribir el guion.

### Checkpoint 2 — Guion final

Este checkpoint corresponde al modo `supervisado`. En `comercial_automatico`,
Validator y Claim Auditor aprobatorios habilitan una promoción técnica atómica,
ligada al proyecto, ciclo, versiones, hashes e instrucciones de los especialistas.
El motor guarda `10_manifiestos/promocion_guion_vNNN.json` y el TXT de producción;
no añade una aprobación humana del guion. Un brief nuevo por replanteamiento
recibe su propia autorización técnica. Esta promoción editorial no autoriza
consumo externo.
Desde C, la promoción multiproveedor v2 comprueba perfil, autor OpenAI, revisores
Gemini y procedencia factual. Incorporar una edición del TXT comercial promovido
restaura el original, versiona la enmienda, invalida derivados y repite Claim
Auditor; conserva el diagnóstico previo y no abre una cuarta ronda de Validator.

En modo `supervisado`, después del veredicto aprobatorio del Validator y una
auditoría factual aprobada, el usuario decide si el guion pasa a producción.
Si el usuario edita el TXT vigente, el motor debe incorporar el cambio como una
enmienda humana versionada, restaurar el artefacto anterior y repetir Claim
Auditor. Esto no cuenta como una cuarta ronda Writer → Validator.

### Handoff final — Edición y publicación

El sistema entrega el paquete de producción. El usuario edita en iMovie y publica o programa el video en YouTube.

---

## Contratos de entrada y salida

### `research_producer` → `writer`

El Research Brief debe contener exactamente estas 11 secciones:

1. `Tema`
2. `Anomalía`
3. `Por qué importa ahora`
4. `Conflicto posible`
5. `Qué está en juego`
6. `Datos brutales`
7. `Hechos sorprendentes`
8. `Contradicciones`
9. `Fuentes`
10. `Límites`
11. `Protagonistas`

Cada dato material debe incluir una fuente y su significado. El brief debe distinguir hechos, interpretaciones y escenarios.

Solo las secciones con fuente son materia de hechos: `Datos brutales`, `Hechos
sorprendentes`, `Contradicciones`, `Protagonistas` y los límites de tipo `hecho`.
Las secciones narrativas y los límites `sin_evidencia` orientan la historia y no
pueden introducir hechos. El estado actual de una empresa o persona —si cotiza,
quién la controla, cifras vigentes— nunca proviene de la memoria del modelo:
se investiga en la ejecución y se registra con fuente fechada en `Protagonistas`.
Cada fuente declara su fecha de publicación y cada hecho la fecha o el periodo
al que corresponde; Research Producer, Writer y Claim Auditor reciben la fecha
de referencia del proyecto, y la voz dice a qué fecha corresponde un dato vigente. Claim
Auditor clasifica todas las oraciones del guion y ninguna que afirme algo sobre
el mundo se aprueba sin respaldo documental.

### `writer` → `validator`

El Writer entrega un guion:

- comprensible completamente mediante audio;
- escrito en español mexicano hablado;
- apto para locución con ElevenLabs;
- construido como conflicto, escalada y resolución;
- limitado por la evidencia del Research Brief;
- dividido en cortes cuando se prepare la versión de producción.

Como referencia operativa, cada corte puede buscar un máximo aproximado de 47–48 palabras cuando eso favorezca la locución. La historia manda sobre la cuota.

### `validator` → usuario / `writer` / `research_producer`

En la primera y segunda pasada, el Validator usa:

- `APROBADO`
- `REESCRIBIR`
- `REPLANTEAR`

En la tercera pasada, usa:

- `APROBADO`
- `APROBADO CON OBSERVACIONES`
- `REPLANTEAR`

Cuando no aprueba, entrega un máximo de cinco fallas ordenadas por gravedad:

`Problema → dónde ocurre → qué debe conseguir la corrección.`

`REESCRIBIR` regresa al Writer. `REPLANTEAR` regresa al Research Producer. No existe una cuarta ronda Writer → Validator.

El contador pertenece al ciclo editorial asociado a un brief aprobado. Un
replanteamiento genera un brief nuevo y vuelve a solicitar aprobación humana.
Solo al aprobar ese nuevo brief comienza otro ciclo con el contador en cero.
Las versiones de guion son consecutivas a través de los ciclos; nunca se borran
guiones, diagnósticos ni aprobaciones anteriores.

### Guion autorizado → `visual_producer`

El Visual Producer entrega, para cada recurso:

- `Identificador`
- `Corte(s)`
- `Acto`
- `Nombre de archivo`
- `Función`: Mostrar / Demostrar / Explicar
- `Visual`
- `Tipo`: Escena realista / Evidencia real / Visual explicativo
- `Movimiento sugerido`
- `Dato exacto`, cuando corresponda
- `Fuente requerida`, cuando corresponda
- `Estado de producción`

Todos los cortes deben quedar cubiertos. Un recurso puede cubrir varios cortes si la intención narrativa continúa.

### Producción automatizada → usuario

El paquete final debe incluir, según lo producido:

- guion final autorizado;
- archivos de texto para locución, uno por corte;
- audios generados; solo el modo supervisado puede entregar en su lugar un
  manifiesto claro de audios pendientes;
- plan visual maestro;
- recursos visuales con nombres coincidentes con el plan;
- fuentes y evidencia documental;
- guía de música por escena para buscar en la Biblioteca de audio de YouTube o
  para generar las pistas después de la entrega;
- propuesta de introducción y salida personales;
- propuestas complementarias de título y miniatura;
- miniatura producida y su revisión vigente ligada al hash: humana opcional en
  supervisado o Gemini obligatoria en comercial;
- descripción, hashtags y etiquetas;
- instrucciones breves para ensamblar el material en iMovie;
- inventario de archivos faltantes o pendientes.

### Ramas de plataforma

La investigación es el tronco común. Con la rama YouTube en `READY_FOR_EDIT`,
`produccion rama <plataforma>` produce los shorts de otra plataforma, sus portadas y
su paquete de publicación en `<video>/ramas/<plataforma>/READY_FOR_EDIT/`, sin
escribir en `project.json` ni en las carpetas de YouTube. Sus agentes
(`short_writer`, `short_reviewer`, `scene_reviewer`, `cover_producer` y
`cover_reviewer`) viven en `ramas/agentes/`, fuera del catálogo de YouTube. Tienen
ejecutores, límites de consumo, recibos y modelos propios
(`.env_modelos_<plataforma>`). El usuario publica los shorts. Detalles en
[`arquitectura/ramas.md`](./arquitectura/ramas.md).

---

## Estado persistente y reanudación

Todos los agentes deben respetar [`arquitectura/estructura_proyecto.md`](./arquitectura/estructura_proyecto.md).

Los proyectos de video no deben guardarse obligatoriamente dentro del repositorio del sistema.

Al crear un video, el usuario debe proporcionar una ruta de proyecto. Esa ruta será la raíz exclusiva de sus artefactos y puede estar fuera de `/ruta/local/produccion3`.

El sistema no debe asumir una carpeta `proyectos/` interna ni elegir una ubicación permanente por cuenta propia. Puede sugerir un nombre de carpeta, pero la ruta final pertenece al usuario.

Cada video debe tener un manifiesto de estado legible por máquina. El formato inicial recomendado es `project.json` dentro de la ruta elegida para ese video.

Debe registrar como mínimo:

- identificador y título provisional;
- ruta absoluta de la carpeta del proyecto;
- etapa actual;
- estado de cada artefacto;
- versión del Research Brief;
- versión del guion;
- número de pasada del Validator;
- último veredicto;
- checkpoints aprobados;
- cobertura de cortes y visuales;
- pendientes;
- rutas de los archivos producidos.

El orquestador debe validar la ruta, leer ese manifiesto antes de trabajar y actualizarlo después de cada transición válida. Nunca debe escribir artefactos del video fuera de la ruta autorizada ni inferir una aprobación humana que no esté registrada.

Estados mínimos:

`IDEA → RESEARCH → AWAITING_BRIEF_APPROVAL → WRITING → VALIDATING → AWAITING_SCRIPT_APPROVAL → PRODUCTION → READY_FOR_EDIT → EDITING_BY_USER → READY_TO_PUBLISH → PUBLISHED_BY_USER`

Los dos últimos cambios de estado se registran cuando el usuario informa que terminó la edición o la publicación.

---

## Separación de responsabilidades

- Idea Producer selecciona y formula la oportunidad; no la investiga a fondo.
- Research Producer investiga; no escribe el guion.
- Writer escribe y corrige; no valida su propia versión.
- Validator diagnostica; no reescribe.
- Claim Auditor comprueba afirmaciones; no escribe, corrige ni aprueba el guion.
- Script Cutter divide el texto; no lo reescribe ni sintetiza.
- Host Segments Writer escribe introducción, salida y, cuando sean necesarias,
  intervenciones personales intermedias. Cada intervención dura como máximo 20
  segundos y 55 palabras; la introducción termina en «Acompáñame.» y la salida en
  «Seguimos.».
- Audio Producer sintetiza; no cambia el texto ni mezcla música.
- El usuario escucha la narración continua opcional; el orquestador puede registrar
  esa revisión contra el hash sin convertirla en checkpoint editorial.
- Visual Producer diseña el plan; no altera el guion autorizado.
- Visual Asset Producer ejecuta el plan; no aprueba su propio trabajo.
- Music Producer delimita escenas y define sus criterios musicales; el usuario busca y elige las pistas.
- Music Track Producer genera pistas instrumentales, sin voz, a partir de ese
  criterio y solo cuando el usuario elige música generada; no cambia la guía, no
  reemplaza pistas existentes y no mezcla.
- Packaging Producer crea título y miniatura como una sola promesa.
- Packaging Producer limita el título a 60 caracteres, el texto de miniatura a
  cuatro palabras y la composición a tres elementos visuales declarados. La
  miniatura va sin personas y su texto nombra el tema del video.
- Metadata Producer prepara los textos de carga; no publica.
- En supervisado, el usuario puede revisar la miniatura final y el orquestador
  registra esa decisión sin convertirla en checkpoint. En comercial, Gemini
  revisa el PNG vigente y no se fabrica una aprobación humana.
- Video Assembler arma el video completo, con la apertura y el cierre de marca, y
  mezcla las pistas presentes; no genera ni elige música, y trabaja solo después
  de `READY_FOR_EDIT`.
- Production Validator comprueba; no corrige.
- Production Packager organiza únicamente archivos verificados.
- El orquestador mueve artefactos y estado; no elimina checkpoints.
- El usuario edita y publica.

La historia debe ser atractiva, pero nunca puede exigir inventar o distorsionar hechos. Si una versión rigurosa resulta aburrida, se mejora la historia, el conflicto, la analogía o la estructura.

---

## Ejecución y capacidades externas

Hito B: `ProviderRouter` selecciona proveedor/modelo por rol; `GeminiExecutor`
integra Validator y Claim Auditor con salida estructurada, transporte sin
reintentos automáticos y procedencia de URLs. El perfil de ejecución se versiona
explícitamente y no admite mezclar simulación con proveedores reales. Los
proyectos supervisados conservan compatibilidad OpenAI. El modo comercial real
aplica desde D reservas de consumo bajo una política versionada. Detalles en
[`arquitectura/enrutamiento_proveedores.md`](./arquitectura/enrutamiento_proveedores.md).

Evolución G: Claim Auditor Gemini recibe snapshots locales de PDF o HTML estático
del brief aprobado. Los PDF aportan Markdown por página y PNG seleccionados;
HTML aporta Markdown de texto estático. No usa
Google Search ni URL Context. La preparación precede a la reserva de consumo;
originales y derivados se verifican por hash y se incluyen en la entrega.
La evidencia visual reutiliza el mismo PDF cuando existe snapshot vigente; HTML
no se presenta como captura visual y declara sus limitaciones dinámicas.
Detalles y límites en [`arquitectura/evidencia_documental.md`](./arquitectura/evidencia_documental.md).

Hito D: `flujo automatico` conserva un estado operativo separado (`idle`,
`running`, `blocked`, `complete`). Cada llamada comercial de modelo o ElevenLabs
reserva cuota antes de ejecutarse. Los recibos se reutilizan sin repetir llamadas;
los resultados inciertos requieren resolución explícita con evidencia. Un 429
del proveedor no queda incierto: se cobra y detiene con `PROVIDER_LIMIT` hasta reanudar. Cambiar
política o registrar un bloqueo no reinicia consumo ni rondas editoriales. Los
límites de imágenes se aplican a generación narrativa y miniatura en E. Consultar
[`arquitectura/consumo_automatico.md`](./arquitectura/consumo_automatico.md).

Hito E incorpora `production_reviewer` como rol 21. Gemini revisa textos, prompts
y bytes visuales; el autor original corrige. Tres rechazos abren un único
replanteamiento automático del autor; tres rechazos más bloquean el recurso.
Audio se controla técnicamente (no certifica pronunciación ni identidad vocal).
La política sustituye autorización de lote solo en el corredor comercial.
No se inventan aprobaciones humanas de audio o miniatura. Control/Delivery final
comercial se integra desde F; el modo supervisado conserva su operación previa.
Detalles y límites: [`arquitectura/produccion_automatica.md`](./arquitectura/produccion_automatica.md).

Hito F: todo proyecto comercial exige audios completos, informe técnico y unión,
visuales y miniatura producidos, revisiones independientes vigentes y procedencia
ligada a hashes/perfil/consumo. No se usa `production_e_started` como exención.
Solo videos del conductor y pistas musicales admiten pendiente humano no bloqueante.
La entrega incluye las revisiones actuales y las fuentes documentales enlazadas,
no intentos de modelos ni originales rechazados. Reanudar comprueba también los
bytes del paquete publicado; una modificación externa bloquea sin sobrescribir.
Las entregas anteriores registradas e íntegras se conservan antes de reemplazarlas
por una versión nueva. Guía: [`arquitectura/entrega_comercial.md`](./arquitectura/entrega_comercial.md).

Implementación comercial: `src/produccion/agents/registry.py` enlaza los 25 roles
con instrucciones y contratos tipados. Idea Producer, Research Producer, Writer
y Validator están integrados. Claim Auditor crea antes del Checkpoint 2 un mapa
exhaustivo de afirmaciones, extractos y fuentes. Si rechaza en las dos primeras
pasadas, vuelve al Writer; al agotar la tercera, vuelve a Research Producer.
Los coordinadores de Investigación/Editorial y el
orquestador aplican en código sus reglas de enrutamiento y verificación contractual;
no generan contenido ni toman decisiones humanas. El orquestador de Audio delega
los cortes a Script Cutter y la síntesis a Audio Producer. Ambos son especialistas
locales: el primero elige fronteras y el segundo utiliza el adaptador ElevenLabs.
No se requiere una llamada LLM para esas dos funciones. Sus contratos se validan
con Pydantic; solo los roles ejecutados por modelos necesitan además el esquema
estricto del proveedor. Audio exige autorización de consumo del lote y conserva
los resultados para reanudar. Detalles en
[`arquitectura/departamento_audio.md`](./arquitectura/departamento_audio.md).
Visual Producer está integrado mediante el ejecutor de modelos. El Coordinador
Visual verifica la cobertura completa y las fuentes del brief; Visual Asset
Producer separa generación narrativa, render explicativo determinístico y
adquisición de evidencia desde fuente; registra archivos aportados como
especialista local. Comparaciones y composiciones documentales determinísticas se
ejecutan localmente con Matplotlib/Pillow; las páginas PDF se renderizan con
`pypdfium2` sin transcribir ni recrear el documento. En modo
`comercial_automatico`, el corredor dispara la generación narrativa, la
composición determinística y la adquisición de evidencia después de aprobar el
plan; en modo supervisado continúan disponibles los comandos explícitos. El plan
aceptado por contrato no añade un checkpoint humano y ningún recurso recibido se
considera verificado hasta obtener la revisión independiente vigente. Detalles en
[`arquitectura/departamento_visual.md`](./arquitectura/departamento_visual.md).
Host Segments Writer entrega texto literal e indicaciones separadas para cada
segmento del conductor, y un `image_prompt` en el intro y el outro. Después de
la entrega, el armado genera con ese texto la voz (ElevenLabs, voz del perfil del
canal) y la imagen (revisada por Gemini) del intro y del outro; los MP4 grabados
quedan como pendiente opcional. Music
Producer cubre los cortes por escenas narrativas y deja la selección de pistas al usuario.
Packaging y Metadata preparan propuestas y textos de carga, sin añadir otro
checkpoint ni publicar. Los cuatro usan modelos exactos de `.env_modelos`. Los
aportes se registran con hash y procedencia, pero no se auto verifican. El copy de
miniatura puede revisarse como una versión local inmutable. En modo supervisado,
la revisión humana opcional se registra aparte contra el hash del PNG. En modo
`comercial_automatico`, el fondo se genera, el copy se compone localmente y
Gemini revisa el PNG vigente; esa revisión permite continuar sin aprobación
humana adicional. Ninguna de las dos rutas cambia los checkpoints formales.
Detalles en
[`arquitectura/hito7_contenidos.md`](./arquitectura/hito7_contenidos.md).
Production Validator y Production Packager son especialistas locales deterministas:
el primero verifica aprobaciones, contratos, cobertura, archivos y hashes; el
segundo copia únicamente las versiones vigentes y publica `READY_FOR_EDIT` por
renombrado. En comercial, solo `host_video` y `music_track` pueden continuar como
`pending` sin bloquear; en supervisado se conserva el inventario amplio de aportes
externos. Un artefacto `produced` o `approved` ausente o modificado siempre
bloquea. Detalles en
[`arquitectura/control_entrega.md`](./arquitectura/control_entrega.md).
Una salida debe coincidir
con proyecto, revisión, agente, contrato y hash de instrucciones antes de
registrarse. Los modelos no cambian etapas ni registran aprobaciones directamente.
La ejecución simulada se identifica en artefactos y tareas; no debe mezclarse con
ejecución real en el mismo proyecto. El código aplica las transiciones permitidas.

Todos los agentes tienen contrato propio. La existencia de un agente no garantiza acceso a un servicio externo.

En modo supervisado, cuando una etapa dependa de ElevenLabs, generación de
imágenes u otra herramienta no conectada, el agente produce el manifiesto y las
instrucciones correspondientes, marca el estado como pendiente y reporta la
dependencia. En `comercial_automatico`, audio, visuales y miniatura son obligatorios:
la falta de proveedor, cuota o archivo bloquea en vez de degradarlos a pendientes
humanos. El Music Producer entrega criterios para la Biblioteca de audio de
YouTube y, por escena, el bloque `lyria` en inglés con el esquema exacto que se
mandaría a Lyria (género y ánimo de una lista cerrada tomada de sus guías
oficiales); no genera ni descarga música. El esquema se valida al nacer la guía
y otra vez en el Coordinador Musical antes de consumir; lo que no cumple no se
manda. El Coordinador Musical también encarga la guía a Music Producer y la
verifica; el archivado común de textos y el Production Reviewer no cambian. Ningún agente debe afirmar que generó un
archivo inexistente.

La música tiene tres modos, elegidos por configuración o por video: `ninguna`
(predeterminado), `propia` y `lyria`. El modo de cada video queda guardado en su
proyecto al crearlo y se respeta al reanudar. Con `propia` el usuario aporta las pistas y
responde por sus derechos. Con `lyria`, el Coordinador Musical encarga a Music
Track Producer una pista instrumental por cada escena sin archivo después de
`READY_FOR_EDIT` y verifica cada entrega contra su recibo, bajo el límite
`music_tracks` de la política de consumo y con un recibo por pista. La música no
entra al paquete de entrega ni a su verificación: una falla al generarla nunca
bloquea ni invalida un video entregado, y el video sin música se entrega siempre.
Las pistas generadas se conservan en la biblioteca de audio configurada. El
video lo arma Video Assembler por encargo del Coordinador de Postproducción, de
principio a fin: apertura, intro, contenido, outro y cierre, con los archivos de
marca, la voz y las fotos del conductor de `<perfil>.youtube.json`. `video_final/`
guarda el video completo sin música, el video completo con música y la portada para
subir a YouTube, con el rostro real del conductor; la miniatura del paquete va sin
personas;
los coordinadores no se llaman entre sí: después de la entrega el orquestador
es el comando `producir` o `video ensamblar`. Detalles
en [`arquitectura/video_base.md`](./arquitectura/video_base.md).

Las escenas realistas usan generación narrativa sobria sin texto, cifras,
gráficas, interfaces, documentos, logotipos ni pantallas creados por el modelo.
Los visuales explicativos se componen mediante un renderer determinístico a partir
de datos verificados; nunca mediante generación de imagen.

La evidencia real es siempre material obtenido de la fuente exacta aprobada. No
puede generarse, recrearse, completarse ni sustituirse mediante inteligencia
artificial. Debe conservar URL de procedencia y hash del archivo. Si la fuente no
está disponible o no coincide, el recurso permanece pendiente o bloqueado.

Claim Auditor acepta snapshots PDF y HTML estático con original, derivados y
hashes. Solo procesa URLs del brief aprobado; una alternativa requiere nuevo
brief y aprobación humana. No consulta APIs ni CSV. Un PDF o HTML aportado manualmente
exige declarar origen, autor y hash mediante `fuentes aportar`; se distingue
del material descargado automáticamente y no implica aprobación factual ni
verificación remota de su procedencia. La invitación al aporte es opcional;
sin evidencia requerida la auditoría permanece bloqueada antes de consumir.
Detalles en [`arquitectura/evidencia_documental.md`](./arquitectura/evidencia_documental.md).
