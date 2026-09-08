# Implementación del Departamento de Audio

El orquestador general (`orchestration/engine.py`) llama al orquestador de Audio.
Este delega el corte a `ScriptCutter` y la síntesis a `AudioProducer`. Los demás
módulos son herramientas de apoyo; no agregan agentes al catálogo.

Las rutas de código siguientes son relativas a `src/produccion/`:

| Módulo | Responsabilidad |
|---|---|
| `orchestration/audio.py` | Conectar especialistas, verificar entregas y reportar el estado departamental |
| `agents/script_cutter.py` | Elegir fronteras conservando exactamente el texto |
| `agents/audio_producer.py` | Producir exclusivamente los cortes autorizados y recuperar respuestas recibidas |
| `integrations/elevenlabs.py` | Pedir síntesis con la lógica del script original; proveer un transporte simulado |
| `integrations/ffmpeg.py` | Unir y medir MP3 con el binario incluido en `.venv` |
| `orchestration/audio_inputs.py` | Resolver guion aprobado, cortes y configuración vigente |
| `orchestration/audio_consumption.py` | Describir el lote y registrar la autorización humana de intentos concretos |
| `storage/cut_store.py` | Persistir juntos cortes y manifiesto mediante ProjectStore |
| `storage/audio_store.py` | Registrar versiones de resultados y pendientes |
| `storage/audio_attempts.py` | Guardar temporalmente respuestas y publicar los MP3 sin repetir llamadas |
| `storage/production_files.py` | Incorporar textos a la transacción de archivos existente |
| `domain/cuts.py` | Validar integridad, secuencia y metadatos de cortes |
| `domain/audio.py` | Contratos de voz, lote, resultados y aprobaciones |
| `domain/audio_preflight.py` | Contrato del resumen de consumo |
| `domain/audio_join.py` | Contrato del derivado continuo y sus fuentes |
| `domain/fingerprints.py` | Calcular hashes reproducibles de contenido y configuración |
| `cut_cli.py` / `audio_cli.py` | Recibir opciones y presentar resultados y confirmaciones |

Todos los archivos nuevos de código y pruebas del Hito 5 tienen como máximo
150 líneas físicas. Se cuentan también comentarios y líneas vacías. El límite
y su alcance están documentados en `AGENTS.md`; no se comprime código para cumplirlo.

## Estado y recuperación

`project.json` referencia los manifiestos vigentes mediante `active_cuts_id` y
`active_audio_id`. Cada snapshot de audio registra todos los cortes, su texto,
configuración, autorización, hash y estado. El texto no vuelve a solicitarse al
usuario y no se usa una ruta independiente de TXT para el motor.

La clave de un trabajo depende del proyecto, del manifiesto de cortes, de la voz
y sus ajustes y del hash de las instrucciones de Audio Producer. No equivale a
una garantía de deduplicación de ElevenLabs. El registro local impide reintentar
automáticamente una llamada de resultado desconocido.

Antes de la llamada se registra el intento como `UNKNOWN_EXTERNAL_RESULT`. Al
recibir por completo una respuesta no vacía, se escribe un MP3 temporal y su hash.
Se publica por renombrado y se registra como `complete`. Si falla ese último
registro, el intento permite recuperar el archivo sin consumir otra vez.
Se conservan snapshots anteriores e intentos numerados para auditar el proceso.

Una autorización corresponde a la configuración y los números de intento
mostrados. Conserva actor y fecha. Sobrevive a una interrupción para los cortes
no intentados; repetir un intento incierto requiere una decisión específica.
Una respuesta ya recibida puede recuperarse sin clave de API, siempre que se
conserven los identificadores y ajustes de voz del lote.

## Límites de esta entrega

El adaptador conserva el formato MP3 y los ajustes del script histórico. Verifica
que el flujo de respuesta termine y no esté vacío. No decodifica audio, mide su
duración ni evalúa pronunciación: `complete` significa archivo recibido, no calidad
aprobada. La duración real permanece `null` si el proveedor no la devuelve.

Después de completar el lote, `audio unir` puede crear una narración continua
versionada mediante FFmpeg `stream copy`. No altera ni sustituye los cortes y
registra sus IDs, hashes y duración medida. Sólo usa los audios asociados al guion
vigente; una unión anterior incompatible se conserva y la corrección recibe un
sufijo de revisión. La escucha y aprobación siguen siendo humanas.
`audio aprobar-union --confirmar` registra esa escucha de forma idempotente contra
el hash exacto; cualquier unión distinta requiere su propia revisión.

Script Cutter es determinista. Busca fronteras de oración y párrafo, sin analizar
el significado narrativo. Los actos pueden proporcionarse como metadatos; cuando
no existen, quedan explícitamente pendientes para Visual. Los cortes fijados y
los lotes autorizados no admiten cambios silenciosos de texto, fronteras o voz.
Un futuro flujo de regeneración versionada requerirá su propio alcance.

Las pruebas automatizadas usan un servicio falso y HTTP interceptado, sin conexión
remota. La aceptación técnica del Hito 5 se completó el 2026-09-06 con una llamada
real de 101 caracteres mediante ElevenLabsSynthesizer. AudioAttempts conservó la
respuesta antes de una interrupción controlada y otro proceso sin red recuperó
el MP3; repetir conservó los mismos bytes. El flujo completo del coordinador y
el journal se validaron localmente. El usuario también escuchó y aprobó el MP3
del adaptador nuevo. Evidencia en el ExecPlan activo.

`herramientas/audio/probar_adaptador.py` permite repetir ese protocolo técnico con
un TXT de hasta 500 caracteres, salida explícita y confirmación de consumo.
No crea un proyecto editorial. La configuración viene de `.env` y `.env_modelos`;
el diagnóstico conserva manifiesto e intentos sin claves. Un resultado incierto
no permite reintentos automáticos. La operación se documenta en `README.md`.
