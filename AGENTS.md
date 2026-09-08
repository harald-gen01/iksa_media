# Sistema multiagente de producción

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

El ExecPlan activo para construir el motor local es [`.agent/execplans/motor_produccion.md`](./.agent/execplans/motor_produccion.md). Debe actualizarse durante la implementación para que `Progress`, descubrimientos, decisiones y resultados reflejen el estado real.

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
| `music_producer` | [`music_producer.md`](./agentes/departamentos/musical/music_producer.md) | Define el mapa y la guía musical por escena |

### Departamento de YouTube

| ID del agente | Archivo de instrucciones | Rol principal |
| :--- | :--- | :--- |
| `packaging_producer` | [`packaging_producer.md`](./agentes/departamentos/youtube/packaging_producer.md) | Crea título y miniatura como una promesa conjunta |
| `metadata_producer` | [`metadata_producer.md`](./agentes/departamentos/youtube/metadata_producer.md) | Prepara descripción, hashtags y etiquetas |

### Departamento de Control y Entrega

| ID del agente | Archivo de instrucciones | Rol principal |
| :--- | :--- | :--- |
| `production_validator` | [`production_validator.md`](./agentes/departamentos/control_entrega/production_validator.md) | Comprueba integridad y cobertura |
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

### Checkpoint 1 — Research Brief

El usuario aprueba la historia, el conflicto, la evidencia y los límites antes de escribir el guion.

### Checkpoint 2 — Guion final

Después del veredicto aprobatorio del Validator y una auditoría factual aprobada,
el usuario decide si el guion pasa a producción.
Si el usuario edita el TXT vigente, el motor debe incorporar el cambio como una
enmienda humana versionada, restaurar el artefacto anterior y repetir Claim
Auditor. Esto no cuenta como una cuarta ronda Writer → Validator.

### Handoff final — Edición y publicación

El sistema entrega el paquete de producción. El usuario edita en iMovie y publica o programa el video en YouTube.

---

## Contratos de entrada y salida

### `research_producer` → `writer`

El Research Brief debe contener exactamente estas 10 secciones:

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

Cada dato material debe incluir una fuente y su significado. El brief debe distinguir hechos, interpretaciones y escenarios.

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

### Guion aprobado → `visual_producer`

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

- guion final aprobado;
- archivos de texto para locución, uno por corte;
- audios generados o un manifiesto claro de audios pendientes;
- plan visual maestro;
- recursos visuales con nombres coincidentes con el plan;
- fuentes y evidencia documental;
- guía de música por escena para buscar en la Biblioteca de audio de YouTube;
- propuesta de introducción y salida personales;
- propuestas complementarias de título y miniatura;
- miniatura producida y su revisión humana ligada al hash, cuando existan;
- descripción, hashtags y etiquetas;
- instrucciones breves para ensamblar el material en iMovie;
- inventario de archivos faltantes o pendientes.

---

## Estado persistente y reanudación

Todos los agentes deben respetar [`arquitectura/estructura_proyecto.md`](./arquitectura/estructura_proyecto.md).

Los proyectos de video no deben guardarse obligatoriamente dentro del repositorio del sistema.

Al crear un video, el usuario debe proporcionar una ruta de proyecto. Esa ruta será la raíz exclusiva de sus artefactos y puede estar fuera de `/ruta/local/produccion`.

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
- Host Segments Writer escribe únicamente la introducción y la salida.
- Audio Producer sintetiza; no cambia el texto ni mezcla música.
- El usuario escucha la narración continua opcional; el orquestador puede registrar
  esa revisión contra el hash sin convertirla en checkpoint editorial.
- Visual Producer diseña el plan; no altera el guion aprobado.
- Visual Asset Producer ejecuta el plan; no aprueba su propio trabajo.
- Music Producer delimita escenas y define sus criterios musicales; el usuario busca y elige las pistas.
- Packaging Producer crea título y miniatura como una sola promesa.
- Packaging Producer limita el título a 60 caracteres, el texto de miniatura a
  cuatro palabras y la composición a tres elementos visuales declarados.
