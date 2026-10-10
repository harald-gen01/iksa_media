# Motor de producción

Estado: Hitos 1–9 completados. El piloto real recorrió Idea, Research, Editorial,
Audio, Visual, Contenido Humano, Música, YouTube, Control y Entrega hasta
`READY_FOR_EDIT`. La entrega contiene únicamente versiones vigentes, inventario y
guía de iMovie; los MP4 del conductor y las pistas musicales permanecen como
aportes humanos no bloqueantes. Las pruebas automatizadas no consumen APIs.
GeminiFlow, descarga de música, edición y publicación no están conectados.

Para empezar desde una idea o retomar después de cerrar VS Code, consultar la
[rutina conversacional para un video nuevo](arquitectura/operacion.md#rutina-conversacional-para-un-video-nuevo).

## Producir un video desde una idea

Configuración inicial, una sola vez por máquina. No guarda credenciales; queda en
`.produccion.json`, que Git ignora:

```sh
uv run produccion configurar --raiz /ruta/absoluta/proyectos_videos \
  --perfil /ruta/absoluta/canal.json --contexto 'Audiencia y tratamiento del canal'
```

Después, cada video es un solo comando:

```sh
uv run produccion producir --idea 'La idea del video'
uv run produccion producir --archivo /ruta/absoluta/idea.txt --titulo 'Título provisional'
```

El motor crea una carpeta nueva y exclusiva dentro de la raíz configurada
(`AAAAMMDD-HHMMSS-titulo`), registra el proyecto comercial, la política de
consumo, la idea y el perfil de ejecución, y avanza hasta `READY_FOR_EDIT` o hasta
un bloqueo operativo. No pide aprobaciones. La salida muestra la ruta, la etapa y,
si se detuvo, el código del bloqueo. Para continuar el mismo video:

```sh
uv run produccion producir --reanudar /ruta/absoluta/del/video
```

Código de salida: `0` terminado o en curso, `2` bloqueado, `1` error local.
`--contexto` sustituye la audiencia por defecto para un video, `--ejecucion
simulada` ensaya sin consumir APIs y `--json` imprime el resumen como JSON.
`--archivo` acepta texto libre o un JSON con `ideas` y `audience_context`.

## Preparación

### Descarga automática y aportes manuales de PDF o HTML

Claim Auditor intenta descargar automáticamente PDF y HTML estático desde las URLs
del brief aprobado. No consulta APIs ni CSV. Solo cuando una descarga falla, el
usuario puede aportar el mismo PDF o HTML original; esto declara su procedencia
sin aprobar su contenido factual.

```sh
uv run produccion fuentes estado --ruta /ruta/absoluta/video
mkdir -p /ruta/absoluta/video/01_investigacion/aportes
# Coloca ahí el PDF o HTML original descargado desde la URL aprobada.
shasum -a 256 /ruta/absoluta/video/01_investigacion/aportes/reporte.pdf
uv run produccion fuentes aportar --ruta /ruta/absoluta/video \
  --fuente ID_DEL_BRIEF --brief-sha256 HASH_MOSTRADO_POR_ESTADO \
  --archivo 01_investigacion/aportes/reporte.pdf --sha256 HASH_DEL_ARCHIVO \
  --aportado-por 'Nombre del usuario' --confirmar-origen
```

Después reanuda con el ejecutor habitual. Para un flujo automático bloqueado,
usa `--reintentar-seguro` con el mismo modo de ejecución. El aporte no llama
a Gemini ni registra aprobaciones. Una URL alternativa requiere un nuevo brief
aprobado. Consulta [evidencia documental](arquitectura/evidencia_documental.md)
para límites de HTML estático y procedencia de aportes.

Evolución comercial, Hito A: `proyecto crear` acepta `--modo supervisado`
(predeterminado) o `--modo comercial_automatico`. En simulación, después de aprobar
el brief, `ejecutar --ejecutor simulado` valida el guion y registra su autorización
técnica antes de entrar en producción.
Conserva la comprobación independiente de Validator y Claim Auditor, pero no pide
una aprobación humana del guion. Hito B incorpora Gemini para Validator y Claim
Auditor y `--ejecutor configurado` para enrutamiento por rol. Hito C incorpora
ciclos editoriales autónomos,
promoción multiproveedor ligada al perfil y enmiendas humanas versionadas con
reauditoría factual, sin una cuarta ronda del Validator. El modo supervisado
conserva sus checkpoints.

Hito D incorpora `consumo registrar/estado/resolver` y
`flujo automatico --ejecucion simulada|real`. La ejecución real exige perfil,
credenciales y política; reserva cuota antes de llamar y recupera respuestas sin
repetir consumo. Hito E añade audio técnico y unión, recursos y miniatura física,
con revisión independiente Gemini. Hito F comprueba revisiones, archivos, perfiles
y procedencia y publica `READY_FOR_EDIT` de forma recuperable. Solo MP4 del
conductor y pistas musicales pueden quedar pendientes en comercial. Configuración, límites y
reanudación: [consumo automático](arquitectura/consumo_automatico.md).
Producción y límites: [Hito E](arquitectura/produccion_automatica.md).
Instalación BYOK, privacidad y entrega: [operación comercial](arquitectura/entrega_comercial.md).
El Hito G quedó validado con un piloto comercial real que llegó a
`READY_FOR_EDIT` mediante una sola aprobación humana del Research Brief. La
regresión final cerró con 461 pruebas, Ruff, Doctor e integridad correctos.
Diseño y avance: [ExecPlan comercial](.agent/execplans/automatizacion_comercial.md).

### Flujo comercial real probado

Para cada video, el usuario proporciona la ruta y el contenido inicial de la
idea. La entrada permanente vive en `idea/idea.json`; no se infiere una idea ni se
usa un archivo temporal. Al crear el proyecto comercial se registra una
instantánea de la política canónica. Un cambio posterior de límites requiere una
nueva política explícita y nunca reinicia el consumo acumulado.

```sh
uv run produccion proyecto crear --ruta RUTA --titulo TITULO --perfil PERFIL_JSON --modo comercial_automatico
uv run produccion perfil-ejecucion fijar --ruta RUTA
uv run produccion flujo automatico --ruta RUTA --ejecucion real --entrada RUTA/idea/idea.json
```

El recorrido comercial no pide validaciones humanas por video. El corredor
investiga, valida las fuentes, registra la autorización técnica del brief en
`10_manifiestos/autorizacion_brief_vNNN.json` y continúa con Writer, Validator, Claim Auditor, cortes, audio, visuales,
revisiones, contenidos, empaque, miniatura, metadatos, Control y entrega hasta
`READY_FOR_EDIT`, salvo un bloqueo real y recuperable. Repetir el mismo comando
reanuda desde el primer pendiente:

```sh
uv run produccion flujo automatico --ruta RUTA --ejecucion real --max-acciones 100
```

Los bloqueos por credenciales, presupuesto, fuentes inaccesibles o resultado
externo incierto son incidentes operativos, no aprobaciones editoriales.

Desde `/ruta/local/produccion3`, con uv instalado:

```sh
uv sync --locked
PLAYWRIGHT_BROWSERS_PATH=0 uv run python -m playwright install --only-shell chromium
uv run produccion doctor
uv run produccion --help
```

El segundo comando descarga Chromium sin ventana dentro de `.venv` (no en la caché
global del usuario). El motor lo usa únicamente para leer páginas públicas cuyo
texto depende de JavaScript. Hay que repetirlo si `uv sync` reinstala Playwright.

Todo Python y sus dependencias se ejecutan en `.venv`. No instalar con pip global
ni usar `uv run --active` para apuntar a otro ambiente. La versión admitida es
Python 3.11. `uv.lock` fija las dependencias reproducibles. `requirements.txt` es
una exportación compatible para consumidores externos; no sustituye a
`pyproject.toml` ni a `uv.lock` como fuentes de dependencias.

Regenerar esa exportación únicamente desde el lockfile:

```sh
uv export --locked --format requirements.txt --no-dev --no-hashes --no-emit-project --output-file requirements.txt
```

## Configuración

Hito B: usar `PROVIDER_<ROL>` y `MODEL_<ROL>` en `.env_modelos`; si se omite la
pareja, sigue funcionando `OPENAI_MODEL_<ROL>`. El ejemplo incluye los diez roles.
Gemini requiere `GEMINI_API_KEY` en `.env`. `--ejecutor configurado` fija el perfil
completo y selecciona el proveedor efectivo por especialista. Consultar
[enrutamiento de proveedores](arquitectura/enrutamiento_proveedores.md) para
modelos compatibles, procedencia de fuentes y revisión explícita del perfil.

El paquete técnico se llama `motor-produccion`; el comando sigue siendo
`produccion`. El nombre del canal se puede definir con `CHANNEL_NAME` en `.env`
o en el entorno. Es opcional y no cambia nombres de paquetes, comandos ni rutas.
`canal crear` usa ese valor cuando no se indica `--nombre`. Cada video guarda
una copia versionada del perfil del canal. Idea Producer recibe ese perfil al ejecutarse.

Los servicios son opcionales en este hito. Para prepararlos, crear `.env` en la
raíz del sistema usando `.env.example` como plantilla y completar sus valores.
El entorno del proceso tiene prioridad, incluso cuando una variable está vacía.
La CLI no busca credenciales en la carpeta actual ni en carpetas de videos.
`doctor` informa valores ausentes sin mostrar claves y sin comprobarlas en la red.
Código de salida: `0` si el ambiente local funciona; `1` si hay un error local.

La herramienta histórica `herramientas/audio/7_audio_custom.py` mantiene su propia
configuración en `herramientas/audio/config/.env` o variables del entorno. Se
conserva intacta, incluido `--carpeta`. El adaptador nuevo toma la configuración
de la raíz del sistema y conserva sus ajustes de síntesis.

## Desarrollo

```sh
uv run ruff check .
uv run python -m pytest
```

Las pruebas son locales y no consumen APIs. Ruff revisa el código nuevo; el script
histórico de audio queda excluido para conservarlo intacto. Desde el Hito 5, cada
archivo nuevo de código o pruebas tiene un máximo de 150 líneas físicas y una
responsabilidad clara; véase [AGENTS.md](AGENTS.md).

## Canales y proyectos

Elegir rutas absolutas para el perfil y para el video. El perfil es un JSON sin
credenciales; se puede reutilizar para tantos videos como se necesite. Ejemplo
temporal desde la raíz del repositorio:

```sh
DEMO_ROOT=$(mktemp -d /tmp/produccion-demo.XXXXXX)
uv run produccion canal crear --archivo "$DEMO_ROOT/canal.json" --nombre "Canal demo"
uv run produccion proyecto crear --ruta "$DEMO_ROOT/video" --titulo "Video demo" --perfil "$DEMO_ROOT/canal.json"
uv run produccion proyecto estado --ruta "$DEMO_ROOT/video"
uv run produccion proyecto estado --ruta "$DEMO_ROOT/video" --json
uv run produccion proyecto verificar --ruta "$DEMO_ROOT/video"
```

Para uso real, sustituir las rutas temporales por las ubicaciones elegidas.
`canal crear` admite `--idioma`, `--tono` y `--regla` repetible. Por omisión usa
español mexicano, tono narrativo y reglas de evidencia; cada perfil tiene un UUID
estable. Esos valores se guardan como datos; su aplicación a agentes es trabajo
de los próximos hitos.

```sh
uv run produccion canal renombrar --archivo "$DEMO_ROOT/canal.json" --nombre "Nuevo nombre"
```

Renombrar incrementa la versión y conserva el ID. Los videos existentes mantienen
su copia original; los nuevos reciben la versión actual. Cambiar el nombre no
mueve carpetas ni modifica aprobaciones.

Repetir `proyecto crear` sobre un proyecto válido muestra su estado y conserva
título, perfil y archivos. Una carpeta ocupada sin manifiesto requiere
`--permitir-no-vacia`: sus archivos se conservan. Un archivo que ocupe una carpeta
requerida, una bitácora huérfana o un enlace simbólico interno produce un error.

`verificar` comprueba carpetas, hashes SHA-256 de artefactos producidos y aprobados,
esquema y correspondencia de manifiesto y bitácora. Los artefactos declarados
pendientes se cuentan por separado; no se presentan como producidos. Código de
salida `0` indica integridad local, no aprobación editorial ni producción completa.
Código `1` indica un error. Los comandos de lectura no reparan ni escriben archivos.

## Estado y recuperación

`project.json` es el estado canónico. `10_manifiestos/events.jsonl` guarda un evento
por revisión, empezando en cero. El modelo incluye versiones, veredictos,
aprobaciones ligadas a hashes, tareas, cobertura y pendientes para los próximos hitos.
No editar el manifiesto manualmente: su hash se coteja con la bitácora.

El almacén usa `.project.lock` para excluir escrituras simultáneas y una revisión
esperada para rechazar resultados obsoletos. `.project.pending.json` conserva una
actualización en curso. Si una ejecución se interrumpe:

```sh
uv run produccion proyecto recuperar --ruta "$DEMO_ROOT/video"
uv run produccion proyecto verificar --ruta "$DEMO_ROOT/video"
```

La recuperación termina la transacción registrada y conserva su ID de evento.
Puede repetirse. Una cola JSONL parcialmente escrita solo se repara si coincide
con el evento pendiente; contenido desconocido o un manifiesto cambiado provoca
un error para revisión manual. No borrar el journal ni el archivo de bloqueo.
Los temporales `.project.json-*.tmp` o similares dejados antes de registrar una
transacción no se consideran estados válidos y no se importan automáticamente.

Esta versión usa bloqueo POSIX y está verificada en macOS sobre almacenamiento
local. No promete coordinación distribuida ni comportamiento equivalente en
carpetas de red. El mecanismo combina [reemplazo atómico y sincronización](https://docs.python.org/3.11/library/os.html#os.replace)
con [bloqueo de archivos](https://docs.python.org/3.11/library/fcntl.html).

## Agentes

```sh
uv run produccion agente listar
uv run produccion agente contrato --id idea_producer
uv run produccion agente acciones --ruta "$DEMO_ROOT/video"
```

El catálogo comprueba IDs únicos y archivos de instrucciones existentes. Cada rol
tiene contrato de transporte tipado. Idea Producer, Research Producer, Writer y
Validator están integrados. Claim Auditor revisa cada afirmación material contra
el brief y sus fuentes antes de la aprobación humana del guion supervisado o de
la promoción técnica comercial. Orquestador y coordinadores de Investigación/Editorial
aplican reglas deterministas de enrutamiento y contratos sin redactar contenido.
Audio está integrado con especialistas locales. Visual Producer diseña el plan
mediante un modelo y Visual Asset Producer prepara solicitudes y registra recursos
localmente. Host Segments Writer, Music Producer, Packaging Producer, Metadata
Producer, Production Validator y Production Packager están integrados. Los dos
últimos son deterministas y no usan modelos ni credenciales.

Crear `idea/idea.json` dentro del proyecto con una o más propuestas y contexto de
audiencia proporcionados por el usuario:

```json
{
  "ideas": ["Una anomalía que queremos investigar"],
  "audience_context": "Público interesado en entender historias financieras"
}
```

La entrada debe conservarse dentro del proyecto. Para el proyecto de demostración,
guardarla en `$DEMO_ROOT/video/idea/idea.json` y ejecutar:

```sh
uv run produccion agente ejecutar --ruta "$DEMO_ROOT/video" --id idea_producer --entrada "$DEMO_ROOT/video/idea/idea.json" --ejecutor simulado
```

La simulación es determinista, no consume APIs y etiqueta sus textos como
`SIMULACIÓN`. Una salida válida se registra en `01_investigacion/idea_<ID>.json`,
con agente, ejecutor, modelo, versión contractual y hash de instrucciones. El
proyecto pasa de `IDEA` a `RESEARCH`, con una tarea completada. `produccion ejecutar`
continúa con Investigación y Editorial. Una salida inválida conserva etapa, revisión y artefactos; solo
registra el rechazo en el historial de intentos.

Repetir el mismo comando reutiliza la tarea completada. El motor rechaza entradas
o instrucciones cambiadas para esa tarea terminada y evita mezclar simulación con
ejecución real. Usar un proyecto de prueba separado para simulaciones.

Para ejecutar el adaptador real, guardar `OPENAI_API_KEY` en `.env` y seleccionar
en `.env_modelos` un modelo exacto para cada especialista integrado:
`OPENAI_MODEL_IDEA_PRODUCER`, `OPENAI_MODEL_RESEARCH_PRODUCER`,
`OPENAI_MODEL_WRITER`, `OPENAI_MODEL_VALIDATOR`, `OPENAI_MODEL_CLAIM_AUDITOR`,
`OPENAI_MODEL_VISUAL_PRODUCER`,
`OPENAI_MODEL_HOST_SEGMENTS_WRITER`, `OPENAI_MODEL_MUSIC_PRODUCER`,
`OPENAI_MODEL_PACKAGING_PRODUCER` y `OPENAI_MODEL_METADATA_PRODUCER`. Después elegir
`--ejecutor openai` sobre un proyecto nuevo. Esa opción invoca la API y puede
consumir saldo. Ningún ID de modelo se define en el código.
`OPENAI_MODEL_IMAGE_GENERATOR` queda reservado en `.env_modelos`; el flujo admite
prompts únicamente para escenas narrativas, especificaciones determinísticas para
explicativos y fuentes exactas para evidencia. El corredor comercial ejecuta esas
tres rutas, conserva procedencia y exige revisión Gemini de los bytes producidos.
El adaptador usa [Agents SDK](https://developers.openai.com/api/docs/guides/agents)
y [salidas estructuradas](https://developers.openai.com/api/docs/guides/structured-outputs);
carga un solo rol por llamada, sin handoffs. Solo Research Producer dispone de
[búsqueda web](https://developers.openai.com/api/docs/guides/tools-web-search).
El adaptador registra las URLs devueltas por búsquedas completadas y el motor
rechaza fuentes declaradas que no aparecen en ese registro. Esto verifica la
procedencia, no prueba por sí mismo la veracidad de cada afirmación. El checkpoint
del brief y la revisión editorial siguen siendo necesarios. Las pruebas del
adaptador interceptan el proveedor y no verifican credenciales ni acceso real.

`10_manifiestos/ejecuciones/<ID>.json` conserva solicitud y resultado de cada
intento, sin claves. `.execution.lock` impide ejecutar dos especialistas
simultáneamente en el mismo proyecto. Si existe una respuesta válida pero falló
su aplicación, repetir el comando la reutiliza. Si quedó un journal del proyecto,
ejecutar primero `proyecto recuperar`: ahora también recupera el archivo generado.

Un intento interrumpido antes de guardar respuesta se considera incierto; el
motor no repite la llamada automáticamente. `--reintentar` permite repetirla
explícitamente y archiva el intento anterior. Puede producir consumo adicional
si el proveedor había respondido antes de perderse la conexión. Las llamadas del
adaptador tienen un turno y timeout de 60 segundos para Idea/Writer/Validator;
Research dispone de hasta tres turnos y timeout de 180 segundos. Claim Auditor,
Visual Producer y Music Producer disponen de 300 segundos por solicitud.
Ninguna llamada tiene reintentos HTTP automáticos.

## Investigación y Editorial

Después de ejecutar Idea Producer, continuar hasta el primer checkpoint:

```sh
uv run produccion ejecutar --ruta "$DEMO_ROOT/video" --ejecutor simulado --hasta-checkpoint
```

El modo simulado utiliza hechos y fuentes ficticias claramente etiquetados para
probar el flujo. La opción `--ejecutor openai` usa el servicio real y requiere un
modelo compatible con búsqueda web y salidas estructuradas. Mantener el mismo tipo
de ejecutor durante todo el proyecto.

Research entrega exactamente diez secciones en JSON y una vista Markdown. Incluye
5–10 datos con significado, clasificación y referencias; fuentes con URL e ID;
un hallazgo más sorprendente, contradicciones y límites. Sus archivos viven en
`01_investigacion/brief_vNNN.json` y `.md`. El motor imprime el archivo a revisar,
su versión y SHA-256, y se detiene en `AWAITING_BRIEF_APPROVAL`.

Para aprobar, copiar la versión y el hash mostrados. Los valores `HASH_DEL_BRIEF`
y `HASH_DEL_GUION` siguientes son marcadores que deben sustituirse:

```sh
uv run produccion aprobar brief --ruta "$DEMO_ROOT/video" --version 1 --sha256 HASH_DEL_BRIEF --por "Tu nombre"
uv run produccion ejecutar --ruta "$DEMO_ROOT/video" --ejecutor simulado --hasta-checkpoint
```

La aprobación muestra el contenido y pide confirmación en terminal. Si la decisión
humana ya fue expresada al orquestador, se puede añadir `--confirmar`. Rechazarla no
modifica el manifiesto. Aceptarla registra usuario, hora, archivo, versión y hash.
Si el proyecto cambia durante la confirmación, la aprobación se rechaza como obsoleta.

Writer recibe automáticamente el brief aprobado y, al corregir, el guion y el
diagnóstico vigentes. Validator recibe el mismo brief, la nueva versión del guion
y el número de pasada. Cada guion tiene JSON y TXT en `02_guion/versiones/`; cada
diagnóstico tiene JSON y Markdown. Ninguna versión anterior se sobrescribe.

`REESCRIBIR` permite otra versión solo en las pasadas 1 y 2. En la tercera se
admiten `APROBADO`, `APROBADO CON OBSERVACIONES` o `REPLANTEAR`. Un resultado que no
corresponda a su ronda se rechaza sin avanzar. Los coordinadores guardan reportes
de estado y referencias en `10_manifiestos/`.

`REPLANTEAR` devuelve la idea, el brief anterior y el diagnóstico a Investigación.
Se genera un nuevo brief con otra versión y se solicita otra aprobación humana.
Solo esa aprobación abre un ciclo nuevo y reinicia el contador de pasadas; las
versiones de guion siguen aumentando y las aprobaciones históricas se conservan.

Un veredicto aprobatorio abre `AUDITING_CLAIMS`. El motor ejecuta Claim Auditor;
si aprueba, entonces se detiene en `AWAITING_SCRIPT_APPROVAL`. Revisar guion,
diagnóstico y mapa factual antes de confirmar:

```sh
uv run produccion aprobar guion --ruta "$DEMO_ROOT/video" --version 1 --sha256 HASH_DEL_GUION --por "Tu nombre"
```

La confirmación cambia a `PRODUCTION` y deja una copia de texto aprobada en
`02_guion/aprobado/guion_vNNN.txt`. No produce aún audios ni visuales. El comando
`ejecutar` siempre respeta checkpoints, con o sin `--hasta-checkpoint`.

Si una auditoría heredada rechaza un proyecto que ya estaba en `PRODUCTION`, usar
`agente corregir-auditoria --ruta RUTA`. El comando conserva el historial y vuelve
al Writer. Al aprobar el guion corregido, los derivados anteriores dejan de estar
vigentes; cortes y audios nuevos usan el prefijo de versión, por ejemplo
`v003_corte_001`, para que ningún archivo previo sea sobrescrito.

No editar un TXT canónico para dejarlo como versión final sin registrarlo. Si el
usuario hace ajustes durante el Checkpoint 2, ejecutar `agente incorporar-edicion
--ruta RUTA`: el motor restaura el archivo anterior, crea una versión nueva con
autoría humana y exige nuevamente Claim Auditor.

Para ejecutar explícitamente la auditoría cuando sea la acción habilitada:

```sh
uv run produccion agente ejecutar --ruta "$DEMO_ROOT/video" --id claim_auditor --ejecutor openai
```

Claim Auditor no reescribe ni aprueba el guion. Registra
`mapa_afirmaciones_vNNN.json` y una vista Markdown: cada extracto material queda
ligado a IDs y URLs del brief y recibe `RESPALDADA`, `EXAGERADA` o `SIN_RESPALDO`.
Toda cifra escrita con dígitos debe aparecer en el mapa. Una auditoría rechazada
vuelve al Writer si quedan pasadas; en la tercera vuelve a Investigación. Sólo una
auditoría sin huecos y completamente respaldada abre el Checkpoint 2.

Para ejecutar solo la etapa habilitada se puede usar `agente ejecutar --id
research_producer`, `writer` o `validator`, con `--ruta` y `--ejecutor`. No pasar
`--entrada`: el coordinador resuelve archivos y versiones desde el proyecto.

## Cortes y audio

Con el guion aprobado, el orquestador general delega al de Audio para crear los
cortes. Esta operación es local y no necesita claves:

```sh
uv run produccion ejecutar --ruta "$DEMO_ROOT/video"
```

También se puede pedir únicamente `produccion cortes crear --ruta RUTA`. Crea
`03_cortes/corte_001.txt`, etc., y `10_manifiestos/cortes_vNNN.json`, la entrada
compartida de Audio y Visual. Concatenar los TXT reconstruye exactamente el archivo
aprobado, incluidos sus espacios y saltos de línea. La referencia es 48 palabras
por corte; una oración larga puede excederla. `--palabras N` permite otra referencia.
Las fronteras se buscan con puntuación y párrafos; no se realiza interpretación
narrativa ni se eliminan encabezados del texto aprobado.

Si están identificados los actos, `--actos /ruta/actos.json` recibe una lista como
`[{"start": 0, "act": "Apertura"}, {"start": 250, "act": "Desarrollo"}]`.
`start` es una posición de carácter en el TXT aprobado, no un número de palabra.
Las fronteras deben respetar palabras. Sin esos metadatos, el acto queda `null` y
se reporta pendiente para Visual. No se inventan actos ni se locutan sus etiquetas.
Repetir con las mismas opciones conserva los archivos; otras fronteras se rechazan.

Demostración local, únicamente en un proyecto simulado:

```sh
uv run produccion audio preflight --ruta "$DEMO_ROOT/video" --sintetizador simulado
uv run produccion audio generar --ruta "$DEMO_ROOT/video" --sintetizador simulado
uv run produccion proyecto verificar --ruta "$DEMO_ROOT/video"
```

La simulación escribe pequeños MP3 silenciosos identificados como prueba en el
manifiesto y la terminal. No representan narración ni pueden mezclarse con un
proyecto producido con servicios reales.

Para ElevenLabs, configurar `ELEVENLABS_API_KEY` y `ELEVENLABS_VOICE_ID` en
`.env`, y `ELEVENLABS_MODEL_ID` en `.env_modelos`. Para reproducir el modelo del
script original, seleccionar `eleven_multilingual_v2`. Se conservan formato `mp3_44100_192`,
estabilidad 0.30, similitud 0.75, estilo 0.04, speaker boost y velocidad 1.0,
mediante el método [convert de ElevenLabs](https://elevenlabs.io/docs/api-reference/text-to-speech/convert).

```sh
uv run produccion audio preflight --ruta /ruta/absoluta/video --sintetizador elevenlabs
uv run produccion audio generar --ruta /ruta/absoluta/video --sintetizador elevenlabs --por "Tu nombre"
uv run produccion audio unir --ruta /ruta/absoluta/video
```

`preflight` prepara un manifiesto local sin llamar al proveedor. Muestra voz,
modelo, configuración, cortes, caracteres y archivos pendientes. Sin configuración
deja `READY_FOR_SYNTHESIS`. `generar` muestra el lote y pide confirmación de consumo;
la aprobación queda ligada a ese lote y a sus intentos. Reanudar pendientes todavía
no intentados conserva su autorización. Cambiar texto o voz después de autorizar
se rechaza; no se sustituyen audios producidos con otra configuración.

Cada respuesta completa se guarda temporalmente antes de publicar
`04_audio/corte_NNN.mp3`; solo entonces queda registrada como terminada. En un
guion corregido posterior, ambos nombres llevan el prefijo `vNNN_` del guion.
Los manifiestos versionados `10_manifiestos/audio_vNNNNNN.json` conservan entradas,
configuración, autorizaciones, hashes y estados. `active_audio_id` en `project.json`
señala la versión vigente. Recibir el archivo no valida pronunciación ni calidad;
el adaptador no procesa MP3 y deja `duration_seconds=null` si no recibe duración.

Repetir `audio generar` recupera respuestas guardadas y conserva los audios
terminados. Una llamada interrumpida sin respuesta verificable queda como
`UNKNOWN_EXTERNAL_RESULT`: no se vuelve a llamar automáticamente. Tras revisar
ese corte, usar, por ejemplo, `--reintentar-corte corte_002`; la nueva llamada real
requiere confirmación específica y conserva el intento anterior. Puede repetirse
la opción para varios cortes. No hay reintentos HTTP automáticos.

`audio unir` requiere todos los cortes completos y usa el FFmpeg incluido en
`.venv` por `imageio-ffmpeg`. Crea `04_audio/narracion_completa_vNNN.mp3` mediante
`stream copy`: no recodifica, no llama a ElevenLabs y conserva todos los MP3 por
corte. Registra fuentes, hashes, duración y versión de FFmpeg; repetirlo es
idempotente y una publicación interrumpida puede recuperarse sin volver a unir.
Los IDs de entrada corresponden siempre a la versión activa del guion. Si ya
existe una unión incompatible bajo ese número, conserva el antecedente y crea
`narracion_completa_vNNN_rNNN.mp3` sin sobrescribirlo.
Después de escucharla, `audio aprobar-union --ruta RUTA --confirmar` conserva la
decisión humana, el manifiesto activo y el SHA-256 exacto en `10_manifiestos/`.
No modifica el MP3 ni crea un checkpoint editorial.

Si hay un journal pendiente, ejecutar primero `produccion proyecto recuperar
--ruta RUTA`. Un archivo ausente, modificado o un destino ocupado impide sobrescribir
o consumir de nuevo automáticamente. Audio terminado conserva `PRODUCTION`;
Visual tiene sus comandos explícitos y la entrega final corresponde al Hito 8.

La distribución del código está en [Departamento de Audio](arquitectura/departamento_audio.md).

### Prueba real pequeña del adaptador

Para comprobar ElevenLabs sin importar un video, usar un TXT de hasta 500 caracteres
y una carpeta de salida vacía elegida expresamente. Desde la raíz del sistema:

```sh
uv run python herramientas/audio/probar_adaptador.py \
  --entrada /ruta/absoluta/corte.txt --salida /ruta/absoluta/prueba_audio \
  --por "Tu nombre" --interrumpir-tras-respuesta
```

La herramienta carga `.env` y `.env_modelos`, presenta un lote de un solo corte y
pide confirmación. Usa `ElevenLabsSynthesizer` y guarda autorización, intento y
respuesta con `AudioAttempts`. La opción de interrupción termina después de
conservar la respuesta y antes de publicar el MP3. Repetir el mismo comando sin
esa opción recupera `04_audio/corte_001.mp3` sin llamar de nuevo al proveedor;
una tercera ejecución verifica y conserva el resultado. El TXT original mantiene
su nombre y contenido; el manifiesto registra la correspondencia con corte_001.

Es una prueba técnica, sin `project.json` ni aprobaciones editoriales. Su
manifiesto vive en `10_manifiestos/prueba_adaptador.json`. Un intento iniciado
sin respuesta comprobable bloquea nuevas llamadas: revisar el incidente antes
de decidir sobre un nuevo consumo. La herramienta no ofrece reintento automático.
Las pruebas predeterminadas de pytest nunca invocan esta llamada real.

## Plan visual y recursos — Hito 6

Después de aprobar el guion y crear cortes, sobre un proyecto de prueba:

```sh
uv run produccion visual planificar --ruta /ruta/absoluta/video --ejecutor simulado
uv run produccion visual preparar --ruta /ruta/absoluta/video
uv run produccion visual estado --ruta /ruta/absoluta/video
uv run produccion proyecto verificar --ruta /ruta/absoluta/video
```

Para planificar con el modelo configurado, usar `--ejecutor openai` en un proyecto
real. Consume la API para diseñar el plan, no para producir imágenes. Los modos
no se mezclan en un mismo proyecto. No hay consumo en `preparar` ni `estado`.

El plan canónico JSON y su CSV de lectura viven en `05_plan_visual/`. Un recurso
puede cubrir varios cortes, pero ningún corte puede quedar descubierto. Las
fuentes deben proceder del brief aprobado. La aceptación del coordinador valida
el contrato, no equivale a una nueva aprobación humana ni a imágenes terminadas.

`visual preparar` guarda prompts narrativos, especificaciones de render, fuentes y pendientes en un manifiesto versionado
bajo `10_manifiestos/`. Para consultarlo, buscar `active_visual_assets_id` en
`proyecto estado --json`. `06_visuales/` permanece vacío hasta aportar archivos;
el generador de imágenes todavía no está conectado. El modelo de planificación
y el modelo de imágenes se eligen por separado en `.env_modelos`.

Los explicativos de barras pueden producirse localmente desde un JSON literal con
`visual renderizar-barras --especificacion ARCHIVO --salida PNG`. Las capturas de
fuentes reales pueden encuadrarse con `visual componer-evidencia --fuente CAPTURA
--especificacion ARCHIVO --salida PNG`. Estos comandos usan Matplotlib/Pillow desde
`.venv`, no llaman modelos y rechazan sobrescribir un archivo existente. La captura
documental debe obtenerse primero de la URL declarada; el compositor no crea evidencia.
Una especificación puede usar `crop_box` para un recorte o `crop_boxes` para hasta
tres recortes exactos del mismo documento. Para convertir una página de un PDF real:

```sh
uv run produccion visual renderizar-pagina-pdf --fuente /ruta/documento.pdf \
  --pagina 11 --salida /ruta/pagina_11.png
```

El número de página comienza en uno. El renderer usa `pypdfium2` dentro de `.venv`;
no transcribe, reescribe ni genera el contenido documental.

Para registrar una imagen existente, colocarla bajo `06_visuales/` con el nombre
exacto del plan, calcular su SHA-256 (por ejemplo con `shasum -a 256`) y preparar
un recibo JSON como este, sustituyendo el hash por los 64 caracteres reales:

```json
{
  "visual_id": "visual_001",
  "sha256": "SHA256_DEL_ARCHIVO_REVISADO",
  "origin_kind": "rendered",
  "origin": "Composición explicativa determinística",
  "renderer": "nombre-y-version-del-renderer",
  "registered_by": "Nombre de quien registra",
  "simulated": false
}
```

```sh
uv run produccion visual registrar --ruta /ruta/absoluta/video --recibo /ruta/absoluta/recibo.json
```

En proyectos simulados el recibo debe declarar `simulated: true`. Para imágenes
generadas, `origin_kind: generated` exige `prompt` y `model` realmente utilizados;
para material real, `origin_kind: real` exige `source_url`. La evidencia no admite
recreaciones generadas y su URL debe coincidir con el plan. No poner credenciales
en el recibo. El registro no copia archivos externos, no reemplaza anteriores y
no certifica calidad o fidelidad: el archivo continúa pendiente para Control y
Entrega hasta registrar una revisión independiente.

Después de comparar visual, plan y fuente original, guardar una revisión como:

```json
{
  "visual_id": "visual_001",
  "asset_sha256": "SHA256_DEL_MISMO_ARCHIVO",
  "verdict": "APROBADO",
  "checks": {
    "plan_alignment": "pass",
    "legibility": "pass",
    "source_fidelity": "pass",
    "context_preserved": "pass",
    "no_synthetic_evidence": "pass",
    "no_generated_text_or_data": "not_applicable",
    "no_fake_interface_or_document": "not_applicable",
    "restrained_documentary_style": "not_applicable",
    "deterministic_composition": "not_applicable"
  },
  "source_url": "https://fuente-exacta.example/documento",
  "source_locator": "Página o sección exacta",
  "verified_fact": "Dato literal del plan",
  "notes": "Comparación realizada contra el original",
  "reviewed_by": "Nombre del revisor",
  "reviewer_role": "coordinador_visual"
}
```

```sh
uv run produccion visual verificar --ruta /ruta/absoluta/video --revision /ruta/absoluta/revision.json
```

Los campos de fuente y dato son obligatorios al aprobar evidencia o cifras. Para
una escena sin datos, `source_fidelity` y `context_preserved` pueden usar
`not_applicable`. Un rechazo exige al menos un `fail`; conserva el diagnóstico y
permite aportar un archivo corregido. El productor no puede verificarse solo.

Repetir los comandos conserva trabajo registrado. Si cambia el archivo, su hash
o su procedencia, el motor se detiene; no adopta cambios silenciosamente. Conservar
el JSON y CSV originales; las copias editadas del CSV todavía no se pueden importar.
Más detalles en [Departamento Visual](arquitectura/departamento_visual.md).

## Conductor, música y YouTube — Hito 7

En operación aislada o supervisada, con guion aprobado y cortes existentes, cada
especialista puede ejecutarse por separado:

```sh
uv run produccion humano generar --ruta /ruta/absoluta/video --ejecutor simulado
uv run produccion musica generar --ruta /ruta/absoluta/video --ejecutor simulado
uv run produccion youtube empaque --ruta /ruta/absoluta/video --ejecutor simulado
uv run produccion youtube metadatos --ruta /ruta/absoluta/video --ejecutor simulado
uv run produccion proyecto verificar --ruta /ruta/absoluta/video
```

Para un proyecto real, sustituir `simulado` por `openai`; cada comando usa su
modelo de `.env_modelos` y puede consumir la API. Ninguno llama a GeminiFlow,
descarga música o se conecta con YouTube. La pareja principal de empaque alimenta
los metadatos como propuesta, no como selección humana.

La vista `08_conductor/segmentos_v001.md` contiene, por segmento, el texto exacto
hablado y la dirección visual. Ese texto se puede entregar a GeminiFlow junto con
la dirección, pero el motor registra cada MP4 como pendiente. Intro y outro no son
cortes; `camara_NNN` sí señala los cortes relacionados.

La guía musical delimita escenas narrativas, cubre cada corte exactamente una vez
y deja una tabla vacía y un MP3 pendiente por escena. En la ruta aislada, Empaque
deja la miniatura pendiente. En `comercial_automatico`, el corredor genera el
fondo, compone el copy localmente y solicita revisión Gemini del PNG. Metadatos no
incluye capítulos hasta que existan tiempos reales después de editar. Nada se
presenta como publicado.

Empaque limita cada título a 60 caracteres, el texto de miniatura a cuatro
palabras y la composición a tres elementos declarados. Cuando cambian sus entradas
o instrucciones, genera una versión nueva (`empaque_v002`, etc.) sin sobrescribir
las anteriores ni crear la imagen pendiente.

Una corrección humana del texto principal también se versiona sin volver a llamar
al modelo ni sobrescribir la propuesta vigente. El comando crea el siguiente
`empaque_vNNN` y su nueva ruta de miniatura pendiente:

```sh
uv run produccion youtube revisar-texto-miniatura --ruta /ruta/absoluta/video --texto 'TEXTO EXACTO'
```

Después se produce y registra el PNG de esa versión con su recibo y hash. Estos
comandos manuales no son necesarios durante el corredor comercial automático.

Para recibir uno de esos archivos, colocarlo exactamente en la ruta pendiente de
`project.json`, calcular su SHA-256 y crear un recibo, por ejemplo:

```json
{
  "artifact_id": "video_intro_001",
  "sha256": "SHA256_DEL_ARCHIVO_REVISADO",
  "origin": "Video generado en GeminiFlow con el texto aprobado",
  "registered_by": "Nombre de quien registra"
}
```

Después usar el comando del departamento correspondiente:

```sh
uv run produccion humano registrar --ruta /ruta/absoluta/video --recibo /ruta/recibo.json
uv run produccion musica registrar --ruta /ruta/absoluta/video --recibo /ruta/recibo.json
uv run produccion youtube registrar-miniatura --ruta /ruta/absoluta/video --recibo /ruta/recibo.json
uv run produccion youtube aprobar-miniatura --ruta /ruta/absoluta/video --confirmar
```

En modo supervisado, la aprobación conserva una revisión humana ligada a versión
y hash; no añade un tercer checkpoint editorial ni modifica el PNG. En modo
comercial la revisión Gemini vigente sustituye este paso operativo y no crea una
aprobación humana.

El recibo de una pista también exige `source_url` y `attribution`; escribir
“No requerida según la ficha” es válido cuando refleje la licencia revisada.
No incluir claves en recibos. Registrar significa archivo recibido con procedencia,
no calidad ni derechos verificados. Consultar
[Contenido Humano, Música y YouTube](arquitectura/hito7_contenidos.md).

## Control y Entrega

Cuando existan las salidas canónicas de Audio, Visual, Contenido Humano, Música y
YouTube, ejecutar:

```sh
uv run produccion control validar --ruta /ruta/absoluta/video
uv run produccion entrega preparar --ruta /ruta/absoluta/video
```

En modo supervisado, Control exige los dos checkpoints. En modo comercial exige
solo la aprobación del brief y la promoción técnica del guion. En ambos comprueba
manifiestos y coherencia entre cortes, audio, cobertura visual y guía musical;
todo archivo producido o aprobado debe existir y conservar su SHA-256. En
`comercial_automatico`, audio, visuales y miniatura pendientes sí bloquean. Solo
los MP4 del conductor y las pistas musicales pueden aparecer como
`pending_human` sin impedir la entrega.

Entrega copia únicamente las versiones vigentes a `READY_FOR_EDIT/`, conserva sus
rutas relativas, genera `inventario.json` e `INSTRUCCIONES_IMOVIE.md` y cambia la
etapa a `READY_FOR_EDIT`. Construye primero `.READY_FOR_EDIT.<HASH>.tmp` y publica
por renombrado. Una repetición verifica y reutiliza el paquete idéntico. Si el
destino o el temporal contienen datos divergentes, el motor no los borra ni los
sobrescribe. Ver [Control y Entrega](arquitectura/control_entrega.md).

La secuencia de inicio, reanudación, recuperación y mantenimiento está reunida en
[Operación y mantenimiento](arquitectura/operacion.md).

Cada video tendrá una ruta elegida por el usuario. El ambiente y el código viven
en este repositorio. El usuario selecciona música, edita en iMovie y publica.

Consultar [index.md](index.md), [AGENTS.md](AGENTS.md), el
[ExecPlan del motor](.agent/execplans/motor_produccion.md) y el
[ExecPlan comercial](.agent/execplans/automatizacion_comercial.md) para contratos,
evidencia y cierre.

La configuración del paquete sigue la [documentación de uv](https://docs.astral.sh/uv/concepts/projects/config/).
