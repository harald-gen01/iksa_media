# Hitos B–C — Enrutamiento y autonomía editorial

La selección por rol vive en `.env_modelos`: `PROVIDER_<ROL>` y `MODEL_<ROL>`.
Si no existe ninguno de los dos, continúa funcionando `OPENAI_MODEL_<ROL>`.
Una pareja neutral incompleta o un proveedor desconocido bloquean la carga;
las variables del proceso, incluso vacías, tienen prioridad. Las credenciales
permanecen en `.env`; Gemini usa `GEMINI_API_KEY` explícitamente.

`--ejecutor configurado` resuelve cada rol usando `ProviderRouter`. En su primera
acción fija, mediante una transacción, un perfil con todos los roles integrados.
El resultado y la tarea conservan el proveedor efectivo, nunca `configured`.
La configuración comercial exige Writer OpenAI y Validator/Claim Auditor Gemini.
Production Reviewer también queda fijado a Gemini; los demás autores LLM usan
OpenAI y Audio Producer usa ElevenLabs. El perfil conserva además el modelo de
OpenAI Images. El modo comercial real requiere una política de consumo registrada
y el corredor continúa hasta `READY_FOR_EDIT`. B permite probar el enrutamiento
en proyectos supervisados y con transportes interceptados.

`GeminiExecutor` integra exclusivamente Validator, Claim Auditor y Production
Reviewer. Usa
`google-genai 2.22.0`, `generateContent` v1beta, JSON Schema y validación Pydantic.
Timeout: 60 segundos para Validator y Production Reviewer, y 300 para Claim
Auditor. Se realiza un solo intento HTTP; el SDK recibe
`HttpRetryOptions(attempts=1)`. Los fallos conservan códigos cerrados
(`gemini_timeout`, `gemini_http_NNN`, `gemini_invalid_result`), sin cuerpos
remotos, prompts o claves. La respuesta completa no se guarda.

La vista enviada al revisor contiene el perfil editorial y el contenido de los
artefactos; elimina del sobre proveedor, modelo y demás metadatos de autoría.
La solicitud original con sus hashes permanece en el motor para validar el
resultado contra la revisión exacta que lo originó.

Claim Auditor prepara snapshots locales PDF/HTML del brief aprobado y recibe
Markdown por página e imágenes seleccionadas para PDF, o texto estático de HTML.
El origen manual se advierte expresamente al auditor. No habilita
Google Search ni URL Context. Originales y derivados se ligan por hashes al
proyecto, brief, solicitud y auditoría. `RESPALDADA` exige evidencia íntegra,
además de extractos, IDs, cifras y URLs. Las auditorías históricas conservan su
interpretación de URL Context. Detalles en [evidencia documental](evidencia_documental.md).

Los modelos Gemini configurados deben admitir salida estructurada y, para Claim
Auditor y Production Reviewer, las imágenes requeridas por sus entradas. G validó
la compatibilidad remota y el recorrido comercial real.

## Perfil persistente y revisión

`execution_profile_id` referencia `10_manifiestos/perfil_ejecucion_vNNN.json`.
Contiene proyecto, versión, modo real/simulado, proveedor/modelo/hash de
instrucciones por rol, modelo de imágenes y política de transporte
`gemini-generate-content-v1`. Production Reviewer aparece como rol Gemini solo en
el perfil comercial. Las revisiones añaden perfil anterior, autor y motivo. Cada
archivo es inmutable. La ausencia de campos nuevos en manifiestos anteriores
conserva su serialización.

Comandos desde la raíz del sistema:

```sh
uv run produccion perfil-ejecucion estado --ruta RUTA
uv run produccion perfil-ejecucion fijar --ruta RUTA
uv run produccion perfil-ejecucion fijar --ruta RUTA --simulado
uv run produccion perfil-ejecucion revisar --ruta RUTA --por AUTOR --motivo MOTIVO
uv run produccion perfil-ejecucion revisar --ruta RUTA --por AUTOR --motivo MOTIVO --confirmar
```

`revisar` muestra roles afectados y etapa resultante antes de publicar. Invalida
punteros dependientes, conservando archivos, tareas, aprobaciones y contadores.
Una revisión de un rol aún no ejecutado no invalida contenido. Cambios editoriales
reabren la etapa correspondiente; agotar tres rondas exige un brief nuevo.
Cambiar una promoción comercial ya publicada o la configuración de recursos
físicos producidos vuelve a Research para obtener una nueva versión de guion y
evitar sobrescribir sus archivos. La edición/publicación humana ya iniciada no
admite reabrir entregables mediante este comando.

Los perfiles se verifican al guardar y consumir. La adopción de un proyecto
heredado exige correspondencia con sus tareas existentes; nunca cambia su modo
real/simulado. Los comandos antiguos OpenAI siguen disponibles. Gemini necesita
perfil fijado o el router configurado. Control comprueba e inventaría el perfil.

Las llamadas de texto a OpenAI, del motor y de las ramas, usan la caché en modo
explícito (`prompt_cache_options`, 30 minutos). Las instrucciones del agente viajan
como primer mensaje del desarrollador con el único punto de guardado; los datos del
video van después y no se guardan. Así no se paga el recargo de escribir en caché
datos que nunca se repiten, y las instrucciones se reusan entre llamadas del mismo
agente.

## Autonomía editorial (C)

OpenAI y Gemini reciben la misma vista tipada sin metadatos de autoría. El esquema
de Validator restringe los veredictos por ronda; no existe una cuarta pasada.
Un rechazo factual envía ambos diagnósticos al Writer si quedan rondas; agotadas
las tres, vuelve a Research; el brief nuevo recibe su autorización técnica.
La cobertura numérica se comprueba por posiciones literales: `312` no cubre `12`,
ni una aparición auditada cubre otra omitida. `FUENTE_INACCESIBLE` exige evidencia
de fallo de recuperación para alguna URL de esa afirmación.

Production Reviewer queda fuera del ciclo Writer → Validator: recibe cada texto
o los bytes exactos de cada imagen junto con su contexto, emite únicamente
`APROBADO` o `CORREGIR` y devuelve el diagnóstico al autor o productor original.
Gemini no redacta el reemplazo, no genera visuales y no cambia el estado por su
cuenta; el coordinador registra el veredicto ligado al hash revisado.

La promoción `editorial-commercial-v2` comprueba autor OpenAI, revisores Gemini,
perfil vigente e histórico, modelos, instrucciones, ciclo, ronda y recuperación
de fuentes. Conserva el perfil por ID y hash. No constituye permiso de consumo.
Las promociones simuladas anteriores mantienen su formato v1.

Una edición del TXT comercial promovido bloquea el avance. Incorporarla mediante
el comando existente de enmienda conserva una versión humana, restaura el TXT
anterior, invalida derivados y repite Claim Auditor sin consumir otra ronda de
Validator. La promoción nueva conserva la cadena hasta el Writer original y el
diagnóstico correspondiente; no inventa una aprobación humana del guion.

Las pruebas C–D usan proveedores locales o transporte interceptado y ahora
registran una política explícita sin sustituir la compuerta económica. El producto
rechaza llamadas comerciales sin cuota y conserva recibos recuperables.
Ver [consumo automático](consumo_automatico.md).

Referencias oficiales consultadas para la interfaz implementada:

- https://googleapis.github.io/python-genai/
- https://ai.google.dev/gemini-api/docs/image-understanding
- https://ai.google.dev/gemini-api/docs/generate-content/structured-output