- Metadata Producer prepara los textos de carga; no publica.
- El usuario revisa la miniatura final; el orquestador registra esa decisión sin
  convertirla en un checkpoint editorial ni alterar el archivo.
- Production Validator comprueba; no corrige.
- Production Packager organiza únicamente archivos verificados.
- El orquestador mueve artefactos y estado; no elimina checkpoints.
- El usuario edita y publica.

La historia debe ser atractiva, pero nunca puede exigir inventar o distorsionar hechos. Si una versión rigurosa resulta aburrida, se mejora la historia, el conflicto, la analogía o la estructura.

---

## Ejecución y capacidades externas

Implementación hasta el Hito 9: `src/produccion/agents/registry.py` enlaza los 20 roles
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
`pypdfium2` sin transcribir ni recrear el documento. La generación narrativa no se
dispara automáticamente desde el orquestador. El plan
aceptado por contrato no añade un checkpoint humano y los recursos recibidos no
se consideran verificados. Detalles en
[`arquitectura/departamento_visual.md`](./arquitectura/departamento_visual.md).
Host Segments Writer entrega texto literal e indicaciones separadas para cada
segmento del conductor; sus MP4 permanecen pendientes hasta ser aportados. Music
Producer cubre los cortes por escenas narrativas y deja la selección de pistas al usuario.
Packaging y Metadata preparan propuestas y textos de carga, sin añadir otro
checkpoint ni publicar. Los cuatro usan modelos exactos de `.env_modelos`. Los
aportes se registran con hash y procedencia, pero no se auto verifican. El copy de
miniatura puede revisarse como una versión local inmutable; su aprobación humana
se registra aparte, ligada al hash del PNG vigente, y no cambia los dos checkpoints
formales. Detalles en
[`arquitectura/hito7_contenidos.md`](./arquitectura/hito7_contenidos.md).
Production Validator y Production Packager son especialistas locales deterministas:
el primero verifica aprobaciones, contratos, cobertura, archivos y hashes; el
segundo copia únicamente las versiones vigentes y publica `READY_FOR_EDIT` por
renombrado. Los aportes externos que continúan `pending`, incluido GeminiFlow, se
reportan sin bloquear; un artefacto `produced` o `approved` ausente o modificado
sí bloquea. Detalles en
[`arquitectura/control_entrega.md`](./arquitectura/control_entrega.md).
Una salida debe coincidir
con proyecto, revisión, agente, contrato y hash de instrucciones antes de
registrarse. Los modelos no cambian etapas ni registran aprobaciones directamente.
La ejecución simulada se identifica en artefactos y tareas; no debe mezclarse con
ejecución real en el mismo proyecto. El código aplica las transiciones permitidas.

Todos los agentes tienen contrato propio. La existencia de un agente no garantiza acceso a un servicio externo.

Cuando una etapa dependa de ElevenLabs, generación de imágenes u otra herramienta no conectada, el agente debe producir el manifiesto y las instrucciones correspondientes, marcar el estado como pendiente y reportar la dependencia. El Music Producer entrega criterios para la Biblioteca de audio de YouTube; no genera ni descarga música. Ningún agente debe afirmar que generó un archivo inexistente.

Las escenas realistas usan generación narrativa sobria sin texto, cifras,
gráficas, interfaces, documentos, logotipos ni pantallas creados por el modelo.
Los visuales explicativos se componen mediante un renderer determinístico a partir
de datos verificados; nunca mediante generación de imagen.

La evidencia real es siempre material obtenido de la fuente exacta aprobada. No
puede generarse, recrearse, completarse ni sustituirse mediante inteligencia
artificial. Debe conservar URL de procedencia y hash del archivo. Si la fuente no
está disponible o no coincide, el recurso permanece pendiente o bloqueado.
