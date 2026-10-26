# Departamento de Audio — Hito 5 y producción comercial

El orquestador general delega el corte a `ScriptCutter` y la síntesis a
`AudioProducer`. En `comercial_automatico`, `ProductionAudio` coordina además
consumo, control técnico y unión de la narración. Script Cutter y Audio Producer
son especialistas locales determinísticos; ninguno requiere un LLM. Los demás
módulos son herramientas de apoyo y no agregan agentes al catálogo.

Las rutas de código siguientes son relativas a `src/produccion/`:

| Módulo | Responsabilidad |
|---|---|
| `orchestration/audio.py` | Conectar especialistas, verificar entregas y reportar el estado departamental |
| `orchestration/production_audio.py` | Elegir la siguiente acción automática: preparar, sintetizar, verificar o unir |
| `agents/script_cutter.py` | Elegir fronteras conservando exactamente el texto; un corte no reúne dos oraciones con cifras |
| `agents/audio_producer.py` | Producir exclusivamente los cortes autorizados y recuperar respuestas recibidas |
| `integrations/elevenlabs.py` | Pedir síntesis con la lógica del script original; proveer un transporte simulado |
| `integrations/ffmpeg.py` | Unir y medir MP3 con el binario incluido en `.venv` |
| `integrations/audio_quality.py` | Decodificar y medir parámetros, duración, silencios y relación texto/tiempo |
| `orchestration/audio_inputs.py` | Resolver guion aprobado, cortes y configuración vigente |
| `orchestration/audio_consumption.py` | Describir el lote y aplicar autorización supervisada o política comercial |
| `orchestration/audio_budget.py` | Reservar y conciliar caracteres de ElevenLabs por corte |
| `orchestration/audio_quality.py` | Registrar el informe técnico y limitar regeneraciones fallidas |
| `orchestration/audio_join.py` | Crear la narración continua recuperable sin recodificar |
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

`project.json` referencia los manifiestos vigentes mediante `active_cuts_id`,
`active_audio_id` y `active_audio_quality_id`. Cada snapshot de audio registra
todos los cortes, su texto, configuración, autorización, hash y estado. El texto
no vuelve a solicitarse al usuario y no se usa una ruta independiente de TXT para
el motor.

La clave de un trabajo depende del proyecto, del manifiesto de cortes, de la voz
y sus ajustes y del hash de las instrucciones de Audio Producer. No equivale a
una garantía de deduplicación de ElevenLabs. El registro local impide reintentar
automáticamente una llamada de resultado desconocido.

Cada llamada manda el idioma de la voz (`language_code`, `es` por defecto) y pide
pasar siempre las cifras a palabras (`apply_text_normalization="on"`): en
automático, ElevenLabs a veces leía «104 mil» como «cientos cuatro mil». La voz del
conductor y la de las ramas mandan lo mismo con el idioma de su perfil.

Antes de cada llamada real, el corredor reserva en la política el número exacto
de caracteres del corte y registra el estado `UNKNOWN_EXTERNAL_RESULT`. Al recibir
por completo una respuesta no vacía, conserva la respuesta, escribe el MP3, calcula
su hash y lo publica como `complete`. Si falla el registro final, el intento permite
recuperar el archivo sin consumir otra vez. Se conservan snapshots e intentos
numerados para auditar el proceso.

En modo supervisado, una autorización corresponde a la configuración y números de
intento mostrados y conserva actor y fecha. En comercial, la política canónica
autoriza el lote dentro de su techo acumulado; no se añade una aprobación humana.
Un resultado incierto requiere conciliación explícita antes de otro intento. Una
respuesta ya recibida puede recuperarse sin otra llamada, siempre que coincidan
los identificadores y ajustes de voz del lote.

## Calidad, cortes y unión

El adaptador solicita `mp3_44100_192`, mantiene los ajustes de voz fijados, usa un
timeout de 180 segundos y desactiva reintentos automáticos del SDK. Después de
completar el lote, FFmpeg decodifica cada archivo y comprueba parámetros, duración,
silencio y relación entre palabras y tiempo. Rechaza duración nula o de 300
segundos, más de 45 % de silencio, tres segundos continuos de silencio y velocidad
fuera de 0.8–5 palabras por segundo. Son controles técnicos; no evalúan
pronunciación ni fidelidad semántica mediante reconocimiento de voz.

Un fallo técnico cierto marca únicamente ese corte como `rejected` y permite su
regeneración versionada dentro de la cuota. Tres fallos técnicos del mismo corte
bloquean con `AUDIO_QUALITY_LIMIT`; nunca se aprueba automáticamente un archivo
defectuoso. En simulación se conserva la comprobación de decodificación y formato,
pero se omiten las heurísticas de silencio y velocidad.

Después del informe aprobatorio, el corredor comercial crea automáticamente una
narración continua versionada mediante FFmpeg `stream copy`. No altera ni sustituye
los cortes y registra IDs, hashes, duración y versión de FFmpeg. Solo usa audios
del guion vigente; una unión anterior incompatible se conserva y la corrección
recibe un sufijo. `audio aprobar-union --confirmar` puede registrar una escucha
humana contra el hash exacto, pero es opcional y no bloquea `READY_FOR_EDIT`.

Script Cutter es determinista. Busca fronteras de oración y párrafo, sin analizar
el significado narrativo. Los actos pueden proporcionarse como metadatos; cuando
no existen, el manifiesto lo declara y Visual Producer los infiere después como
metadata del plan visual. Esa inferencia no cambia cortes, texto ni audio. El
contrato admite de 1 a 999 cortes; su cantidad depende del guion y de sus fronteras,
no de una cifra fija. La referencia de 47–48 palabras favorece la locución, pero
la historia manda. Los cortes y lotes fijados no admiten cambios silenciosos de
texto, fronteras o voz.

Las pruebas automatizadas usan un servicio falso y HTTP interceptado. La aceptación
técnica inicial comprobó una llamada real, persistencia previa a una interrupción y
recuperación sin red. El piloto comercial posterior produjo y verificó 34 cortes
porque ese guion concreto generó 34, y los unió en una narración de 583.883175
segundos. Ese resultado demuestra el recorrido real; no establece un límite de
cortes. Evidencia en el ExecPlan activo.

`herramientas/audio/probar_adaptador.py` permite repetir ese protocolo técnico con
un TXT de hasta 500 caracteres, salida explícita y confirmación de consumo.
No crea un proyecto editorial. La configuración viene de `.env` y `.env_modelos`;
el diagnóstico conserva manifiesto e intentos sin claves. Un resultado incierto
no permite reintentos automáticos. La operación se documenta en `README.md`.
