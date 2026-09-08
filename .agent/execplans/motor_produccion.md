# Construir el motor local de producción multiagente

Estado: **COMPLETADO** — Hitos 1–9 aceptados el 2026-09-07.

Este ExecPlan es un documento vivo. Debe mantenerse de acuerdo con [`.agent/PLANS.md`](../PLANS.md) durante toda la implementación.

## Purpose / Big Picture

El objetivo es convertir los contratos documentados del sistema de producción en una aplicación local capaz de llevar un video desde una idea hasta un paquete `READY_FOR_EDIT`. El usuario elegirá una ruta absoluta para cada video; el sistema creará ahí sus carpetas, guardará el estado en `project.json`, ejecutará un agente especializado por función, se detendrá en los dos checkpoints humanos y podrá continuar después de una interrupción sin repetir trabajo aprobado.

La primera versión se usa desde una interfaz de línea de comandos. Una demostración completa debe permitir crear un proyecto en una carpeta temporal, avanzar con ejecutores simulados hasta la aprobación del Research Brief, registrar esa aprobación, recorrer el ciclo editorial, autorizar producción y producir un inventario validado. Con credenciales reales configuradas, los mismos contratos deben invocar los agentes y ElevenLabs. La edición en iMovie, la selección de música y la publicación en YouTube permanecen en manos del usuario.

## Progress

- [x] 2026-09-07 — Hito 9 y ExecPlan cerrados. `requirements.txt` fue regenerado
  con `uv export --locked`, sin desarrollo, hashes ni proyecto local. Un proceso
  nuevo abrió el piloto en `READY_FOR_EDIT` revisión 284, explicó sus tres grupos
  de trabajo humano y devolvió `[]` como acciones automáticas. `uv sync --locked
  --offline`, Doctor, Ruff, 244 pruebas, integridad, ausencia de credenciales y
  repetición byte-estable del paquete aprobaron. Evidencia resumida en
  `piloto_real_hito9/CIERRE_HITO9.md`.
- [x] 2026-09-07 — Auditoría final de tamaño: la única prueba creada después del
  Hito 5 que excedía el límite era `tests/test_visual_assets.py` con 156 líneas.
  Las barreras de evidencia se separaron por responsabilidad en
  `tests/test_visual_evidence_guards.py`; ambos archivos quedaron en 134 y 37
  líneas. Los archivos largos restantes son anteriores a la regla y conservan el
  alcance separado establecido en `AGENTS.md`.

- [x] 2026-09-07 — Handoff real publicado atómicamente en
  `piloto_real_hito9/video/READY_FOR_EDIT`: 130 archivos vigentes, inventario y
  guía de iMovie, con 10 pendientes humanos no bloqueantes. El proyecto avanzó a
  `READY_FOR_EDIT` en revisión 283; la repetición verificó el paquete byte a byte y
  normalizó el resumen de pendientes en revisión 284 sin volver a copiarlo. Ruff,
  244 pruebas y la verificación del proyecto pasan.

- [x] 2026-09-07 — El usuario escuchó y validó la unión corregida
  `narracion_completa_v008_r002.mp3`. La revisión auditiva quedó persistida contra
  el manifiesto activo y SHA-256 en revisión 281; Control se repitió y produjo
  `control_r000281` con veredicto `READY_FOR_EDIT`, 0 fallas y 10 pendientes
  humanos no bloqueantes.

- [x] 2026-09-07 — Production Validator endurecido tras detectar que el primer
  diagnóstico verde arrastraba recursos históricos. Control ahora selecciona sólo
  recursos enlazados a manifiestos activos. `audio unir` usa IDs versionados y
  conservó la unión incorrecta; creó `narracion_completa_v008_r002.mp3` desde los
  35 MP3 v8, 542.798 s. El diagnóstico corregido `control_r000279` queda
  `READY_FOR_EDIT`, sin fallas, con 10 pendientes humanos legítimos. Ruff y 243
  pruebas pasan; falta escuchar la nueva unión antes del handoff.

- [x] 2026-09-07 — Documentación operativa de miniatura cerrada antes de Control
  y Entrega: `index.md`, `AGENTS.md`, `arquitectura/operacion.md` y
  `arquitectura/estructura_proyecto.md` describen revisión de copy, registro del
  PNG y aprobación humana ligada al hash sin crear un tercer checkpoint. La ayuda
  CLI coincide con los documentos y el piloto conserva 0 errores de integridad.

- [x] 2026-09-07 — Metadata Producer ejecutado con OpenAI sobre guion v8, brief
  v2, cortes v8 y el empaque v3 aprobado. `metadata_v001` conserva el título y
  copy exactos, deja capítulos pendientes hasta disponer de tiempos reales y no
  publica nada. El primer intento sin red terminó en `APIConnectionError`; el
  reintento autorizado concluyó en revisión 277 con 0 errores de integridad.

- [x] 2026-09-07 — Copy de miniatura corregido por decisión humana mediante una
  revisión local inmutable: `empaque_v003` conserva v1/v2, declara
  `¿APPLE CAMBIARÁ A TIEMPO?` y abre `miniatura_v003.png`. La imagen fue editada
  con GPT Image, reducida a 1280×720, registrada con fuente y SHA-256 en revisión
  275 y aprobada explícitamente por el usuario en revisión 276. La revisión humana
  quedó ligada a versión y hash sin crear otro checkpoint; el proyecto verifica
  con 0 errores, Ruff aprobado y 241 pruebas pasando.

- [x] 2026-09-06 03:20Z — Identidad neutral: paquete `motor-produccion`, `CHANNEL_NAME` opcional e instrucciones generales sin marca. Ocho pruebas y Ruff aprobados.

- [x] 2026-09-06 01:40Z — Se documentaron los departamentos, agentes, contratos, estados y checkpoints en `AGENTS.md`.
- [x] 2026-09-06 01:40Z — Se estableció en `arquitectura/estructura_proyecto.md` que el usuario elige una raíz externa para cada video.
- [x] 2026-09-06 01:40Z — Se creó `.venv` con uv y Python 3.11.3 en la raíz del repositorio.
- [x] 2026-09-06 01:40Z — Se copió la herramienta funcional de ElevenLabs a `herramientas/audio/7_audio_custom.py` sin alterar su comportamiento.
- [x] 2026-09-06 01:40Z — Se adoptó `.agent/PLANS.md` y se redactó este ExecPlan.
- [x] 2026-09-06 03:17Z — Hito 1: paquete instalado en `.venv`, configuración, CLI `produccion doctor`, lockfile y ocho pruebas locales aprobadas; Ruff sin errores.
- [x] 2026-09-06 03:35Z — Hito 2: modelos, perfiles de canal, almacenamiento atómico, bitácora recuperable y CLI de proyectos. Ruff y 35 pruebas aprobadas; demostración en procesos separados sobre `/tmp` completada.
- [x] 2026-09-06 03:49Z — Hito 3: registro de 19 roles, contratos tipados, ejecutores simulado/OpenAI y recorrido Idea Producer → artefacto → RESEARCH. Ruff y 53 pruebas aprobadas; adaptador real probado con proveedor interceptado, sin consumo remoto.
- [x] 2026-09-06 17:04Z — Hito 4: Investigación/Editorial, dos aprobaciones versionadas, tres pasadas por ciclo y replanteamiento. Ruff y 66 pruebas aprobadas; demostración CLI aislada hasta PRODUCTION con dos confirmaciones de prueba.
- [x] 2026-09-06 22:30Z — Hito 5, implementación y aceptación local: cortes literales, adaptación de ElevenLabs, consumo autorizado y recuperación. 95 pruebas y Ruff aprobados. Orquestador de Audio de 90 líneas; todos los archivos nuevos de código y pruebas por debajo de 150. Demostración CLI en procesos independientes completada sin APIs.
- [x] 2026-09-06 23:02Z — Configuración previa a la prueba real: se sustituyó el único `OPENAI_MODEL` por modelos exactos por especialista integrado en `.env_modelos`; secretos y modelos quedaron separados y la ejecución real continúa siendo una opción explícita de CLI. Ruff y 96 pruebas aprobados.
- [x] 2026-09-06 23:23Z — Smoke test real de ElevenLabs aprobado por el usuario: un corte, 100 caracteres, un MP3 válido de 5.668571 s a 44.1 kHz/192 kbps. Cuenta, clave, voz, modelo, pronunciación y calidad quedaron aceptados para esta prueba.
- [x] 2026-09-06 — Diseño de importación externa documentado tras comparar el Markdown por secciones con los 94 TXT: 91 coinciden al quitar espacio exterior y tres difieren. Diseño únicamente; no se implementó importación ni se autorizó otro consumo.
- [x] 2026-09-06 — El usuario confirmó que los 94 TXT son la versión vigente: revisó y modificó cada corte; el Markdown no fue actualizado. Esta decisión resuelve la fuente de texto de la importación y añade revisión manual de cortes al diseño.
- [ ] Capacidad adicional aplazada — Importación externa y edición versionada de cortes: diseño conservado para retomarlo por separado. No bloquea el cierre del Hito 5 ni es prerrequisito del Hito 6.
- [x] 2026-09-06 23:38Z — Hito 5, aceptación técnica completa: 107 pruebas locales y Ruff aprobados; una llamada real de 101 caracteres mediante ElevenLabsSynthesizer, respuesta guardada por AudioAttempts, interrupción antes de publicar y recuperación en otro proceso con conexiones bloqueadas. Tercera ejecución conserva bytes; un intento y una autorización, sin llamadas adicionales. No se importó el video ni se inició Hito 6.
- [x] 2026-09-06 — El usuario escuchó y aprobó explícitamente el MP3 del adaptador nuevo, `prueba_adaptador_motor/04_audio/corte_001.mp3`. Hito 5 cerrado también en aceptación auditiva.
- [x] 2026-09-06 23:56Z — Hito 6, aceptación local: plan JSON/CSV, cobertura completa, fuentes del brief, prompts pendientes y registro de archivos con procedencia. 143 pruebas y Ruff aprobados; demostración CLI en procesos nuevos con conexiones bloqueadas. Generador de imágenes no conectado; no hubo consumo remoto ni inicio del Hito 7.
- [x] 2026-09-07 00:19Z — Hito 7, aceptación local: textos exactos para GeminiFlow, guía musical por actos, empaque y metadatos de YouTube, más registro recuperable de aportes. 176 pruebas y Ruff aprobados; demostración en procesos nuevos sin red. No se llamó a modelos reales, GeminiFlow ni YouTube; no se descargó música ni se inició Hito 8.
- [x] 2026-09-07 00:34Z — Hito 8, aceptación local: Production Validator y
  Production Packager deterministas, diagnóstico de integridad, pendientes humanos
  no bloqueantes y publicación recuperable de `READY_FOR_EDIT`. 186 pruebas y
  Ruff aprobados; demostración en procesos nuevos sin red. Hito 9 no iniciado.
- [x] Hito 9 — Recorrido completo simulado y piloto real validados; operación,
  recuperación, dependencias y cierre documentados.
- [x] 2026-09-07 — Hito 9, parte local: recorrido simulado completo desde `IDEA`
  hasta `READY_FOR_EDIT`, con dos aprobaciones humanas, reapertura en procesos
  nuevos, transcripción y manual operativo. 21 archivos, 5 pendientes humanos,
  0 errores y repetición byte estable; sin red ni consumo externo.
- [x] Hito 9, cierre — Piloto real ejecutado hasta `READY_FOR_EDIT`, respetando
  checkpoints, autorizaciones de consumo y revisiones humanas por hash.
- [x] 2026-09-07 — Piloto real creado y Idea Producer ejecutado con OpenAI. El
  proyecto está en `RESEARCH`, revisión 1. Research quedó incierto sin resultado;
  se añadió diagnóstico externo seguro antes de solicitar un reintento.
- [x] 2026-09-07 — El único reintento autorizado de Research terminó antes de
  generar contenido con `invalid_json_schema`. No se hizo una tercera llamada.
  La causa local quedó aislada en `ResearchSource.url`: Pydantic emitía el formato
  JSON Schema `uri`, que Structured Outputs no admite.
- [x] 2026-09-07 — Compatibilidad reparada localmente: Research conserva
  validación HTTP/HTTPS sin emitir `format: uri`; los nueve especialistas de
  modelo fueron inspeccionados. Ruff y 190 pruebas pasan. Un nuevo intento real
  queda pendiente de autorización expresa.
- [x] 2026-09-07 — El usuario autorizó una ejecución nueva de Research. OpenAI
  produjo y el motor registró `brief_v001` con 11 fuentes; la verificación reportó
  0 errores y 0 artefactos pendientes. El proyecto se detuvo correctamente en
  `AWAITING_BRIEF_APPROVAL`, revisión 2, sin ejecutar Writer.
- [x] 2026-09-07 — El usuario aprobó explícitamente Brief v1. El Checkpoint 1 se
  registró contra SHA-256 `981f994880913c3c1db79dd5216f7fcadab8dd1ef8e1fe3a37b22355cfc3a849`.
  Proyecto en `WRITING`, revisión 3, ciclo editorial 1 y pasada 0/3; 0 errores.
- [x] 2026-09-07 — Ajuste operativo descubierto en el piloto: se incorporó
  `--confirmar` a ambos comandos `aprobar` para registrar una decisión humana ya
  expresada sin una segunda pregunta interactiva; `[y/N]` se conserva por defecto.
  Ambos caminos tienen cobertura; Ruff y 192 pruebas pasan.
- [x] 2026-09-07 — El usuario autorizó Writer real. OpenAI produjo Guion v1;
  el motor registró sus vistas JSON/TXT y avanzó a `VALIDATING`, revisión 4,
  sin ejecutar Validator. Verificación: 0 errores y 0 artefactos pendientes.
- [x] 2026-09-07 — Validator real, pasada 1/3, devolvió `REESCRIBIR` con tres
  fallas: atribución excesiva del iPhone heredado, tensión resuelta demasiado
  pronto seguida por inventario, y confusión entre Gran China y China continental.
  El proyecto volvió a `WRITING`, revisión 5; Guion v2 no se ha ejecutado.
- [x] 2026-09-07 — Writer real produjo Guion v2 aplicando Diagnóstico v1. El
  motor avanzó a `VALIDATING`, revisión 6; el texto tiene 1,701 palabras y la
  verificación reporta 0 errores. Validator pasada 2 aún no se ha ejecutado.
- [x] 2026-09-07 — Validator real aprobó Guion v2 en la pasada 2/3. Diagnóstico
  v2 confirma las tres correcciones y el motor se detuvo en
  `AWAITING_SCRIPT_APPROVAL`, revisión 7; 0 errores y 0 pendientes.
- [x] 2026-09-07 — El usuario aprobó Guion v2 y el orquestador registró el
  Checkpoint 2 con `--confirmar`, versión y hash exactos. El proyecto avanzó a
  `PRODUCTION`, revisión 8, con dos aprobaciones; siguiente acción: Script Cutter.
- [x] 2026-09-07 — Script Cutter local dividió literalmente Guion v2 en 42 TXT
  de 22–48 palabras, 1,701 palabras totales, y registró `cortes_v002`. Proyecto
  en revisión 9; verificación: 0 errores y 42 audios pendientes esperados.
- [x] 2026-09-07 — Preflight real de ElevenLabs preparado sin consumo: lote de
  42 llamadas y 10,867 caracteres, revisión 10. Voz, modelo, ajustes, rutas y hash
  quedaron fijados; generación pendiente de autorización explícita del lote.
- [x] 2026-09-07 — El usuario autorizó el lote completo de ElevenLabs. Se
  recibieron y registraron 42/42 MP3, 10,867 caracteres, sin resultados inciertos;
  `AUDIO_COMPLETE`, revisión 95, 0 errores y 0 pendientes. `afinfo` midió 693.838 s
  totales (11:33.8), cortes de 9.326–22.988 s; carpeta de audio: 16 MB.
- [x] 2026-09-07 — Mejora operativa solicitada antes de Visual: se añadió
  `produccion audio unir` mediante FFmpeg para crear una narración continua de
  revisión, conservar los 42 cortes y registrar archivo, hash, duración y fuentes.
  `imageio-ffmpeg` vive en `.venv`; Ruff y 197 pruebas pasan. En el piloto produjo
  `narracion_completa_v002.mp3` de 693.801 s, revisión 96, sin recodificación.
- [x] 2026-09-07 — Se generó `requirements.txt` desde `uv.lock`, sin dependencias
  de desarrollo, hashes ni el proyecto local; `pyproject.toml` y `uv.lock` siguen
  siendo las fuentes canónicas.
- [x] 2026-09-07 — El usuario autorizó continuar después de la narración unida;
  se considera revisada para proseguir, sin crear un checkpoint canónico nuevo.
- [x] 2026-09-07 — Primer intento real de Visual Producer terminó con
  `APITimeoutError` y `UNKNOWN_EXTERNAL_RESULT`. Proyecto intacto en revisión 96,
  0 errores; no se reintentó hasta recibir autorización expresa.
- [x] 2026-09-07 — Se elevó únicamente Visual Producer de 60 a 180 segundos,
  manteniendo cero reintentos HTTP. Ruff y 198 pruebas pasan; un segundo intento
  real continúa pendiente de autorización expresa.
- [x] 2026-09-07 — El reintento autorizado de Visual Producer produjo y registró
  Plan Visual v1: 35 recursos, cobertura 42/42, revisión 97 y 0 errores. Incluye
  18 evidencias reales, 12 visuales explicativos y 5 escenas realistas; todavía
  no se produjo, descargó ni registró ninguna imagen.
- [x] 2026-09-07 — Tras medir aproximadamente 118 segundos en la ejecución real,
  el usuario elevó el timeout exclusivo de Visual Producer de 180 a 300 segundos.
  Research permanece en 180, los demás roles en 60 y no hay reintentos HTTP.
- [x] 2026-09-07 — El contrato visual ahora asigna exactamente un recurso a cada
  corte y admite que un recurso cubra varios. Se conservaron Plan Visual v1 y sus
  vistas; Visual Producer real generó v2 con 42 recursos, 42 asignaciones únicas,
  cobertura 42/42 y 0 errores. Proyecto en revisión 98; no se produjeron imágenes.
- [x] 2026-09-07 — Se incorporó, sin generar todavía un nuevo plan, la regla de que
  cada visual cubra de uno a cuatro cortes consecutivos únicamente mientras siga
  representando la idea narrada; la agrupación permanece opcional. Contrato v8,
  201 pruebas y Ruff aprobados.
- [x] 2026-09-07 — Visual Producer real generó Plan Visual v3 bajo contrato v8.
  Pasó 42/42, unicidad, consecutividad y máximo permitido, pero eligió 42 recursos
  de un corte cada uno; no utilizó agrupaciones opcionales. Revisión 99, 0 errores,
  v1/v2 conservados y ninguna imagen producida.
- [x] 2026-09-07 — Se convirtió la procedencia de evidencia real en una invariante
  persistente: solo adquisición desde la fuente exacta, nunca prompt ni generación;
  conserva hash y rechaza manifiestos/recibos incompatibles al cargar, recibir y
  controlar. Contrato de recursos v7/esquema v2, 203 pruebas y Ruff aprobados.
- [x] 2026-09-07 — Se incorporó revisión semántica independiente de cada recurso
  recibido: alineación con plan, legibilidad, fidelidad a fuente, contexto y
  ausencia de evidencia sintética, ligada al hash antes de habilitar el archivo.
  Admite rechazo y corrección; 207 pruebas y Ruff aprobados.
- [x] 2026-09-07 — Se incorporó Claim Auditor como vigésimo rol y barrera factual
  posterior al guion aprobado. Produce un mapa exhaustivo de extracto, categoría,
  fuente y veredicto; comprueba URLs del brief y cobertura determinista de todas
  las cifras escritas con dígitos. Control exige `APROBADO`. 211 pruebas y Ruff.
- [x] 2026-09-07 — Auditoría real del Guion v2: el primer intento devolvió salida,
  pero una validación local la rechazó antes de persistir resultado o avanzar.
  Tras autorización e instrucciones más precisas, el segundo registró 47
  afirmaciones en revisión 100: 42 respaldadas, 3 exageradas, 2 sin respaldo y
  2 entradas sin mapa. Veredicto global `RECHAZADO`; corrección humana pendiente.
- [x] 2026-09-07 — La barrera factual se movió al lugar correcto del flujo:
  Validator aprobatorio → Claim Auditor → Checkpoint 2. Un rechazo vuelve al
  Writer mientras queden pasadas y, en la tercera, a Research. Se añadió una ruta
  de recuperación para pilotos heredados que ya estaban en `PRODUCTION`.
- [x] 2026-09-07 — El piloto heredado volvió controladamente a Writer, produjo
  Guion v3 y obtuvo `APROBADO` en la tercera pasada. Claim Auditor v3 registró
  48/48 afirmaciones `RESPALDADA`, cero huecos y abrió el Checkpoint 2 en revisión
  104. Ninguna aprobación humana fue inferida.
- [x] 2026-09-07 — Aprobar una versión de guion posterior invalida punteros de
  Audio, Visual, Contenido Humano, Música, YouTube y Entrega sin borrar artefactos.
  Cortes y audios regenerados usan prefijo de versión para impedir colisiones.
- [x] 2026-09-07 — Incorporar ediciones humanas hechas en el Checkpoint 2 como
  una enmienda versionada, restaurar la versión canónica previa y volver a exigir
  Claim Auditor sin crear una cuarta ronda Writer → Validator.
- [x] 2026-09-07 — Guion v4 incorporó los dos ajustes humanos. Claim Auditor
  respaldó 37/38 afirmaciones y rechazó únicamente “desde 2020” para el caso DOJ.
  Research corrigió la fecha oficial a 21 de marzo de 2024 en Brief v2; una salida
  ya pagada se reaplicó localmente tras aceptar fuentes heredadas del brief previo.
  El piloto espera aprobación humana del nuevo brief en revisión 107.
- [x] 2026-09-07 — El usuario aprobó Brief v2. El ciclo editorial 2 produjo Guion
  v8 después de una reescritura narrativa y de eliminar la cuantificación no
  sustentada “millones de personas”. Validator aprobó en 3/3 y Claim Auditor v8
  aprobó 30/30 afirmaciones, sin huecos. Revisión 117 espera Checkpoint 2.
- [x] 2026-09-07 — El usuario aprobó Guion v8; los derivados anteriores quedaron
  fuera de los punteros vigentes y se generaron 35 cortes versionados. El preflight
  reveló que AudioItem aún exigía la ruta histórica sin versión; se amplió el
  contrato manteniendo compatibilidad con manifiestos v2.
- [x] 2026-09-07 — Preflight ElevenLabs de Guion v8 registrado sin llamadas:
  35 cortes, 8,536 caracteres, 35 archivos pendientes y lote
  `4039bfe3a173beabbce851e264628fbc094f6d566870c56aa62df5574a15a63b`.
  Falta autorización humana del consumo.
- [x] 2026-09-07 — El usuario autorizó el lote y ElevenLabs produjo los 35 MP3 de
  Guion v8. En ese momento se reportó `narracion_completa_v008.mp3` como unión v8
  de 596.849 segundos; una auditoría posterior demostró que el derivado tomó IDs
  históricos sin prefijo y no los 35 MP3 v8.
- [x] 2026-09-07 — El usuario escuchó y aprobó aquel archivo de 9:56.8; esa escucha
  permitió continuar a Visual, pero no constituye aceptación auditiva de los MP3
  v8 porque la procedencia de la unión estaba mal enlazada.
- [x] 2026-09-07 — Se separaron técnicamente las tres rutas de producción visual
  después de revisar 123 referencias del usuario: generación solo para narrativa
  sobria, composición determinística para explicación y adquisición desde fuente
  para evidencia. Esquema v3, contratos v9/v8, 221 pruebas y Ruff aprobados.
- [x] 2026-09-07 — Plan Visual v5 real registrado bajo contrato v9: 35/35 cortes,
  9 escenas, 13 evidencias y 13 explicativos; cero imágenes producidas. La revisión
  independiente detectó un único conflicto de procedencia en `visual_034`: combina
  evidencia `source_only` con una escena secundaria ausente de la fuente. Falta
  corregirlo en una nueva versión antes de preparar el manifiesto de recursos.
- [x] 2026-09-07 — Plan Visual v6 corrigió el compuesto y agrupó cuatro pares:
  31 recursos para 35 cortes. La revisión rechazó `visual_025` porque su dato de
  ocho días combina dos hechos, pero `required_source` solo demuestra la fecha del
  evento. El intento final v7 exigirá que cada dato documental sea demostrable
  íntegramente por su única fuente.
- [x] 2026-09-07 — Plan Visual v7, intento final 3/3, aprobado por revisión
  adversaria: 35 recursos para 35 cortes, 11 escenas narrativas, 12 evidencias y
  12 explicativos. Evidencia sin compuestos ni hechos multifuente; narrativas sin
  texto, interfaces o documentos generados. 0 errores y 0 imágenes producidas.
- [x] 2026-09-07 — Manifiesto Visual Assets v3 preparado y tres prototipos
  producidos/registrados sin autoaprobación: `visual_003` narrativo vía OpenAI
  Image API, `visual_008` con Matplotlib y `visual_014` desde el PDF oficial de la
  Comisión Europea compuesto con Pillow. Proyecto en revisión 201, 3/35 recibidos,
  0/35 verificados; 225 pruebas y Ruff aprobados.
- [x] 2026-09-07 — El usuario revisó y aprobó explícitamente los tres prototipos.
  El Coordinador Visual registró dictámenes separados ligados a cada hash, con
  fuente, ubicación y dato exacto cuando aplican. Proyecto en revisión 204:
  3/35 verificados y 32/35 pendientes, sin regenerar ni modificar imágenes.
- [x] 2026-09-07 — Se produjeron los 32 recursos restantes del Plan Visual v7:
  diez narrativas mediante OpenAI Images API, once explicativos determinísticos y
  once composiciones de evidencia oficial. Los prompts y especificaciones quedaron
  persistidos; seis recortes defectuosos y cuatro capturas bloqueadas o negras se
  conservaron en carpetas de rechazados, fuera de los recursos vigentes.
- [x] 2026-09-07 — Los 35/35 recursos están recibidos en `visuales_v000236`, cada
  uno con hash y procedencia. El PDF renderer local permite obtener una página
  exacta mediante `pypdfium2`; el Form 10-K real resolvió `visual_026` sin IA.
  Tres prototipos permanecen verificados y los otros 32 esperan revisión semántica.
  Ruff, 233 pruebas y verificación de proyecto pasan; 0 errores.
- [x] 2026-09-07 — Por delegación expresa del usuario, el Coordinador Visual
  revisó los 32 recursos restantes, separado del productor, y registró cada
  dictamen contra su hash. `visuales_v000268` queda 35/35 recibido y verificado;
  `VISUAL_COMPLETE`, 0 errores y 0 artefactos pendientes. El proyecto sigue en
  `PRODUCTION`; Control y Entrega todavía no se han ejecutado.
- [x] 2026-09-07 — Documentación operativa sincronizada tras completar Visual:
  README, `index.md`, `AGENTS.md` y `arquitectura/departamento_visual.md` describen
  las tres vías, render PDF, multirrecortes, revisión por hash y el estado 35/35.
- [x] 2026-09-07 — Contenido Humano ejecutado en el piloto real con
  `gpt-5.6-sol`: `segmentos_conductor_v001` contiene intro de 15 s y outro de
  16 s, sin intervenciones intermedias. Proyecto en revisión 269, íntegro; los dos
  MP4 externos permanecen `pending` y no bloquean el avance de otros departamentos.
- [x] 2026-09-07 — Música migrada de actos a escenas narrativas consecutivas.
  Contrato, simulador, persistencia, vistas, Control, pruebas e instrucciones usan
  `escena_NNN`; 233 pruebas y Ruff pasan. El piloto real quedó en revisión 270 con
  8 escenas, cobertura 35/35 y 8 pistas externas pendientes; no se creó ningún MP3.
- [x] 2026-09-07 — Packaging Producer ejecutado en el piloto real con
  `gpt-5.6-sol`. Revisión 271 conserva una promesa, pareja principal y cuatro
  alternativas defendidas por el guion; la miniatura sigue `pending` y ninguna
  propuesta se registró como selección humana. Proyecto íntegro, 0 errores.
- [x] 2026-09-07 — Empaque endurecido para CTR móvil: máximo 60 caracteres de
  título, cuatro palabras y tres elementos de miniatura, más complementariedad y
  rigor factual. El versionado inmutable conservó v1 y produjo `empaque_v002` en
  revisión 272; su principal mide 49 caracteres, 3 palabras y 3 elementos. Ruff,
  237 pruebas y verificación del proyecto pasan; 0 errores.
- [x] 2026-09-07 — Miniatura v2 producida con `gpt-image-2` y las referencias
  estilísticas del usuario. Un primer rostro genérico fue rechazado; la corrección
  usó el retrato oficial de Apple sin inventar una reacción. El PNG final 1280x720
  quedó registrado por hash y procedencia en revisión 273; falta revisión humana.

## Surprises & Discoveries

- Observation: el primer Control del piloto aceptó todas las contribuciones
  producidas del historial y todos los pendientes, sin limitarse a los manifiestos
  activos; además, `AudioJoiner._sources` construía IDs sin versión.
  Evidence: `control_r000277` incluyó 42 audios históricos y miniaturas v1/v2/v3;
  `union_audio_v008.json` enumeró `04_audio/corte_001.mp3` mientras el lote activo
  exigía `04_audio/v008_corte_001.mp3`, con hashes distintos.

- Observation: Chrome produjo páginas negras al capturar localmente el PDF
  financiero y la SEC bloqueó su HTML automatizado, aunque el mismo Form 10-K está
  publicado como PDF por Apple Investor Relations con el expediente exacto.
  Evidence: las tres páginas negras y la pantalla de bloqueo se preservaron bajo
  `01_investigacion/fuentes/rechazados/`; `pypdfium2` renderizó el documento real y
  permitió inspeccionar literalmente la página 11 antes de componer `visual_026`.

- Observation: el contrato de tipo y adquisición impide producir la parte sintética
  solicitada por `visual_034`, pero VisualPlan aún puede describir un compuesto con
  material externo a su única `required_source`.
  Evidence: Plan v5 pasó cobertura 35/35 y fuentes del brief; su recurso 34 pide un
  estado financiero oficial "combinado" con una escena de investigación. Preparar
  lo convertiría en `source_only`, haciendo imposible cumplir descripción y fuente
  simultáneamente. Se detuvo antes del manifiesto y de cualquier imagen.

- Observation: el manifiesto vigente del piloto contiene 35 recursos pendientes y
  ninguno recibido, así que endurecer las rutas no pone archivos aprobados en
  conflicto. Cambiar las instrucciones sí vuelve obsoleto Plan Visual v4; el motor
  antes ocultaba esa acción si ya existía un manifiesto pendiente.
  Evidence: el proyecto conserva 0 errores y 35 pendientes; `next_actions` ofrece
  ahora `visual_producer` aun con el manifiesto histórico activo. El estado visual
  rechaza honestamente el plan viejo por hash de instrucciones distinto.

- Observation: al replantear un brief, Research reutilizó fuentes de la versión
  aprobada y consultó sólo las fuentes necesarias para el diagnóstico. La regla
  inicial exigía observar otra vez todas las URLs y rechazó una salida válida.
  Evidence: diez URLs heredadas, dos observadas en la ejecución y diagnóstico
  `research_source_not_observed`; la respuesta persistida se reaplicó sin API.

- Observation: el primer Claim Auditor real terminó dentro de 300 segundos, pero
  su salida falló una validación transversal después de que el adaptador aceptó el
  esquema. El formato anterior del intento solo registró `rejected`, sin guard.
  Evidence: intento `cc20b6d...` sin resultado persistido; revisión 99 intacta.
  El motor ahora registra uno de cinco códigos seguros para futuros diagnósticos.

- Observation: aunque el contrato v8 permite uno a cuatro cortes consecutivos por
  recurso y pide continuidad cuando persiste la idea, Plan Visual v3 eligió 42
  recursos independientes para 42 cortes.
  Evidence: distribución validada: `{1 corte: 42 visuales}`; máximo observado 1,
  42 asignaciones únicas y ningún duplicado.

- Observation: Visual Producer agotó el tiempo de la API al intentar cubrir 42
  cortes en una salida estructurada. El intento quedó incierto y la etapa no
  cambió; `visual estado` falla honestamente porque aún no hay entrada producida.
  Evidence: intento `cceea129...` con `UNKNOWN_EXTERNAL_RESULT` y diagnóstico
  seguro `APITimeoutError`; `proyecto verificar` reporta 0 errores.

- Observation: el primer intento real de Idea murió por DNS restringido y se
  recuperó con un reintento explícito con red. Idea quedó registrada. Research
  falló después con red y quedó `UNKNOWN_EXTERNAL_RESULT`; la clave y el acceso a
  `gpt-5.6-sol` sí se verificaron mediante una consulta de metadatos sin generación.
  El adaptador actual oculta también la clase segura del error, lo que impide
  distinguir límite de turnos, conducta del modelo y error HTTP sin repetir.
  Evidence: el proyecto piloto permanece en `RESEARCH`, revisión 1; el intento de
  Research no contiene resultado. La consulta `models.retrieve` devolvió el ID
  configurado sin imprimir la clave.

- Observation: el esquema estricto de Research añade `format: uri` por usar
  `HttpUrl`; Idea no contiene ese formato y sí fue aceptado por el mismo modelo.
  La documentación vigente de Structured Outputs admite formatos como `uuid`,
  `email` e IP, pero no `uri`, y rechaza esquemas estrictos no soportados.
  Evidence: el reintento devolvió HTTP 400 `invalid_json_schema`; la inspección
  local de `AgentOutputSchema(ResearchOutput).json_schema()` encontró `uri`.

- Observation: el recorrido simulado completo termina honestamente con cinco
  aportes humanos pendientes y ninguna acción automática. Esto no es un bloqueo:
  `proyecto estado` los explica y `agente acciones` devuelve `[]` porque el handoff
  ya quedó publicado.
  Evidence: `demo_hito9/video` reabierto en procesos nuevos reporta revisión 18,
  `READY_FOR_EDIT`, 0 errores, 21 archivos empaquetados y cinco pendientes.

- Observation: `pending` no significa que el proyecto sea inválido. GeminiFlow,
  pistas, miniatura y recursos visuales son aportes humanos/externos que pueden
  continuar pendientes durante el handoff; en cambio, un artefacto ya declarado
  `produced` o `approved` debe existir y conservar su hash.
  Evidence: el usuario confirmó que GeminiFlow no condiciona el avance y los
  registros de Hitos 6–7 ya distinguen `pending` de `produced` con recibos.

- Observation: producir instrucciones para GeminiFlow no basta para Control y
  Entrega; los MP4 necesitan identidad, ruta, hash y procedencia registrables.
  La misma necesidad aplica a pistas elegidas y miniatura final.
  Evidence: `ContributionStore` recibe únicamente pendientes declarados, exige
  archivo existente/hash y crea un recibo; `produced` sigue sin significar
  `verified`. Pruebas de archivo ausente, vacío, enlace, hash, departamento,
  atribución, sustitución, modificación y repetición pasan localmente.
- Observation: los cortes de prueba no tienen escenas editoriales explícitas. Para
  no inventarlas en el coordinador, Music Producer propone la división narrativa
  y el código valida que sea una partición completa, continua y ordenada.
  Evidence: tres cortes quedan repartidos entre `escena_001` y `escena_002`; quitar,
  duplicar o reordenar un corte rechaza toda la salida sin cambiar `project.json`.
- Observation: el motor no tiene `OPENAI_API_KEY` de aplicación configurada, aunque
  todos los IDs exactos del Hito 7 sí están en `.env_modelos`.
  Evidence: `produccion doctor` informa OpenAI opcional no configurado sin mostrar
  valores. La aceptación utilizó simulación y un proveedor interceptado; ninguna
  llamada real era necesaria ni fue autorizada para este cierre.

- Observation: Audio ya exponía la lectura verificada del manifiesto de cortes y
  la comprobación del guion autorizado. Visual reutiliza ese lector; no necesita
  cortes nuevos ni esperar la síntesis de todos los MP3.
  Evidence: prueba de tres cortes cubiertos por dos recursos mientras los tres
  audios siguen pendientes. Los dos checkpoints permanecen registrados, sin otro.
- Observation: el CSV es una vista, no una segunda fuente de verdad. Editarlo
  directamente invalidaría su hash y permitir fórmulas de un modelo sería inseguro.
  Evidence: vista registrada inmutable, neutralización de prefijos de fórmula y
  prueba que conserva el JSON literal. Importación de revisiones de plan pendiente
  como operación explícita, no añadida silenciosamente a este hito.

- Observation: la validación remota no exige un proyecto editorial importado.
  ElevenLabsSynthesizer recibe AudioItem y AudioAttempts necesita contexto de
  archivos; ambos pueden ejercitarse en un diagnóstico explícito sin ProjectState.
  Evidence: respuesta real recuperada en un proceso nuevo con socket.connect,
  connect_ex, create_connection y getaddrinfo bloqueados. El flujo editorial,
  AudioCoordinator y su journal quedan cubiertos por las pruebas locales.

- Observation: comparar el Markdown completo contra los TXT exageraba la
  diferencia porque incluía títulos y encabezados. Al extraer las 94 secciones
  `### Corte N` y quitar espacios exteriores, 91 coinciden; solo 12, 61 y 76
  contienen cambios. El corte 1 lleva la etiqueta `A cámara`.
  Evidence: comparación local por sección, sin llamadas a modelos. El TXT 12
  explicita unidades monetarias; el 61 sustituye una probabilidad por una
  afirmación categórica; el 76 añade énfasis sobre información periodística.
- Observation: `audio generar` selecciona actualmente todos los pendientes
  elegibles. `--reintentar-corte` solo selecciona reintentos inciertos, no limita
  una primera generación a un corte.
  Evidence: `AudioConsumption.view` recorre todos los elementos del manifiesto.
  Una prueba parcial del motor necesita selección explícita de lote o un proyecto
  de prueba correctamente constituido; no basta importar los 94 TXT.

- Observation: el material real recibido fue creado fuera del motor. Contiene 94
  cortes consecutivos, no 97, carece de `project.json` y su concatenación ni
  siquiera normalizando espacios coincide con `GUION_FINAL_APROBADO.md`.
  Evidence: inspección de solo lectura; 3,037 palabras en cortes frente a 3,427
  en el Markdown. Se aisló únicamente `corte_025.txt` para no enviar todo el lote.
- Observation: la primera ejecución autorizada no alcanzó al proveedor por DNS
  restringido. Repetir con acceso de red aprobado mostró nuevamente el preflight
  manual antes de confirmar y produjo exactamente un MP3.
  Evidence: `7_audio_custom.py` informó 100 caracteres y `1/1 generados`.

- Observation: el primer coordinador de Audio acumulaba 390 líneas con síntesis,
  archivos y autorizaciones. La revisión del usuario exigió reflejar en código
  los límites departamentales y fijó un máximo de 150 líneas por archivo nuevo.
  Evidence: AudioCoordinator tiene 90 líneas, ScriptCutter 60, AudioProducer 41
  y el adaptador ElevenLabs 107. Se eliminó el parser MP3 propio y los reportes
  redundantes por cada escritura; el reporte departamental se calcula al consultar.
- Observation: los contratos de almacenamiento local contienen diccionarios de
  resultados/autorizaciones que no son salidas generadas por un LLM. Aplicarles
  indiscriminadamente el esquema estricto de OpenAI fallaba.
  Evidence: AgentSpec ahora distingue `execution=model|local`; todos los contratos
  conservan validación Pydantic y los de modelo también pasan AgentOutputSchema.
- Observation: conservar la respuesta antes de registrar el MP3 permite recuperar
  tanto una caída antes del renombrado como otra después, sin nuevas llamadas.
  Evidence: pruebas de ambas ventanas, recuperación de journal, fallo parcial,
  reintento explícito y autorización persistente para pendientes no intentados.

- Observation: el deduplicado original impedía ejecutar Writer o Validator más de una vez en la vida del proyecto. Ahora Idea Producer conserva su reutilización única y los demás roles se ejecutan según etapa y entradas vigentes, con intentos identificados por revisión.
  Evidence: pruebas de tres versiones/diagnósticos y de un segundo ciclo editorial después de replantear.
- Observation: el nombre de una fuente en la respuesta no demuestra que fue consultada. Research requiere búsqueda web completada y sus fuentes deben aparecer entre las URLs registradas por la herramienta.
  Evidence: prueba del adaptador con búsqueda interceptada y rechazo de URLs ajenas; no se realizó una llamada real.

- Observation: la configuración compartida de Pydantic quitaba el salto de línea del contenido guardado en el journal de archivos, invalidando su hash. `Transaction` ahora conserva el contenido literal.
  Evidence: cuatro pruebas de ejecución y recuperación detectaron la diferencia; las 53 pruebas pasan después de corregirla.
- Observation: guardar el resultado del agente antes de aplicarlo permite reanudar una persistencia fallida sin llamar de nuevo al proveedor. El journal del Hito 2 se amplió para incluir archivos nuevos y sus hashes.
  Evidence: pruebas de reutilización de respuesta con `save` fallido y de recuperación conjunta de artefacto, manifiesto y evento.

- Observation: un reemplazo atómico de `project.json` por sí solo no hace atómica la actualización conjunta con JSONL. Se implementó un journal previo con el estado y el evento exactos, recuperación explícita y detección de colas parciales.
  Evidence: pruebas de interrupción antes del manifiesto, después del manifiesto, después del evento y durante una línea JSONL; todas recuperan una sola revisión y un solo evento.
- Observation: en macOS `/tmp` resuelve a `/private/tmp`. Las raíces se canonicalizan antes de guardarlas; las rutas relativas se rechazan y los enlaces simbólicos dentro del video no se admiten.
  Evidence: demostración CLI sobre `/tmp` reabierta desde procesos independientes con la misma raíz canónica.

- Observation: la identidad comercial aparecía también en instrucciones visuales y metadatos. `uv sync --offline` sustituyó la distribución anterior sin descargar dependencias. La búsqueda posterior solo encuentra la marca en bitácoras históricas y archivos generados del ambiente o caché.

- Observation: la descarga inicial de PyPI falló por DNS dentro del sandbox; el reintento autorizado instaló las dependencias en `.venv`.
  Evidence: `uv sync --locked` posterior audita 55 paquetes sin cambios.
- Observation: Ruff recorría la caché local en esta carpeta sin Git. Se agregó `.uv-cache` a sus exclusiones explícitas.
  Evidence: después del ajuste, `uv run ruff check .` devuelve `All checks passed!`.

- Observation: la carpeta actual no tiene metadatos de Git disponibles, por lo que la primera implementación no puede depender de commits para recuperar cambios.
  Evidence: una consulta previa de `git diff` informó que la carpeta no era un repositorio.
- Observation: `herramientas/audio/7_audio_custom.py` ya funciona con el plan de ElevenLabs del usuario, pero recibe manualmente `--carpeta` y guarda cada MP3 junto al TXT de entrada usando numeración de dos dígitos.
  Evidence: inspección del script proporcionado y confirmación del usuario sobre su funcionamiento.
- Observation: el contrato actual exige nombres de tres dígitos y carpetas separadas `03_cortes/` y `04_audio/`.
  Evidence: `arquitectura/estructura_proyecto.md` define `corte_001.txt` y `corte_001.mp3`.
- Observation: la guía de ExecPlans usada como referencia está archivada, aunque su estructura sigue siendo útil como disciplina local.
  Evidence: aviso visible en la página oficial consultada el 2026-09-06.

## Decision Log

- Decision: la aceptación auditiva de una narración continua se registra en un
  manifiesto local ligado al audio activo y su SHA-256; no altera el MP3 ni cuenta
  como checkpoint editorial.
  Rationale: una aprobación verbal no debe trasladarse por error a otra unión o
  versión, especialmente después de conservar antecedentes incompatibles.
  Date: 2026-09-07.

- Decision: Control y Entrega resuelven recursos exclusivamente desde las salidas
  canónicas activas; producir un archivo histórico no lo vuelve vigente. La unión
  de audio usa `audio_artifact_id(script_version, cut_id)` y crea una revisión si
  encuentra una unión incompatible, sin sobrescribirla.
  Rationale: la integridad individual de archivos no basta; el paquete debe probar
  pertenencia a la versión activa para evitar mezclar guiones, audios y miniaturas.
  Date: 2026-09-07.

- Decision: una corrección humana limitada al texto de miniatura crea una nueva
  versión local de empaque y un nuevo recurso pendiente; no sobrescribe versiones,
  no repite al Packaging Producer y no infiere aprobación de la imagen producida.
  Rationale: el copy es una decisión editorial trazable y puede corregirse sin
  perder la propuesta anterior ni pagar otra generación de lenguaje.
  Date: 2026-09-07.

- Decision: la aprobación de una miniatura producida se conserva como revisión
  humana versionada y ligada al hash, no como `ApprovalRecord` editorial.
  Rationale: brief y guion siguen siendo los dos únicos checkpoints formales,
  pero la selección visual final necesita trazabilidad e idempotencia.
  Date: 2026-09-07.

- Decision: Empaque aplica límites deterministas de 60 caracteres, cuatro palabras
  y tres elementos, además de reglas editoriales de gancho temprano,
  complementariedad semántica y rigor factual. Un cambio de entradas o
  instrucciones crea una versión nueva sin sobrescribir la anterior.
  Rationale: título y miniatura deben comprenderse juntos en menos de dos segundos,
  especialmente en móvil, sin convertir optimización de CTR en saturación o
  clickbait. La historia inmutable permite auditar qué propuesta estaba vigente.
  Date: 2026-09-07.

- Decision: Music Producer delimita escenas consecutivas según cambios narrativos,
  emocionales o argumentales; no divide por una cuota fija de cortes. Cada escena
  conserva título, función narrativa, cortes y criterios musicales. Sus MP3 son
  aportes externos pendientes. Music Producer dispone de timeout de 300 segundos.
  Rationale: la música acompaña unidades dramáticas, no archivos de locución. El
  piloto excedió el timeout general de 60 segundos al producir la salida extensa;
  con 300 segundos concluyó sin habilitar reintentos HTTP automáticos.
  Date: 2026-09-07.

- Decision: la evidencia documental en PDF se renderiza localmente por número de
  página y puede presentar hasta tres recortes exactos del mismo documento. El
  recurso conserva la página completa, URL, hash del origen y hash de la
  especificación; no se transcribe ni recrea el contenido con un modelo.
  Rationale: una sola ventana no alcanza para tres filas separadas y los visores
  web pueden bloquearse o producir capturas negras. La composición determinística
  mantiene legibilidad sin relajar la prohibición absoluta de evidencia sintética.
  Date: 2026-09-07.

- Decision: el tipo del Plan Visual determinará una vía de producción exclusiva:
  `Escena realista` usa generación narrativa; `Visual explicativo` usa composición
  determinística; `Evidencia real` usa adquisición desde la fuente exacta. La vía
  generativa no puede producir texto, cifras, gráficas, interfaces, documentos,
  logotipos ni evidencia; esos elementos se incorporan desde datos verificados en
  capas determinísticas. La revisión independiente debe comprobar además estilo
  documental sobrio en narrativa y composición determinística en explicación.
  Rationale: las dos colecciones de referencia revisadas mostraron que generar por
  IA todas las familias uniforma el video, hace visible su origen sintético y puede
  inventar datos o documentos. Separar métodos convierte el criterio editorial en
  una barrera persistente, no solamente en una recomendación de prompt.
  Date: 2026-09-07.

- Decision: Visual Producer tendrá timeout de transporte de 300 segundos;
  Research permanece en 180 y los demás roles en 60. No se habilitan reintentos
  HTTP.
  Rationale: Visual debe cubrir 42 cortes desde 58 KB de entradas estructuradas;
  aunque el reintento concluyó en aproximadamente 118 segundos, el margen adicional
  reduce falsos timeouts en planes reales más complejos sin duplicar solicitudes.
  Date: 2026-09-07.

- Decision: cada corte consumirá exactamente un recurso visual durante toda su
  locución; un recurso sí podrá repetirse en varios cortes. Los planes con dos o
  más recursos asociados al mismo corte serán rechazados localmente.
  Rationale: una transición visual dentro de un corte obliga al usuario a editar
  contra el audio internamente y dificulta de forma material el montaje en iMovie.
  Date: 2026-09-07.

- Decision: un recurso visual podrá cubrir de uno a cuatro cortes consecutivos;
  permanecerá mientras represente correctamente la narración y cambiará al inicio
  del corte donde cambie la idea. Agrupar es opcional y no una cuota de ahorro.
  Rationale: una idea completa puede extenderse por varios cortes y necesita
  continuidad, pero limitarla a cuatro conserva ritmo y edición predecible.
  Date: 2026-09-07.

- Decision: todo recurso `Evidencia real` usará modo técnico `source_only`; no
  podrá portar prompt de generación ni recibo generado y exigirá la URL exacta del
  plan junto con el hash del archivo recibido.
  Rationale: una instrucción al modelo no basta para impedir evidencia sintética;
  la restricción debe sobrevivir en el contrato persistido y validarse al cargar,
  recibir y controlar los recursos.
  Date: 2026-09-07.

- Decision: un visual recibido permanecerá pendiente para Control y Entrega hasta
  que el Coordinador Visual registre una revisión aprobatoria sobre el mismo hash.
  Un rechazo devolverá el recurso a pendiente y permitirá aportar una corrección,
  preservando el manifiesto histórico y su diagnóstico.
  Rationale: existencia, URL y hash no demuestran por sí solos fidelidad semántica;
  el productor tampoco puede aprobar su propia entrega.
  Date: 2026-09-07.

- Decision: Claim Auditor será un especialista independiente, posterior al
  veredicto aprobatorio del Validator y anterior al Checkpoint 2, en lugar de
  confiar en un mapa declarado por el propio Writer. Un rechazo reabre Writer si
  quedan pasadas; en la tercera obliga a replantear Research.
  Rationale: quien escribe podría omitir involuntariamente la afirmación dudosa;
  un auditor separado evita aprobar y producir un guion con huecos factuales.
  Date: 2026-09-07.

- Decision: cuando un proyecto heredado sustituya un guion ya aprobado, todos sus
  derivados dejan de ser vigentes y los nuevos TXT/MP3 incorporan la versión del
  guion en nombre e ID; los registros anteriores permanecen inmutables.
  Rationale: reutilizar cortes, audio o visuales de otro texto produciría un paquete
  internamente coherente en apariencia pero editorialmente falso.
  Date: 2026-09-07.

- Decision: las ediciones directas del usuario en el Checkpoint 2 se adoptan como
  una nueva versión con productor `usuario_checkpoint`; el TXT previo se restaura
  y la enmienda vuelve a Claim Auditor sin crear una ronda editorial adicional.
  Rationale: el usuario conserva control del texto sin romper hashes, ocultar
  procedencia ni violar el máximo de tres pasadas Writer → Validator.
  Date: 2026-09-07.

- Decision: una revisión de Research puede reutilizar URLs del brief anterior y
  sólo las fuentes nuevas deben observarse en la búsqueda actual.
  Rationale: la procedencia aprobada no desaparece entre versiones y exigir abrir
  de nuevo toda fuente genera consumo sin aportar integridad adicional.
  Date: 2026-09-07.

- Decision: Audio podrá producir una narración continua derivada con FFmpeg en
  modo stream copy, sin resíntesis ni pérdida generacional. Los cortes originales
  siguen siendo canónicos; la unión es adicional, versionada por guion, idempotente,
  verificable y debe incluirse en READY_FOR_EDIT cuando exista.
  Rationale: el usuario necesita escuchar de corrido antes de diseñar visuales,
  mientras iMovie seguirá recibiendo cortes individuales para sincronización.
  Date: 2026-09-07.

- Decision: la política editorial futura buscará una duración mínima aproximada
  de 12 minutos y un objetivo de 15–20 sólo cuando evidencia, conflicto y ritmo lo
  sostengan; se prohíbe rellenar o repetir para cumplir una cuota. Debe vivir en el
  perfil editorial del canal y aplicarse desde Idea/Research hasta Validator.
  El Guion v2 ya aprobado no se reabre y queda aceptado alrededor del mínimo.
  Rationale: retener más de 15 minutos es difícil y la duración nunca debe ganar
  sobre rigor o densidad narrativa. El ajuste de perfil se implementará después
  del piloto para no alterar retroactivamente su checkpoint.
  Date: 2026-09-07.

- Decision: `aprobar brief` y `aprobar guion` aceptarán `--confirmar` como
  confirmación explícita no interactiva. Sin la bandera seguirán mostrando el
  contenido y preguntando `[y/N]`; versión, hash y verificación permanecen
  obligatorios en ambos modos.
  Rationale: el orquestador conversacional ya recibió la decisión humana y no
  debe fabricar entrada de teclado, mientras la operación manual conserva su
  protección contra aprobaciones accidentales.
  Date: 2026-09-07.

- Decision: representar `ResearchSource.url` como texto en el esquema del modelo
  y conservar una validación Pydantic posterior con `HttpUrl`. Añadir una prueba
  que impida reintroducir `format: uri` y otra que rechace URLs no HTTP/HTTPS.
  Rationale: adapta el transporte al subconjunto documentado por OpenAI sin
  relajar el contrato persistido ni usar Structured Outputs no estricto.
  Date: 2026-09-07.

- Decision: antes de reintentar Research, persistir un diagnóstico seguro del
  ejecutor: nombre de excepción y, cuando existan, estado HTTP, código y request ID.
  Nunca guardar mensaje/cuerpo remoto, prompt, salida parcial ni credenciales.
  Rationale: el protocolo de resultados inciertos exige una decisión informada;
  el error genérico actual protege secretos pero elimina datos operativos que no
  son sensibles. Un reintento posterior seguirá requiriendo autorización explícita.
  Date: 2026-09-07.

- Decision: el Hito 9 usará una raíz temporal nueva para la demostración simulada
  y una raíz explícita separada para el piloto real. `prueba_proyecto_real` no se
  promoverá silenciosamente porque carece de `project.json` y sus artefactos fueron
  creados fuera del motor; incorporarlo requeriría la capacidad de importación
  aplazada o decisiones editoriales registradas legítimamente.
  Rationale: el recorrido final debe demostrar reanudación auditable, no fabricar
  checkpoints ni mezclar producción externa con tareas simuladas.
  Date: 2026-09-07.

- Decision: Production Validator y Production Packager serán especialistas
  locales deterministas, sin modelo ni credencial. Control exigirá los dos
  checkpoints, guion aprobado, manifiestos de cortes/audio/visuales y las cuatro
  salidas canónicas del Hito 7. Validará secuencias, cobertura y hashes. Los
  recursos externos que continúen `pending` aparecerán en el diagnóstico y en el
  inventario, pero no impedirán `READY_FOR_EDIT`. Sí bloquearán los archivos
  producidos/aprobados ausentes o modificados y las salidas departamentales
  obligatorias inexistentes.
  Rationale: permite entregar un paquete honesto y utilizable sin convertir a
  GeminiFlow ni a la selección humana de música/miniatura en un checkpoint nuevo.
  Date: 2026-09-07.
- Decision: Production Packager copiará únicamente archivos canónicos vigentes,
  aprobados o producidos; nunca borradores, secretos ni enlaces. Construirá una
  carpeta temporal hermana dentro de la raíz, calculará un inventario con hashes
  de las copias y publicará por renombrado. Una repetición verificará y reutilizará
  el paquete idéntico; un destino divergente se conservará y bloqueará la operación.
  Rationale: las copias mantienen el paquete autocontenido para iMovie y el
  renombrado evita exponer una entrega parcial sin destruir trabajo del usuario.
  Date: 2026-09-07.

- Decision: Host Segments Writer separa `spoken_text` de dirección visual. Intro
  y outro no usan cortes; las apariciones `camara_NNN` referencian cortes reales.
  La vista repite el diálogo exactamente una vez y lo identifica como texto literal
  para GeminiFlow. Los videos objetivo nacen pendientes.
  Rationale: el usuario explicó que copiará el mismo texto a GeminiFlow. Separar
  diálogo y dirección evita que las instrucciones se confundan con lo hablado o
  que el motor afirme que el video ya existe.
  Date: 2026-09-07.
- Decision: la pareja principal de Packaging es la referencia de trabajo de
  Metadata, pero no una elección humana registrada. No se añade un tercer
  checkpoint; las alternativas se conservan para el handoff y la miniatura queda
  pendiente. Los capítulos permanecen vacíos hasta recibir tiempos finales.
  Rationale: AGENTS.md define solo dos checkpoints humanos y la edición/publicación
  siguen bajo control del usuario. Esto permite preparar metadatos sin inventar
  selección, timestamps o publicación.
  Date: 2026-09-07.
- Decision: usar un recibo genérico y local para MP4 del conductor, pistas y
  miniatura. El usuario coloca el archivo en la ruta declarada; el motor comprueba
  existencia, tamaño y hash, registra origen/enlace/atribución y nunca copia,
  descarga, sustituye o verifica su propio aporte.
  Rationale: deja entradas auditables para el Hito 8 sin dar a los especialistas
  autoridad de Production Validator ni automatizar servicios externos.
  Date: 2026-09-07.

- Decision: iniciar Hito 6 después de la aprobación auditiva y la indicación de
  continuar. Visual Producer usará el ejecutor existente con modelo propio en
  `.env_modelos`. VisualCoordinator validará cobertura, nombres y fuentes del
  brief aprobado; Visual Asset Producer será un especialista local que prepara
  solicitudes y registra recursos aportados, sin generador conectado todavía.
  El plan aceptado significa conformidad contractual del coordinador, no una
  tercera aprobación humana ni verificación editorial de las imágenes.
  Rationale: cumple la aceptación prevista del hito sin autorizar gasto ni
  producir imágenes ficticias. No se modifica el video externo ni se generan
  más audios. La conexión de un generador real y su autorización de lote serán
  trabajo explícito posterior; configurar un ID de modelo no activa el servicio.
  Date: 2026-09-06.

- Decision: cerrar Hito 5 mediante una prueba de integración pequeña del adaptador
  y su almacenamiento recuperable. Crear `herramientas/audio/probar_adaptador.py`
  con entrada y salida explícitas, un solo corte, límite de 500 caracteres,
  preflight, confirmación, manifiesto técnico e intento persistido antes de la
  llamada. Usar ElevenLabsSynthesizer y AudioAttempts existentes. Una interrupción
  controlada tras guardar la respuesta permite recuperar con otro proceso; un
  intento sin respuesta verificable bloquea nuevas llamadas automáticas.
  Rationale: la aceptación del Hito 5 exige pruebas locales y una llamada real
  pequeña. No necesita importar 94 cortes ni fabricar aprobaciones editoriales.
  El usuario autorizó continuar para cerrar el hito; se limita la prueba al mismo
  corte 025, sin extender el consumo al video. La importación queda como trabajo
  adicional, no como dependencia del Hito 6.
  Date: 2026-09-06.

- Decision: para este material externo los TXT revisados por el usuario son la
  fuente de texto vigente. El Markdown se conserva como antecedente. Las
  diferencias en 12, 61 y 76 son ediciones humanas intencionales, no defectos que
  deban revertirse. Para futuras revisiones, distinguir copias de trabajo editables
  de versiones aprobadas inmutables y derivar el guion de lectura de los cortes
  aceptados. Registrar autor, hashes y cambios; no atribuirlos a Script Cutter.
  Rationale: el usuario confirmó su revisión corte por corte y que esta forma de
  trabajo puede repetirse. Elegir la fuente vigente no demuestra verificación
  factual ni sustituye checkpoints editoriales pendientes.
  Date: 2026-09-06.

- Decision: la importación se diseña en dos fases: incorporación documental y
  habilitación editorial. Con los archivos actuales solo es posible preparar la
  primera; el nombre `GUION_FINAL_APROBADO.md` y la aprobación del audio de prueba
  no acreditan los checkpoints editoriales. Conservar originales y procedencia
  externa, sin registrar tareas de Writer/Validator que no fueron ejecutadas.
  Rationale: permite aprovechar material existente sin inventar su historial ni
  abrir PRODUCTION mediante una excepción implícita al contrato.
  Date: 2026-09-06.

- Decision: seleccionar en `.env_modelos` un modelo OpenAI exacto por cada especialista
  de contenido ya integrado: Idea Producer, Research Producer, Writer y
  Validator. La selección inicial uniforme es `gpt-5.6-sol`; no habrá un modelo
  global silencioso ni IDs de modelo codificados en Python. `.env` conserva
  secretos y `.env_modelos` contiene únicamente selecciones. `--ejecutor openai` sigue
  siendo obligatorio para iniciar consumo. Las variables de Visual y generación
  de imágenes se integrarán durante el Hito 6; por decisión posterior del usuario,
  `OPENAI_MODEL_IMAGE_GENERATOR` queda reservado desde ahora sin ejecutar ese hito.
  Rationale: cada resultado ya registra agente y modelo; resolver el modelo por
  rol conserva esa procedencia, permite cambiar costos/calidad sin código y evita
  que la mera presencia del `.env` active llamadas pagadas.
  Date: 2026-09-06.

- Decision: simplificar el Hito 5 antes de integrarlo. Máximo 150 líneas físicas por
  módulo nuevo y por archivo de pruebas; los módulos anteriores quedan para una
  revisión separada. AudioCoordinator delega a ScriptCutter y AudioProducer. Se
  elimina el parser MP3 propio y la duración se registra como desconocida cuando
  el proveedor no la devuelve; escuchar/medir no se confunde con recibir un archivo.
  Rationale: corrección solicitada por el usuario tras revisar el coordinador de
  390 líneas. Conservar la síntesis funcional original y el control mínimo de
  lote, resultados e interrupciones, sin incorporar procesamiento de audio.
  Date: 2026-09-06.

- Decision: Hito 5 implementa Script Cutter como especialista determinista de fronteras y Audio Producer como especialista de síntesis, coordinados por un componente separado. El texto se conserva byte por byte, incluidos espacios; los actos se reciben como metadatos opcionales de fronteras, sin inventarlos cuando el guion no los identifica.
  Rationale: garantiza que segmentar no reescriba el guion aprobado y evita consumir un modelo para una operación local comprobable.
  Date: 2026-09-06.
- Decision: persistir manifiestos de audio versionados y un intento por corte/configuración antes de la llamada. Una respuesta completa se guarda con hash antes de publicar el MP3; un intento interrumpido sin respuesta verificable exige un reintento explícito del corte. La autorización de lote persiste para reanudar los pendientes no intentados sin volver a preguntar.
  Rationale: la idempotencia local no supone garantías de deduplicación del proveedor. No se sobrescriben audios de otra voz o texto.
  Date: 2026-09-06.

- Decision: el máximo de tres pasadas se aplica por ciclo ligado a un brief aprobado. REPLANTEAR genera un nuevo brief y otro checkpoint; solo aprobar ese nuevo brief reinicia las rondas. Las versiones globales de guion siguen aumentando.
  Rationale: permite cambiar de premisa sin ocultar ni reiniciar arbitrariamente el historial de revisión.
  Date: 2026-09-06.
- Decision: coordinadores de Investigación y Editorial implementados como componentes deterministas separados; Research, Writer y Validator usan sus propios ejecutores e instrucciones. Los coordinadores emiten reportes contractuales persistentes.
  Rationale: mantienen funciones separadas sin dar a un modelo autoridad sobre aprobaciones o el contador de rondas.
  Date: 2026-09-06.
- Decision: contratos v2 para Research/Writer/Validator. El motor construye sus entradas desde IDs, versiones y hashes del proyecto; no acepta contenido arbitrario como sustituto de un brief aprobado.
  Rationale: cada especialista recibe exactamente la versión correspondiente a la etapa vigente.
  Date: 2026-09-06.
- Decision: la CLI de aprobación exige `--version`, `--sha256` y confirmación interactiva. Verifica de nuevo la revisión al guardar y registra actor y hora. El guion aprobado se copia a `02_guion/aprobado/` mediante la misma transacción.
  Rationale: la decisión corresponde al archivo revisado por la persona; no se infiere de un veredicto del Validator.
  Date: 2026-09-06.
- Decision: Research real usa WebSearchTool, hasta tres turnos y timeout de 180 segundos. Los demás especialistas mantienen un turno y 60 segundos. No hay reintentos HTTP automáticos ni handoffs.
  Rationale: la investigación necesita fuentes actuales; las pruebas locales interceptan el proveedor y no consumen APIs.
  Date: 2026-09-06.

- Decision: definir contratos de transporte para todos los roles y habilitar únicamente Idea Producer como recorrido del Hito 3. Las validaciones detalladas y herramientas de los otros roles se implementarán en sus hitos.
  Rationale: demuestra la plataforma completa sin adelantar los ciclos departamentales ni simular que ya están operativos.
  Date: 2026-09-06.
- Decision: solicitudes identificadas por proyecto, revisión, entrada, perfil, instrucciones, contrato, ejecutor y modelo; salidas validadas antes de persistir. Conservar intentos y reutilizar respuestas aplicables; pedir `--reintentar` explícito ante un resultado externo incierto.
  Rationale: evita aplicar resultados obsoletos o repetir consumo automáticamente después de una interrupción.
  Date: 2026-09-06.
- Decision: el adaptador real usa el SDK instalado, un modelo obligatorio por
  especialista mediante `OPENAI_MODEL_<AGENTE>` en `.env_modelos`, un turno,
  cliente con timeout de 60 segundos y cero reintentos HTTP, sin
  herramientas/handoffs ni trazas remotas. La simulación es el valor inicial de
  CLI y debe vivir en proyectos de prueba.
  Rationale: cada llamada conserva el alcance de un solo rol. Las pruebas interceptan el proveedor y no requieren claves reales ni consumo.
  Date: 2026-09-06.

- Decision: limitar esta entrega al Hito 2 solicitado. Los comandos no ejecutan agentes; las reglas detalladas del ciclo editorial se completarán en el Hito 4.
  Rationale: la base persistente queda verificable antes de conectar generación de contenido.
  Date: 2026-09-06.
- Decision: perfiles JSON en una ruta explícita, creados con `canal crear` y renombrados con `canal renombrar`. `proyecto crear` requiere `--perfil` para videos nuevos y fija una copia completa, UUID y versión.
  Rationale: no hace falta un registro global ni una ruta automática; renombrar no altera proyectos anteriores. Idioma, tono y reglas quedan en el perfil.
  Date: 2026-09-06.
- Decision: `ProjectStore` es una implementación concreta local. `create` y `save` devuelven el estado persistido; `save` incrementa la revisión y exige la revisión anterior. Las lecturas usan bloqueo compartido sin escribir. Una interrupción exige `proyecto recuperar`.
  Rationale: manifiesto canónico y JSONL quedan coordinados mediante journal, bloqueo POSIX y comprobación de hashes; las lecturas siguen siendo reversibles y no reparan datos silenciosamente.
  Date: 2026-09-06.

- Decision: separar nombre comercial e identidad técnica; usar `motor-produccion` como distribución y conservar `produccion` como comando. El nombre del canal se carga desde configuración opcional; los perfiles por proyecto se implementarán en el Hito 2.
  Rationale: permite renombrar canales sin renombrar código ni rutas. Las bitácoras de videos producidos conservan su contexto histórico.
  Date: 2026-09-06.

- Decision: cerrar únicamente el Hito 1 en esta sesión; el usuario autorizó ese hito específicamente.
  Rationale: los comandos de proyecto y la orquestación corresponden a etapas posteriores.
  Date: 2026-09-06.
- Decision: usar instalación editable con Hatchling, Python `>=3.11,<3.12`, caché local `.uv-cache` y configuración leída solo desde el `.env` de la raíz del sistema, con prioridad del entorno del proceso.
  Rationale: mantiene el ambiente existente, evita mezclar configuraciones de videos y permite ejecutar la CLI local sin credenciales. `doctor` verifica presencia de valores, nunca autenticación remota.
  Date: 2026-09-06.
- Decision: excluir de Ruff el script histórico de audio hasta el Hito 5 y conservarlo intacto.
  Rationale: su adaptación tiene un hito propio y el Hito 1 valida exclusivamente la base nueva.
  Date: 2026-09-06.

- Decision: usar Python 3.11 administrado con uv y ejecutar siempre mediante `.venv` o `uv run`.
  Rationale: es la regla dura acordada para aislar código y dependencias del sistema.
  Date: 2026-09-06.
- Decision: exigir una ruta absoluta del usuario al crear cada proyecto y no ofrecer una carpeta persistente predeterminada dentro del repositorio.
  Rationale: los artefactos pueden ser pesados y el usuario organiza cada video en su propia ubicación.
  Date: 2026-09-06.
- Decision: usar una máquina de estados en código como autoridad de las transiciones; los modelos producen artefactos tipados, pero no deciden por sí solos qué checkpoint omitir o qué etapa ejecutar.
  Rationale: permite reanudar, probar y auditar el flujo de manera determinista.
  Date: 2026-09-06.
- Decision: representar el estado canónico con JSON y la bitácora append-only con JSONL; generar Markdown, CSV o XLSX como vistas para personas cuando sean útiles.
  Rationale: JSON facilita validación y reanudación; las vistas no deben convertirse en una segunda fuente de verdad.
  Date: 2026-09-06.
- Decision: separar coordinadores, especialistas y orquestador mediante contratos, aunque la primera ejecución sea local y secuencial.
  Rationale: conserva límites de responsabilidad y permite cambiar el mecanismo de ejecución sin cambiar el dominio.
  Date: 2026-09-06.
- Decision: adaptar la herramienta existente de ElevenLabs detrás de un adaptador, conservando temporalmente su uso manual.
  Rationale: el comportamiento conocido sirve como referencia mientras se automatizan rutas, manifiestos y reanudación.
  Date: 2026-09-06.
- Decision: no automatizar edición, elección o descarga de música ni publicación en YouTube.
  Rationale: el usuario conserva estas decisiones y acciones.
  Date: 2026-09-06.

## Outcomes & Retrospective

El plan completo alcanzó su propósito. El motor llevó un piloto real desde una
idea hasta `READY_FOR_EDIT` con Research, tres pasadas máximas de validación,
auditoría factual, 35 cortes y audios ElevenLabs, producción visual híbrida 35/35,
contenido humano especificado, ocho escenas musicales, empaque, miniatura,
metadatos, Control y Entrega. Los dos checkpoints editoriales y cada consumo real
fueron explícitos; la edición y publicación permanecen fuera del motor.

El cierre quedó en `piloto_real_hito9/video`, revisión 284: 130 archivos vigentes,
10 aportes humanos no bloqueantes, 0 fallas de Control y ningún secreto en el
paquete. Una reapertura independiente explicó el estado y no encontró acciones
automáticas. La repetición conservó los hashes de `project.json` e
`inventario.json`; Ruff y 244 pruebas pasaron. El defecto más importante hallado
en el piloto fue que Control y la unión de audio aceptaban derivados históricos;
la corrección ahora resuelve recursos desde manifiestos activos y conserva las
versiones incompatibles sin empaquetarlas.

Queda aplazada, sin bloquear este cierre, la importación general de proyectos
externos y la edición versionada de cortes. Intro, outro, selección musical,
capítulos finales, edición en iMovie y publicación son trabajo humano posterior
por diseño, no deuda del Hito 9.

La revisión humana del Plan Visual v1 detectó una ambigüedad operativa: algunos
cortes consumían dos recursos, lo que imponía transiciones dentro del audio. El
contrato subió a versión 7 y el motor ahora rechaza localmente esa relación. También
se incorporó versionado de planes para conservar originales inmutables. Tras 199
pruebas y Ruff, Visual Producer real registró `plan_visual_v002`: 42 cortes, 42
recursos y exactamente una asignación por corte. `plan_visual_v001` permanece
intacto y no existe todavía un manifiesto de recursos ni imágenes producidas.
Una segunda precisión humana elevó el contrato a v8: cada recurso cubre como
máximo cuatro cortes consecutivos y solo mientras represente la misma idea. Dos
pruebas nuevas rechazan exceso y saltos; 201 pruebas pasan. Plan v2 queda histórico
y vigente hasta generar explícitamente v3; esta revisión no consumió APIs.
Plan Visual v3 fue generado después mediante OpenAI y cumple estrictamente v8,
pero no ejerció la agrupación opcional: produjo 42 recursos para 42 cortes. Este
resultado queda disponible para revisión humana sin afirmar que la ausencia de
agrupaciones sea editorialmente óptima.
La evidencia real quedó protegida además como `source_only` en el esquema de
recursos v2. No puede contener prompt ni recibo generado; requiere origen real,
URL exacta y hash. El cruce de Control confirma que adquisición y fuente coincidan
con cada entrada del plan. Plan Visual v3 siguió vigente y no se prepararon ni
produjeron recursos durante este cambio. La suite llegó a 203 pruebas.
La revisión semántica posterior separa recepción de habilitación: el archivo queda
pendiente hasta que `coordinador_visual` aprueba su mismo hash mediante cinco
comprobaciones estructuradas. Evidencia y datos exigen URL, ubicación y dato literal.
Un rechazo conserva diagnóstico, excluye el archivo de Entrega y permite aportar
una corrección. Control cruza `verified` con el artefacto habilitado. La suite llegó
a 207 pruebas; el piloto continúa íntegro con 0/42 recursos preparados.
Tras revisar dos colecciones externas, con 123 imágenes en total, producción visual
quedó dividida en tres métodos mutuamente incompatibles. El esquema v3 persiste
`narrative_generation`, `deterministic_render` o `source_only`; mantiene lectura
del esquema v2, pero prohíbe crear manifiestos nuevos con `generation` genérico.
La revisión narrativa exige estilo sobrio y ausencia de texto, datos, interfaces o
documentos fabricados; la explicación exige composición determinística. El nuevo
plan invalida el puntero de recursos anterior sin borrar su historial. Ruff y 221
pruebas pasan. El piloto sigue íntegro, sin regeneración ni consumo remoto, y
señala Plan Visual v4 como obsoleto antes de producir otro lote.
Claim Auditor amplía la misma defensa al guion. Su contrato relaciona cada
afirmación material con un extracto literal, clasificación, IDs y URLs del brief,
y un veredicto. El coordinador rechaza fuentes externas, URLs discordantes,
extractos inexistentes y cualquier cifra con dígitos fuera del mapa. Control exige
un resultado global aprobado. El rol tiene modelo propio en `.env_modelos`, timeout
de 300 segundos y ejecución recuperable; todavía no se ejecutó sobre el piloto.
El primer intento real posterior sí se ejecutó, pero no produjo un mapa aplicable:
la validación transversal lo rechazó. No se relajó ninguna barrera ni se repitió
la llamada. Se añadieron diagnósticos seguros por categoría y la suite permanece
en 211 pruebas; el piloto continúa en revisión 99 sin auditoría activa.
El segundo intento autorizado produjo el mapa factual v2 y confirmó las 11 fuentes
del brief. Rechazó cinco afirmaciones únicas: cuantificación no sustentada de
“millones”, regla absoluta sobre valoración del mercado, generalización sobre
velocidad de nuevas categorías, atribución de Siri AI a Ternus y caracterización
demasiado amplia del legado de Cook. Dos reaparecen además como `sin mapa`. El
proyecto quedó en revisión 100 y no debe avanzar a producción visual hasta decidir
si se crea Guion v3 y se regeneran los derivados afectados.

La parte local del Hito 9 quedó demostrada sobre `demo_hito9/video`. El usuario
revisó y aprobó el Brief v1 como esqueleto y después el Guion v1 simulado. El
motor recorrió todos los departamentos, publicó `READY_FOR_EDIT` y un proceso
nuevo explicó el estado sin depender de la conversación. Repetir Entrega conservó
los hashes de `project.json` e `inventario.json`. La transcripción corta vive en
`demo_hito9/TRANSCRIPCION.md` y la operación/reanudación en
`arquitectura/operacion.md`. En ese momento faltaba el piloto real exigido por el
hito; quedó completado posteriormente como se documenta al inicio de esta sección.
`prueba_proyecto_real` sigue siendo material externo sin manifiesto y no se
convirtió en proyecto mediante aprobaciones ficticias.

El piloto real `piloto_real_hito9/video` inició después con el tema de la sucesión
Cook–Ternus. Idea Producer produjo su salida real. El primer intento de Research
no entregó resultado verificable aun con red; el estado permaneció en `RESEARCH`.
Se agregó persistencia de diagnóstico seguro. El reintento expreso autorizado
falló antes de generar por `format: uri`, una restricción incompatible en el
esquema estricto. La representación se corrigió sin relajar la validación HTTP y
la suite llegó a 190 casos. Con una autorización posterior, Research produjo un
brief real válido con 11 fuentes primarias. El usuario aprobó Brief v1 y el motor
abrió el ciclo editorial 1. Writer produjo Guion v1 de 1,666 palabras. Validator
emitió `REESCRIBIR` en la pasada 1 con tres correcciones ordenadas; el motor volvió
a Writer preservando Guion v1 y Diagnóstico v1. Writer produjo Guion v2 y quedó
pendiente la segunda pasada separada de Validator.
Validator aprobó Guion v2 en la pasada 2 y abrió el Checkpoint 2; la autorización
humana se registró con la nueva ruta no interactiva y el motor abrió producción.
Script Cutter produjo 42 cortes sin llamadas externas ni cambios de texto; Audio
quedó `READY_FOR_SYNTHESIS`, pendiente de preflight y autorización de consumo.
El usuario autorizó el lote fijado y Audio Producer completó los 42 MP3 mediante
ElevenLabs. La medición local posterior dio 11:33.8 de narración; esa medición es
evidencia operativa del piloto, pero todavía no se persiste en AudioRecord.
Antes de Visual se incorporó y ejecutó la unión local recuperable: el derivado
continuo sí conserva duración, hashes, fuentes y versión FFmpeg, mientras los 42
cortes siguen intactos. El archivo adicional será incluido por Control al ser un
artefacto `audio` producido.

Hito 8 completado localmente el 2026-09-07 00:34Z. Production Validator exige
los dos checkpoints y todas las salidas departamentales canónicas; cruza cortes,
audio, visuales, conductor y música, y convierte archivos producidos/aprobados
ausentes o alterados en bloqueos estructurados. Los aportes externos todavía
`pending`, incluido GeminiFlow, se conservan como pendientes humanos no
bloqueantes y no se copian como si existieran.

Production Packager copia únicamente versiones vigentes, escribe inventario con
hashes e instrucciones de iMovie, construye una carpeta temporal hermana y publica
por renombrado. Las pruebas eliminan un TXT requerido, observan `BLOCKED`, lo
restauran y obtienen una entrega reproducible. Cubren además un fallo después de
publicar pero antes de guardar el estado, continuación de un temporal parcial y
conservación de un destino divergente. La suite creció de 176 a 186 pruebas y
Ruff pasa. `doctor` confirma configuración local y valores de servicios presentes
sin mostrar secretos ni comprobar la red. Los 19 roles aparecen integrados o
coordinados. No hubo consumo externo y el Hito 9 no fue iniciado.

Hito 7 completado localmente el 2026-09-07 00:19Z. Los cuatro especialistas están
integrados con contratos estrictos, modelos separados en `.env_modelos`, intentos
recuperables y comandos propios. Host entrega texto literal y dirección para
GeminiFlow; Música cubre todos los cortes por escenas y deja vacía la elección;
Packaging produce pares defendibles y Metadata deja capítulos pendientes.

El sistema también puede recibir los MP4, MP3 y miniatura posteriores mediante
recibos de procedencia. Los archivos se marcan producidos, nunca aprobados o
verificados; Control y Entrega conserva así su responsabilidad. La demostración
CLI ejecutó los cuatro especialistas en procesos nuevos con conexiones bloqueadas,
verificó el proyecto y repitió todo conservando bytes.

La suite creció de 143 a 176 pruebas y Ruff pasa. `doctor` confirma todos los
modelos exactos pero no una clave OpenAI de aplicación; no se intentó una llamada
real. Tampoco se generaron videos o miniaturas, descargaron pistas, inventaron
capítulos, publicaron contenidos ni modificaron el video externo. Hito 8 sigue
pendiente y no fue iniciado.

Hito 6 completado en su alcance local el 2026-09-06 23:56Z. Visual Producer usa
el ejecutor recuperable existente y un modelo independiente en `.env_modelos`;
la selección local inicial coincide con Writer. El coordinador valida cobertura
y fuentes, y Visual Asset Producer prepara solicitudes y recibe archivos con
hash y procedencia. Los originales JSON/CSV y manifiestos históricos se conservan.
No se verifica automáticamente calidad, formato, licencia o fidelidad editorial.

La suite total pasó de 107 a 143 pruebas. La demostración en procesos independientes
con conexiones bloqueadas cubrió tres cortes mediante dos recursos, dejó las
imágenes pendientes y repitió comandos sin cambiar bytes. El adaptador OpenAI se
probó con proveedor interceptado; no hubo planificación ni generación remotas.
No se modificaron los TXT ni MP3 del video real; únicamente se registró su escucha
aprobada en la evidencia de la prueba técnica. El Hito 7 sigue pendiente.

Hito 5 cerrado técnicamente el 2026-09-06 23:38Z. La aceptación combina la suite
local del flujo completo (incluidos autorización, fallos parciales, journal y
reanudación) con una prueba remota de ElevenLabsSynthesizer y AudioAttempts.
La llamada real de 101 caracteres produjo un MP3 válido; se interrumpió la prueba
después de guardar la respuesta y antes de publicar. Un segundo proceso sin red
recuperó el archivo y un tercero mantuvo manifiesto y audio byte por byte. El
TXT original conserva su hash. No se afirma que el flujo editorial completo haya
sido ejecutado con proveedores reales. El usuario aprobó después también la
escucha del MP3 nuevo `prueba_adaptador_motor/04_audio/corte_001.mp3`.

El diseño de importación quedó listo para revisión, con tres discrepancias
localizadas y un corte marcado a cámara. No se modificaron archivos del video,
no se creó `project.json` ni se implementó código de importación en esta revisión.
La importación queda aplazada como capacidad adicional. No es una dependencia
del cierre de Audio; los requisitos editoriales descritos siguen aplicando si
en el futuro se decide importar ese video.
El usuario resolvió después la fuente vigente a favor de los TXT. El diseño
incluye ahora revisión manual de cortes y seguimiento de sus efectos sobre los
audios; esta capacidad todavía no está implementada.

Hito 5 implementado y validado localmente. El orquestador general entrega el guion
aprobado al orquestador de Audio. Script Cutter conserva el texto byte por byte y
crea TXT numerados; Audio Producer usa el manifiesto para producir únicamente
pendientes autorizados. El adaptador conserva los ajustes del script original,
que sigue intacto con `--carpeta`. Se añadieron 29 casos de prueba: total 95,
incluido el SDK real contra HTTP interceptado con una respuesta 429 sin reintentos.
La demostración CLI creó y reabrió un proyecto temporal, recorrió las dos
aprobaciones de prueba, produjo audio simulado y conservó exactamente el estado
al repetir. El lector de audio de macOS reconoció el MP3 simulado a 44.1 kHz.

No se agregaron dependencias ni se versionaron claves. Al cierre local original,
`doctor` reportaba ElevenLabs sin configuración. La configuración y las pruebas
reales posteriores quedan documentadas arriba. Los hitos 6–9 siguen pendientes.

Antes de la validación remota se separaron credenciales y selección: `.env`
contiene secretos y `.env_modelos` los IDs exactos. OpenAI resuelve un modelo por
Idea Producer, Research Producer, Writer y Validator; ElevenLabs resuelve el suyo
desde el mismo archivo de modelos. No hay IDs de modelo en Python. `doctor`
reconoce ElevenLabs configurado sin hacer red; la conexión real se comprobó
después con el script legado y con el adaptador nuevo. Hito 6 añade posteriormente
`OPENAI_MODEL_VISUAL_PRODUCER`; el generador de imágenes permanece reservado.

Hito 4 completado: el motor avanza desde una idea registrada hasta un guion
autorizado para producción. Guarda brief con diez secciones, fuentes y límites;
guiones y diagnósticos versionados; reportes de coordinación; y aprobaciones
ligadas a hashes. Las 13 pruebas nuevas cubren los veredictos de las tres pasadas,
rechazo de una cuarta, replanteamiento, aprobación obsoleta o denegada, entradas
no autorizadas y procedencia web. Total: 66 pruebas aprobadas, Ruff sin errores.
La demostración CLI en procesos separados llegó a PRODUCTION con dos aprobaciones
de prueba y cero errores de integridad. No se verificaron credenciales, acceso ni
calidad editorial de respuestas reales. La continuación local de Audio se describe arriba.

Hito 3 completado: el catálogo contiene 19 roles con instrucciones y esquemas,
incluidos coordinadores y orquestador. Idea Producer está integrado en el motor;
los 18 roles restantes están registrados con hitos pendientes. Se agregaron 18
casos para un total de 53 pruebas aprobadas. La CLI demostró en procesos separados
la transición IDEA → RESEARCH, el archivo de idea válido y la repetición sin
modificar el manifiesto. Salidas inválidas o ajenas no avanzan la etapa. El
adaptador OpenAI está implementado y probado localmente con respuestas controladas;
no se verificó una llamada real. La conexión departamental se completó después, en el Hito 4 descrito arriba.

Hito 2 completado: ahora se pueden crear perfiles y proyectos externos, consultar JSON desde procesos nuevos, verificar archivos y recuperar actualizaciones interrumpidas. Se agregaron 27 casos de prueba para un total de 35 aprobados. La creación repetida conserva bytes y tiempos de modificación; renombrar canales conserva IDs y perfiles de proyectos existentes. Las operaciones de almacenamiento se probaron en macOS local, no en almacenamiento distribuido. Al cierre del Hito 2 quedaba pendiente la plataforma de agentes, completada en el Hito 3 descrito arriba.

Hito 1 completado: `motor-produccion` 0.1.0 está instalado en `.venv` con Python 3.11.3. La CLI permite diagnosticar el ambiente y la configuración sin llamadas externas. `uv sync --locked` funciona; Ruff pasa y pytest reporta ocho pruebas aprobadas. Las pruebas cubren ausencia de credenciales, prioridad y aislamiento de configuración, ocultamiento de secretos y fallas de Python, ambiente, escritura y lectura del `.env`. `README.md` documenta preparación y uso. Al cierre de ese hito aún no había comandos de proyectos; fueron agregados en el Hito 2 descrito arriba.

## Context and Orientation

La raíz del repositorio es `/ruta/local/produccion`. `AGENTS.md` es el contrato transversal de roles, entradas, salidas y checkpoints. `index.md` enruta solicitudes. `arquitectura/flujo_produccion.md` contiene el diagrama canónico y `arquitectura/estructura_proyecto.md` define la estructura de los artefactos de cada video. Las instrucciones individuales viven bajo `agentes/`.

En este plan, un **proyecto** es un solo video y vive en una ruta absoluta elegida por el usuario. Un **artefacto** es un archivo producido, como el Research Brief, una versión de guion, un corte, un audio o un recurso visual. El **manifiesto** es `project.json`, la fuente de verdad sobre el estado del proyecto. Una **transición** es un cambio válido de etapa. Un **checkpoint** requiere una decisión explícita del usuario y registrada antes de continuar. Una operación **idempotente** puede repetirse sin duplicar artefactos, versiones ni cobros externos.

El flujo mínimo es:

    IDEA -> RESEARCH -> AWAITING_BRIEF_APPROVAL -> WRITING -> VALIDATING
         -> AWAITING_SCRIPT_APPROVAL -> PRODUCTION -> READY_FOR_EDIT

`REESCRIBIR` crea una nueva versión de guion y vuelve a validar. `REPLANTEAR` crea una nueva versión del Research Brief. No existe una cuarta ronda Writer–Validator. `EDITING_BY_USER`, `READY_TO_PUBLISH` y `PUBLISHED_BY_USER` son estados informativos que solo se registran cuando el usuario comunica el avance.

Durante `PRODUCTION`, Audio, Visual, Contenido Humano, Música y YouTube pueden avanzar cuando sus entradas estén listas. Control y Entrega converge sus resultados. Cada departamento tiene coordinador donde ya está definido, pero cada especialista conserva su contrato y no aprueba su propio trabajo.

La herramienta `herramientas/audio/7_audio_custom.py` es la referencia funcional de ElevenLabs. La implementación nueva debe invocarla a través de un adaptador o extraer su lógica sin eliminar de inmediato el argumento manual `--carpeta`. Las credenciales viven fuera del código y nunca se copian a una carpeta de video.

## Plan of Work

### Hito 1 — Base ejecutable

Crear `pyproject.toml`, `src/produccion/`, `tests/`, `.env.example` y una CLI instalada como `produccion`. Declarar Python 3.11. Las dependencias de ejecución iniciales serán Pydantic para modelos y validación, Typer para la CLI, el SDK de Agents de OpenAI para especialistas, python-dotenv para configuración local y el SDK de ElevenLabs para audio. Las dependencias de desarrollo serán pytest y Ruff. No se guardan claves reales en archivos versionables.

La CLI inicial expondrá `produccion doctor`. Debe validar versión de Python, acceso de escritura al repositorio, presencia del ambiente y configuración opcional de servicios, sin imprimir secretos. La prueba de aceptación del hito es que `uv run produccion doctor` termine correctamente aun sin claves y marque las integraciones externas como no configuradas.

### Hito 2 — Dominio, persistencia y proyectos externos

Separar la identidad del canal del sistema y del video: definir un perfil con
`channel_id` estable, nombre visible, idioma, tono, reglas editoriales y versión.
Cada `project.json` debe registrar `channel_id` y la versión o copia del perfil
utilizado. `CHANNEL_NAME`, disponible en el Hito 1, puede sugerir un nombre al
crear el perfil, pero no sustituye su ID ni determina rutas. Un cambio de nombre
no debe mover archivos ni modificar artefactos aprobados. Probar dos proyectos
asociados a perfiles distintos y el cambio de nombre manteniendo el mismo ID.

Crear los modelos en `src/produccion/domain/models.py`, los estados y transiciones en `src/produccion/domain/states.py`, la disposición de carpetas en `src/produccion/domain/layout.py`, el almacenamiento en `src/produccion/storage/project_store.py` y la bitácora en `src/produccion/storage/event_log.py`.

Implementar `produccion proyecto crear --ruta RUTA --titulo TITULO`, `produccion proyecto estado --ruta RUTA` y `produccion proyecto verificar --ruta RUTA`. `crear` rechazará rutas relativas, no vaciará carpetas existentes y requerirá una opción explícita para inicializar dentro de una carpeta no vacía. Creará la estructura documentada y un `project.json` válido. Toda escritura del manifiesto usará un archivo temporal en la misma carpeta, sincronización y reemplazo atómico. Cada transición agregará un evento JSONL con identificador único.

Este hito termina cuando se puede crear un proyecto bajo `/tmp`, consultar su estado desde un proceso nuevo, repetir la consulta sin cambios y detectar un artefacto registrado que fue borrado manualmente.

### Hito 3 — Plataforma de agentes

Crear `src/produccion/agents/registry.py` para mapear cada ID a sus instrucciones y contrato; `src/produccion/agents/contracts.py` para las entradas y salidas tipadas; y `src/produccion/agents/executor.py` con una interfaz que oculte el proveedor. Implementar un ejecutor simulado determinista para pruebas y un ejecutor OpenAI para uso real. El registro debe fallar si una ruta de instrucciones no existe o si dos agentes comparten ID.

Crear `src/produccion/orchestration/engine.py`. `WorkflowEngine` leerá el manifiesto, calculará acciones habilitadas y aplicará resultados únicamente si corresponden a la etapa y versión vigentes. El Orchestrator no generará el contenido de los especialistas: cargará la instrucción del agente requerido, validará la salida tipada, escribirá el artefacto y solicitará al motor la transición.

El hito se demuestra ejecutando un agente simulado, validando su salida, registrando el artefacto y rechazando una salida inválida sin avanzar el estado.

### Hito 4 — Investigación y Editorial

Implementar las salidas estructuradas de Idea Producer y Research Producer. El Research Brief debe contener las diez secciones exactas de `AGENTS.md`, fuentes y límites. Guardar cada versión sin sobrescribir las anteriores. Al terminar investigación, cambiar a `AWAITING_BRIEF_APPROVAL`.

Agregar `produccion aprobar brief --ruta RUTA` y exigir confirmación explícita en la terminal junto con el hash y la versión que se aprueban. Después implementar Writer y Validator. El diagnóstico del Validator debe conservarse asociado a la versión revisada. El motor ejecutará `REESCRIBIR` o `REPLANTEAR` según el veredicto y bloqueará una cuarta pasada. Un veredicto aprobatorio conduce a `AWAITING_SCRIPT_APPROVAL`; `produccion aprobar guion` registra el segundo checkpoint y abre producción.

Las pruebas cubrirán los tres veredictos, un brief reemplanteado, tres rondas editoriales, una aprobación ligada a una versión obsoleta y la reanudación desde ambos checkpoints.

### Hito 5 — Cortes y audio

Implementación local entregada el 2026-09-06. La regla de 150 líneas físicas por
archivo nuevo se documentó en AGENTS.md; la revisión de archivos preexistentes
más grandes será otro trabajo. `orchestration/audio.py` coordina especialistas,
`agents/script_cutter.py` segmenta, `agents/audio_producer.py` sintetiza mediante
`integrations/elevenlabs.py`. `orchestration/audio_inputs.py` resuelve las entradas
y `audio_consumption.py` presenta/autoriza el lote. `storage/cut_store.py`,
`audio_store.py` y `audio_attempts.py` usan ProjectStore y archivos temporales.
`domain/cuts.py`, `audio.py` y `audio_preflight.py` definen los contratos.

El coordinador emite un reporte tipado calculado desde el estado; no se guarda
otro reporte duplicado por cada corte. El adaptador no procesa MP3: duración real
desconocida se registra como `null`; el estado completo significa archivo recibido.
Las fronteras de actos son metadatos opcionales; su ausencia queda explícita.

Implementar Script Cutter para crear archivos `03_cortes/corte_NNN.txt` y un manifiesto con orden, texto, conteo de palabras y hash. Los cortes deben conservar el texto aprobado; solo pueden decidir fronteras. El manifiesto es la entrada compartida de Audio y Visual.

Crear `src/produccion/integrations/elevenlabs.py`. Antes de consumir el servicio, el adaptador producirá un preflight con número de cortes, caracteres totales, archivos pendientes, voz y modelo configurados. La ejecución real requerirá una aprobación de consumo para ese lote. Cada audio se escribirá primero como temporal y después como `04_audio/corte_NNN.mp3`; solo entonces se registra como completo. Al reanudar, el hash del texto y la configuración de voz deben coincidir para reutilizar un audio.

Mantener operable `herramientas/audio/7_audio_custom.py --carpeta ...` durante la migración. El hito se acepta primero con un cliente falso que simule éxito parcial y reanudación; después, con una prueba real pequeña autorizada por el usuario y sin exponer la clave.

### Trabajo previo independiente — Importación de material externo (diseño)

Actualización de alcance: este diseño se conserva como capacidad adicional
pendiente; no es un requisito para terminar Hito 5. La aceptación remota usa la
prueba técnica documentada en Concrete Steps y no crea ni modifica un proyecto editorial.

Alcance autorizado en esta revisión: diseñar y documentar. Los comandos de esta
sección son interfaces propuestas, todavía inexistentes. Este trabajo no inicia
el Departamento Visual ni autoriza generación de audio.

La entrada conocida es `prueba_proyecto_real/guion/GUION_FINAL_APROBADO.md` y
`prueba_proyecto_real/cortes/corte_001.txt` a `corte_094.txt`. El origen declarado
por el usuario es ChatGPT web; modelo, fecha y revisiones editoriales externas
son desconocidos. El MP3 legado se conserva como evidencia de prueba independiente.

Fase A — Inspección e incorporación documental. Proponer
`produccion proyecto inspeccionar-externo --ruta RUTA`, de solo lectura: inventario
de nombres y hashes, validación UTF-8, secuencia, archivos vacíos y enlaces
simbólicos, extracción de secciones Markdown y comparación por corte. Debe
separar diferencias de formato de diferencias de contenido y presentar las
etiquetas a cámara. Un formato no reconocido genera un diagnóstico, nunca una
extracción silenciosa. La normalización sirve solo para comparar; las copias
conservan bytes y los hashes siempre se calculan sobre los originales.

Proponer después `produccion proyecto incorporar-externo --ruta RUTA --perfil
PERFIL --informe-sha256 HASH`. Usar la raíz que el usuario ya eligió; una raíz
distinta exige que él la indique. El informe revisado fija los archivos exactos.
El perfil requiere un ID estable y nombre proporcionados por el usuario; no hay
perfil localizado en esta revisión y no se inventará uno para el video real.

Conservar `guion/`, `cortes/` y `prueba_elevenlabs/` intactos. Copiar las entradas
a `02_guion/versiones/importacion_v001/`, con los TXT bajo `cortes/` en esa
carpeta de procedencia. Guardar inventario, hashes, etiquetas y discrepancias en
`10_manifiestos/importacion_v001.json`, con una vista Markdown. Registrar los
archivos como producidos por `importacion_externa`, nunca aprobados. Crear el
estado con ProjectStore en IDEA y registrar la incorporación en una transacción
posterior. Los IDs activos editoriales siguen vacíos y los pendientes explican
que se recibió material externo por conciliar. El importador es una herramienta
de archivos, no un nuevo agente editorial.

Fase B — Resolución editorial antes de conectar Audio. El usuario eligió los TXT
como versión vigente de todos los cortes: sus cambios en 12, 61 y 76 se conservan.
El Markdown queda como antecedente, sin sobrescribirlo ni exigir que lo actualice
manualmente. Debe decidir si el corte 1 se mantiene como toma a cámara. Conservar
siempre su ID de origen; cualquier futura renumeración de narración necesita un
mapa explícito hacia esos IDs y dejar la toma humana fuera del lote de TTS.

Los archivos recibidos no incluyen Research Brief ni diagnóstico del Validator.
El contrato actual exige ambos y sus checkpoints: no crear aprobaciones falsas,
briefs sintéticos ni un estado PRODUCTION escrito directamente. La continuación
requiere recuperar esos artefactos externos y validar sus contratos, o recorrer
Investigación/Editorial con el material como antecedente. Si se desea una vía
directa de admisión del guion externo, debe acordarse explícitamente su contrato
con el usuario antes de implementarla; este diseño no concede esa excepción.

Una vez autorizada la versión editorial, producir un TXT de narración revisable
y un mapa a los cortes originales. El texto concatenado de los cortes activos
debe coincidir byte por byte con ese TXT aprobado para cumplir CutManifest.
Las diferencias de formato nunca se resuelven alterando una versión aprobada.

Revisión manual recurrente (diseño, aún no implementado). Permitir que el usuario
revise TXT en una copia de trabajo separada de las versiones aprobadas. Al
registrarla, comparar sus hashes con la revisión base y presentar cambios por
corte, incluidos agregados, eliminados y renumerados. Guardar una nueva versión
con procedencia humana y una vista del guion reconstruida desde los cortes en
orden, sin requerir edición paralela del Markdown. La decisión actual sobre los
TXT resuelve la importación presente; no autoriza automáticamente cambios futuros.

La modificación de un corte después de aprobar el guion produce una revisión
editorial pendiente, que debe seguir la validación y aprobación aplicables antes
de activarse. Mantener el contador por brief aprobado y el límite de tres pasadas;
si ese ciclo ya está agotado, aplicar su salida contractual, sin reiniciarlo para
admitir la edición. No cambiar el texto que Script Cutter recibió como aprobado.
Una modificación directa a un artefacto aprobado sigue siendo un fallo de
integridad; su incorporación como propuesta debe conservar y recuperar primero
la versión base verificable, no recalcular su hash para ocultar el cambio.

Para una revisión aprobada, calcular dependencias por identidad de corte, texto
exacto y configuración de voz. Conservar los MP3 anteriores y marcar los afectados
como no vigentes para esa revisión; nunca sobrescribir ni borrar su historial.
Los audios de cortes sin cambios podrán reutilizarse solo tras verificar archivos,
hashes y procedencia. Un cambio de voz puede afectar a todo el lote. Renumeraciones
requieren un mapa explícito; el nombre de archivo por sí solo no prueba identidad.
Invalidar autorizaciones incompatibles y presentar un nuevo preflight únicamente
para los cortes seleccionados que necesiten síntesis. No generar por editar un TXT.
Si más adelante existen visuales u otros derivados afectados, señalar su revisión
pendiente sin ejecutar departamentos todavía no implementados.

La implementación de revisiones necesitará definir almacenamiento versionado de
TXT y MP3, activación atómica de la nueva revisión y conciliación por corte entre
manifiestos. El almacenamiento actual rechaza sustituciones y no ofrece todavía
esa operación; no basta con quitar sus comprobaciones. Antes de codificarla,
detallar esa migración en el plan y en el contrato de estructura del proyecto.
Aceptación futura: cambiar un solo TXT preserva la versión aprobada y su MP3,
detecta exactamente sus dependencias y no consume red; aprobar la nueva revisión
habilita solo el lote revisado, conserva los audios reutilizables y se recupera
de una interrupción sin duplicar versiones ni llamadas. Probar también cambios
concurrentes, voz distinta, numeración y edición tras la tercera pasada editorial.

Prueba parcial posterior: diseñar una opción `--corte corte_NNN` para preflight
y generación que limite los intentos autorizables conservando los demás como
pendientes. La selección debe formar parte del hash revisado y comprobarse otra
vez al ejecutar. No reutilizar la aprobación del script legado ni presentar su
MP3 como resultado del adaptador nuevo. La llamada futura necesita autorización
de su lote exacto y deberá comprobar reanudación sin otra llamada.

Implementación prevista: `domain/imports.py` para el informe y procedencia,
`imports/inspection.py` para lectura/comparación, `storage/import_store.py` para
copias y registro, e `import_cli.py` para interfaces. Reutilizar ProjectStore,
los hashes y la protección de rutas existentes. Ningún módulo ni archivo nuevo
de pruebas superará 150 líneas; no se requieren nuevas dependencias. La fase B
tendrá su diseño detallado tras resolver las decisiones pendientes.

Aceptación local de fase A: verificar que la inspección no cambie bytes ni cree
estado; detecte cortes faltantes, diferencias reales y etiquetas; rechace enlaces,
rutas fuera de raíz, destino ocupado e informe obsoleto. La incorporación debe
mantener los originales, no abrir producción y sobrevivir a una interrupción
del journal. Repetir el mismo inventario no duplica archivos ni eventos; cambiar
una entrada requiere una nueva inspección. No importar credenciales, `.DS_Store`
ni audios por descubrimiento automático. Probar con fixtures y transportes sin
red, ejecutar `uv run ruff check .` y `uv run pytest -q` desde la raíz del sistema.

### Hito 6 — Producción visual

Implementación de esta revisión: `domain/visual.py` define entrada y plan;
`domain/visual_assets.py` define solicitudes y recursos. `orchestration/visual.py`
conecta los especialistas y comprueba guion/cortes/brief vigentes. Reutiliza la
ejecución recuperable de WorkflowEngine para Visual Producer, sin otra llamada
si una respuesta ya se recibió. `storage/visual_store.py` registra JSON y CSV
juntos, cobertura por corte y manifiestos versionados mediante ProjectStore.
`agents/visual_asset_producer.py` prepara prompts/documentos pendientes y recibe
archivos existentes de `06_visuales/` con origen, fuente/prompt y hash. No busca,
descarga ni genera evidencia; ningún recurso se marca verificado por este rol.

La CLI expondrá `visual planificar --ejecutor simulado|openai`, `visual preparar`,
`visual estado` y `visual registrar`. Planificar no espera audios terminados:
ambos departamentos consumen el mismo manifiesto de cortes. La selección real
requiere `OPENAI_MODEL_VISUAL_PRODUCER`; `OPENAI_MODEL_IMAGE_GENERATOR` continúa
reservado. JSON/CSV registrados son inmutables; el CSV se puede copiar para
edición humana, pero su edición no se importa ni cambia el plan silenciosamente.
Una revisión de plan será una operación futura explícita, no sobrescritura.

Aceptación: cobertura parcial, cortes desconocidos, duplicados, rutas inseguras,
evidencia sin fuente del brief y estados producidos inventados deben fallar sin
avanzar. Cubrir todos los cortes habilita solicitudes pendientes. Registrar un
archivo requiere nombre exacto, hash revisado y procedencia; no altera el plan
ni lo verifica. Repetir plan/preparación/registro conserva bytes. Probar también
respuesta guardada tras fallo de persistencia, journal, entrada modificada,
separación real/simulado y comandos en procesos nuevos. Suite sin red, Ruff y
máximo 150 líneas por archivo nuevo. El Hito 7 no se implementa en esta revisión.

Implementar el contrato del plan visual con identificador, cortes, acto, nombre, función, descripción, tipo, movimiento, dato, fuente y estado. Guardar JSON como representación canónica y CSV como vista editable. El validador debe comprobar que cada corte está cubierto, que los identificadores y nombres son únicos y que las piezas de evidencia incluyen procedencia.

Visual Asset Producer deberá trabajar desde el plan aprobado y registrar para cada recurso su generador u origen, prompt o fuente, hash, ruta y estado. La integración concreta de generación puede ser intercambiable; cuando no exista una integración disponible, el sistema entrega prompts y marca esos recursos como pendientes sin afirmar que existen.

El hito termina con un plan simulado de varios cortes donde una cobertura incompleta falla y una cobertura total habilita el trabajo visual.

### Hito 7 — Contenido Humano, Música y YouTube

Implementación acordada en esta revisión. Los cuatro especialistas usarán contratos
propios y el ejecutor recuperable ya integrado. Cada uno tendrá un modelo exacto
independiente en `.env_modelos`: Host Segments Writer, Music Producer, Packaging
Producer y Metadata Producer. La simulación seguirá siendo la opción inicial;
ningún comando seleccionará el modo real por presencia de credenciales.

Host Segments Writer entregará intro, outro y cero o más apariciones intermedias.
Cada segmento separa el texto hablado —fuente exacta para GeminiFlow o grabación—
de tono, encuadre, gesto y ambiente. La vista humana combinará ambos sin duplicar
ni reescribir el diálogo. Intro y outro usan IDs propios y no pertenecen a
`cut_ids`; cada aparición intermedia usa `camara_NNN` y se liga a cortes existentes.
Los MP4 objetivo se registran pendientes: producir el texto no afirma que exista
un video ni invoca GeminiFlow.

Music Producer dividirá todos los cortes, en orden y una sola vez, entre escenas
`escena_NNN`. Cada límite responderá a un cambio narrativo, emocional o argumental;
por escena registrará título, función narrativa, intención musical, energía, tempo,
instrumentación, atmósfera, términos/filtros de búsqueda, elementos a evitar,
transición, nivel bajo la voz y continuidad bajo intro/outro. El sistema construirá una tabla vacía
para pista, artista, enlace y atribución. El modelo no buscará, descargará ni
elegirá música; ninguna pista aparecerá seleccionada.

Packaging Producer generará una promesa central, una pareja principal de título
y miniatura y hasta cuatro alternativas. Título y texto de miniatura deben aportar
información distinta y defenderse con el guion/brief. Si aún no hay recurso visual,
la miniatura queda especificada y pendiente, sin archivo ficticio. La opción
principal será la referencia de trabajo de Metadata Producer; esto no crea un
tercer checkpoint ni registra selección humana. El usuario conservará la decisión
final durante el handoff.

Metadata Producer recibirá el empaque vigente y preparará descripción, hashtags,
etiquetas y notas de carga. Como aún no existe edición final ni tiempos aportados,
`chapters` debe quedar vacío; nunca inventará timestamps. Ningún comando publica,
programa o autentica contra YouTube.

Los artefactos canónicos y vistas de lectura vivirán bajo `08_conductor/`,
`07_musica/` y `09_empaque_youtube/`. Sus envolturas conservarán proyecto,
solicitud, agente, ejecutor, modelo, contrato e instrucciones; `project.json`
guardará IDs activos y pendientes humanos. Los originales serán inmutables y
repetir una ejecución compatible conservará bytes y revisión.

Aceptación local: rechazar segmentos intermedios con cortes inexistentes, IDs
duplicados o intro/outro numerados como cortes; rechazar escenas discontinuas,
solapados o sin cobertura; rechazar títulos/miniaturas repetitivos, capítulos sin
tiempos y salidas que afirmen archivos producidos. Probar respuesta guardada,
journal, entradas/instrucciones obsoletas, mezcla real/simulado y procesos nuevos
sin red. Las vistas deben ser legibles y no contener credenciales. Ruff y toda la
suite pasan; cada archivo nuevo de código o pruebas permanece bajo 150 líneas.
Hito 8 no se inicia en esta revisión.

Implementar contratos independientes para Host Segments Writer, Music Producer, Packaging Producer y Metadata Producer. Las tomas del conductor se separan de los cortes de narración. La guía musical describe título, función narrativa, intención, energía, tempo aproximado y términos de búsqueda por escena; el usuario registra la pista finalmente elegida. Packaging produce propuestas coordinadas de título y miniatura. Metadata produce descripción, capítulos cuando existan tiempos, hashtags y etiquetas, pero ningún comando publica en YouTube.

Cada salida tendrá manifiesto, procedencia, versión y estado. La aceptación comprueba que ninguna pista inexistente ni toma no seleccionada se marque como terminada y que intro y outro no alteren la numeración de cortes.

### Hito 8 — Control y Entrega

Implementar Production Validator como reglas deterministas más diagnósticos estructurados: presencia de aprobaciones, coincidencia entre cortes y audios, cobertura visual, archivos reales, hashes válidos, inventarios y lista explícita de pendientes humanos. Production Packager solo se ejecuta tras un veredicto aprobatorio.

El paquete `READY_FOR_EDIT` debe construirse en una carpeta temporal hermana y renombrarse al terminar. Debe contener copias organizadas o enlaces documentados según la política que se decida durante el hito, un inventario con hashes, instrucciones para iMovie y pendientes humanos. Nunca incluirá borradores ni credenciales.

El hito se acepta eliminando deliberadamente un archivo requerido para observar un fallo claro y restaurándolo para producir un paquete reproducible.

### Hito 9 — Recorrido completo y operación

Ejecutar el flujo completo con servicios simulados sobre una ruta temporal y guardar una transcripción corta de la demostración. Ejecutar después un proyecto piloto real elegido por el usuario, deteniéndose en los checkpoints y en cualquier consumo externo que necesite aprobación. Documentar instalación, configuración, comandos, recuperación y mantenimiento en `README.md` o en la documentación operativa que ya corresponda.

Cerrar el hito únicamente cuando un proceso nuevo pueda abrir el proyecto piloto desde `project.json`, explicar su estado y continuar desde el primer pendiente. Actualizar `Outcomes & Retrospective` y marcar el plan completo.

## Concrete Steps

Hito 8, después de completar las salidas canónicas de producción:

    uv run produccion control validar --ruta RUTA
    uv run produccion entrega preparar --ruta RUTA
    uv run produccion proyecto verificar --ruta RUTA

El primer comando guarda un veredicto estructurado si está listo. El segundo copia
solo artefactos vigentes a `READY_FOR_EDIT`, incluye inventario e instrucciones y
transiciona la etapa. Los aportes externos `pending` aparecen en el inventario sin
bloquear ni crear archivos ficticios. Para la prueba de corrupción, retirar
temporalmente un archivo registrado, observar `BLOCKED` y restaurar exactamente
sus bytes; no editar `project.json` ni sustituir hashes manualmente.

Hito 7, sobre un proyecto simulado con guion aprobado y cortes existentes:

    uv run produccion humano generar --ruta RUTA --ejecutor simulado
    uv run produccion musica generar --ruta RUTA --ejecutor simulado
    uv run produccion youtube empaque --ruta RUTA --ejecutor simulado
    uv run produccion youtube metadatos --ruta RUTA --ejecutor simulado
    uv run produccion proyecto verificar --ruta RUTA

Se esperan cuatro JSON canónicos y cuatro vistas Markdown; MP4, pistas y miniatura
siguen pendientes, y capítulos es una lista vacía. Repetir los comandos conserva
bytes. `--ejecutor openai` requiere su clave/modelo y puede consumir la API; no
se usó en la aceptación. Para recibir archivos ya colocados bajo la raíz:

    uv run produccion humano registrar --ruta RUTA --recibo RECIBO.json
    uv run produccion musica registrar --ruta RUTA --recibo RECIBO.json
    uv run produccion youtube registrar-miniatura --ruta RUTA --recibo RECIBO.json

El recibo contiene artefacto, SHA-256, origen y actor; una pista añade enlace y
atribución. Los esquemas y rutas están en README. Una interrupción se recupera
con `proyecto recuperar`; no crear otro recibo para eludir un conflicto.

Aceptación reproducible, sin red:

    uv run ruff check .
    uv run pytest -q
    uv run produccion doctor
    uv run produccion agente listar

Hito 6, desde la raíz del sistema, sobre un proyecto simulado con guion aprobado
y cortes existentes (sustituir RUTA por la raíz absoluta elegida):

    uv run produccion visual planificar --ruta RUTA --ejecutor simulado
    uv run produccion visual preparar --ruta RUTA
    uv run produccion visual estado --ruta RUTA
    uv run produccion proyecto verificar --ruta RUTA

Se esperan plan JSON/CSV, cobertura completa, prompts/fuentes en el manifiesto
de recursos y ningún archivo de imagen inventado. Repetir conserva revisión y
bytes. En un proyecto real, `--ejecutor openai` consume el modelo de planificación;
no se ejecutó en esta aceptación. `visual registrar --ruta RUTA --recibo RUTA_JSON`
admite archivos ya colocados bajo `06_visuales/` con su nombre exacto y recibo
revisado. El esquema y ejemplo están en README; no certifica calidad visual.

Demostración reproducible sin red:

    uv run pytest -q tests/test_visual_cli.py
    uv run ruff check .
    uv run pytest -q

Prueba final del Hito 5 (un único corte, ejecución explícita con costo). Desde la
raíz del sistema, ejecutar el adaptador nuevo con el TXT que el usuario ya revisó:

    uv run python herramientas/audio/probar_adaptador.py --entrada /ruta/local/produccion/prueba_proyecto_real/cortes/corte_025.txt --salida /ruta/local/produccion/prueba_proyecto_real/prueba_adaptador_motor --por usuario --interrumpir-tras-respuesta

Confirmar el preflight de un solo corte. La salida esperada es respuesta guardada
e interrupción antes de publicar. Repetir en otro proceso sin
`--interrumpir-tras-respuesta`: debe recuperar el MP3 sin llamada. Una tercera
ejecución debe conservar bytes del manifiesto y MP3. Si falta respuesta, no
reintentar automáticamente ni crear otra carpeta para eludir el intento incierto.
El resultado es un diagnóstico de integración, no un proyecto editorial.

Todos los comandos siguientes se ejecutan desde `/ruta/local/produccion`.

Preparar y revisar el ambiente:

    uv sync
    uv run python --version
    uv run produccion doctor

La versión esperada de Python comienza con `3.11`. `doctor` debe distinguir `ok`, `opcional no configurado` y `error`; la ausencia de claves no debe causar error para operaciones locales.

Ejecutar calidad y pruebas durante cada hito:

    uv run ruff check .
    uv run pytest

Crear un proyecto de demostración local:

    DEMO_ROOT=/tmp/produccion-demo
    uv run produccion canal crear --archivo /tmp/produccion-canal-demo.json --nombre "Canal demo"
    uv run produccion proyecto crear --ruta "$DEMO_ROOT" --titulo "Demo del motor" --perfil /tmp/produccion-canal-demo.json
    uv run produccion proyecto estado --ruta "$DEMO_ROOT"
    uv run produccion proyecto verificar --ruta "$DEMO_ROOT"

Desde el Hito 3 está disponible la opción `--ejecutor simulado|openai`. La suite automatizada usará siempre el ejecutor simulado. Las llamadas reales requerirán las variables de entorno documentadas y nunca formarán parte de la ejecución predeterminada de pytest.

Desde el Hito 4, iniciar Idea Producer con un JSON de entrada que contenga `ideas` (lista no vacía) y `audience_context` (texto). Guardarlo como `entrada.json` en la ruta del video elegida para la demostración. Reemplazar los marcadores de hash por los valores que imprime cada checkpoint; la CLI pide además confirmación humana. El recorrido de Investigación/Editorial es:

    uv run produccion agente ejecutar --ruta "$DEMO_ROOT" --id idea_producer --entrada "$DEMO_ROOT/entrada.json" --ejecutor simulado
    uv run produccion ejecutar --ruta "$DEMO_ROOT" --hasta-checkpoint
    uv run produccion aprobar brief --ruta "$DEMO_ROOT" --version 1 --sha256 HASH_DEL_BRIEF
    uv run produccion ejecutar --ruta "$DEMO_ROOT" --hasta-checkpoint
    uv run produccion aprobar guion --ruta "$DEMO_ROOT" --version 1 --sha256 HASH_DEL_GUION
    uv run produccion proyecto verificar --ruta "$DEMO_ROOT"

Desde el Hito 5, continuar localmente después de aprobar el guion:

    uv run produccion ejecutar --ruta "$DEMO_ROOT"
    uv run produccion audio preflight --ruta "$DEMO_ROOT" --sintetizador simulado
    uv run produccion audio generar --ruta "$DEMO_ROOT" --sintetizador simulado
    uv run produccion proyecto verificar --ruta "$DEMO_ROOT"

`ejecutar` delega los cortes al Departamento de Audio sin invocar modelos. La
simulación produce MP3 silenciosos de prueba y se reserva para proyectos simulados.
En un proyecto real, elegir `--sintetizador elevenlabs`; se requiere configuración
en `.env` y confirmación interactiva del lote antes de la primera llamada.
Repetir `audio generar` conserva los archivos terminados. Para un corte incierto,
usar `--reintentar-corte corte_002` y confirmar el nuevo intento real después de
revisarlo. La autorización anterior conserva los cortes aún no intentados.

El proyecto permanece en PRODUCTION después de Audio y Visual. El resto de
producción y el paso a READY_FOR_EDIT corresponden a los hitos 7–8, aún pendientes.

La salida debe nombrar la etapa anterior, la transición, los archivos creados y el siguiente paso. Ningún comando debe imprimir secretos ni presentar como creado un archivo ausente.

## Validation and Acceptance

La capacidad se acepta cuando se cumplen todos estos comportamientos:

1. Una ruta relativa se rechaza y una ruta absoluta autorizada produce exactamente la estructura de `arquitectura/estructura_proyecto.md`.
2. `project.json` sobrevive a procesos distintos, valida su propio esquema y nunca contiene rutas de artefactos fuera de la raíz del video.
3. Una interrupción después de escribir un artefacto no lo duplica ni avanza el estado sin registro.
4. Investigación no puede iniciar Writer sin la aprobación del brief; producción no puede iniciar sin la aprobación del guion.
5. Writer y Validator no exceden tres pasadas y cada veredicto conduce a la transición documentada.
6. Cada salida de agente se valida contra un contrato antes de persistirse.
7. Audio y Visual consumen el mismo manifiesto de cortes; todos los IDs usan tres dígitos y la cobertura visual incluye todos los cortes.
8. Un archivo requerido o declarado producido/aprobado que falta impide el
   veredicto final y aparece con ruta y responsable; un aporte externo declarado
   pendiente no se inventa y no bloquea por sí solo.
9. `READY_FOR_EDIT` contiene únicamente artefactos aprobados, un inventario verificable e instrucciones para el usuario.
10. No existe código que edite en iMovie, descargue música por decisión propia o publique en YouTube.

La evidencia final es `uv run ruff check .` sin errores, 244 pruebas aprobadas,
una demostración simulada y el piloto real en `READY_FOR_EDIT`. Las integraciones
reales se ejecutaron de forma explícita y separada porque consumen servicios
externos.

## Idempotence and Recovery

Implementado en el Hito 2: `.project.pending.json` contiene la transacción antes de
modificar el manifiesto. `produccion proyecto recuperar --ruta RUTA` completa el
manifiesto y el evento bajo `.project.lock`, sin repetir una revisión ya aplicada.
La cola parcial del JSONL solo se sustituye cuando coincide con el evento del
journal; de otro modo se conserva y se reporta el conflicto. La bitácora guarda
el hash del manifiesto para detectar ediciones manuales. `estado` y `verificar`
son lecturas y reportan transacciones pendientes sin recuperarlas. Los temporales
anteriores al journal no se importan. La implementación requiere filesystem local
con bloqueo POSIX; no es un protocolo distribuido.

Los comandos de lectura son siempre seguros de repetir. La creación de un proyecto debe detectar `project.json`: si es válido, muestra el estado y no reinicializa; si la carpeta está ocupada sin manifiesto, se detiene. Las versiones se escriben en archivos nuevos y nunca sobrescriben una versión aprobada.

`ProjectStore` usará reemplazo atómico para impedir manifiestos truncados. Antes de una transición, comprobará una revisión o hash esperado para evitar que dos procesos apliquen el mismo resultado. `EventLog` asignará un ID único a cada intento; reintentar el mismo ID no agregará un segundo evento.

Las llamadas con costo usarán una clave de idempotencia derivada de proyecto, agente, versión de entrada, configuración y número de tarea. Si una respuesta llegó pero falló el registro local, la recuperación buscará el archivo temporal y el evento de intento antes de llamar nuevamente al proveedor. Si no puede probar que el resultado existe, marcará la tarea `UNKNOWN_EXTERNAL_RESULT` y pedirá una decisión específica, sin consumir de nuevo automáticamente.

`READY_FOR_EDIT` se construye fuera de su destino definitivo y se publica mediante
renombrado. Una ejecución incompleta deja una carpeta temporal identificable que
el verificador continúa cuando coincide o reporta para revisión cuando diverge.
Ninguna recuperación borra originales aprobados ni contenido desconocido.

## Artifacts and Notes

Prototipos visuales del piloto, 2026-09-07:

    visual_003                   narrativa; OpenAI Image API; PNG 2048x1152
    visual_008                   explicación; Matplotlib; PNG 1920x1080
    visual_014                   evidencia; PDF oficial + Pillow; PNG 1920x1080
    manifiesto                   visuales_v000201; 3 recibidos, 0 verificados
    fuente documental            IP_25_1085_EN.pdf; SHA-256 conservado en recibo
    dependencias                 Pillow/Matplotlib solo en .venv y archivos de lock
    uv run ruff check .          All checks passed!
    uv run pytest -q             225 passed in 50.60s
    consumo externo              una imagen narrativa; una descarga documental

Plan Visual v7 del piloto, 2026-09-07:

    artefacto                     05_plan_visual/plan_visual_v007.json
    cobertura                     35/35; un recurso exacto por corte
    familias                      11 narrativa; 12 evidencia; 12 explicación
    agrupaciones                  ninguna; opción válida por alineación semántica
    revisión                      aprobada; intento 3/3, no habrá cuarto intento
    procedencia                   cada evidencia demostrable por su única fuente
    integridad del proyecto       0 errores; 35 recursos pendientes
    producción de imágenes        ninguna

Producción completa del Plan Visual v7, 2026-09-07:

    recursos recibidos            35/35; manifiesto visuales_v000236
    recursos verificados          35/35; revisión independiente completa
    narrativas                    11/11; OpenAI Images API, prompts persistidos
    explicativos                  12/12; Matplotlib/Pillow, specs persistidas
    evidencia                     12/12; fuentes oficiales, URL y hashes
    PDF documental                pypdfium2 dentro de .venv; páginas desde uno
    rechazados preservados        seis recortes v1 y cuatro capturas inválidas
    uv run ruff check .           All checks passed!
    uv run pytest -q              233 passed in 52.02s
    proyecto verificar            0 errores; 0 artefactos pendientes

Endurecimiento de producción visual, 2026-09-07:

    esquema de recursos           v3; lectura histórica de v2 conservada
    Escena realista               narrative_generation
    Visual explicativo            deterministic_render
    Evidencia real                source_only
    revisión independiente        controles específicos por cada vía
    piloto                        0 errores; 35 pendientes; Plan v4 obsoleto
    siguiente acción              visual_producer, sin ejecución automática
    uv run ruff check .           All checks passed!
    uv run pytest -q              221 passed in 44.09s
    consumo externo               ninguno

Demostración local del Hito 9, 2026-09-07:

    raíz                         demo_hito9/video
    flujo                        IDEA -> dos checkpoints -> PRODUCTION -> READY_FOR_EDIT
    revisión final               18
    integridad                   0 errores
    paquete                      21 archivos
    pendientes humanos           5; no bloqueantes
    acciones automáticas         []
    repetición                   project.json e inventario con hashes idénticos
    uv run ruff check .          All checks passed!
    uv run pytest -q             186 passed in 33.44s
    consumo externo              ninguno

Evidencia: `demo_hito9/TRANSCRIPCION.md`. El piloto real y el cierre completo del
ExecPlan permanecen pendientes.

Estado del piloto real:

    raíz                         piloto_real_hito9/video
    etapa                        PRODUCTION; revisión 96
    Idea Producer                real, registrado
    Research Producer            real; brief_v001 registrado
    acceso modelo                gpt-5.6-sol verificado sin mostrar la clave
    diagnóstico seguro           HTTP 400 invalid_json_schema registrado
    corrección local             formato uri retirado; URL HTTP aún validada
    verificación proyecto        0 errores; 0 artefactos pendientes
    checkpoint Brief             aprobado; versión y hash registrados
    ciclo editorial              1; pasada 1/3
    Writer                       real; guion_v002 registrado
    Validator                    APROBADO; pasada 2/3
    diagnóstico                  diagnostico_v002 registrado
    checkpoint Guion             aprobado; versión y hash registrados
    Script Cutter                42 TXT; cortes_v002 registrado
    Audio                         AUDIO_COMPLETE; 42/42 MP3
    lote Audio                    10,867 caracteres; autorizado y completado
    duración real medida          11:33.8; no persistida todavía
    narración continua            v002; 11:33.801; stream_copy
    FFmpeg                        7.1 dentro de .venv
    validación                    Ruff; 198 pruebas
    Plan Visual                   v1; 35 recursos; cobertura 42/42
    recursos visuales             0/35; pendientes
    uv run ruff check .          All checks passed!
    uv run pytest -q             192 passed in 33.23s

Aceptación local del Hito 8, 2026-09-07 00:34Z:

    uv run ruff check .          All checks passed!
    uv run pytest -q             186 passed in 33.68s
    doctor                       OpenAI/ElevenLabs presentes; conexión no verificada
    catálogo                     19 roles integrados/coordinados; 0 pendientes Hito 8
    demostración CLI             Control + Entrega; procesos nuevos; red bloqueada
    corrupción                   TXT requerido ausente -> BLOCKED; restaurado -> READY
    pendientes externos          visuales, GeminiFlow, pistas y miniatura no bloquean
    recuperación                 paquete publicado y temporal parcial reutilizados
    repetición                   mismos bytes de project.json y READY_FOR_EDIT
    consumo externo              ninguno

Se añadieron diez pruebas respecto del cierre del Hito 7. Cubren contratos
cruzados, archivos faltantes, pendientes externos, inventario y hashes, destino
divergente, dos ventanas de recuperación, CLI sin red y repetición byte estable.
Los seis módulos nuevos y tres archivos de pruebas permanecen bajo 150 líneas.
No hay dependencias ni modelos nuevos; Control y Entrega son locales.

Aceptación local del Hito 7, 2026-09-07 00:19Z:

    uv run ruff check .          All checks passed!
    uv run pytest -q             176 passed in 27.26s
    doctor                       modelos presentes; OPENAI_API_KEY opcional ausente
    catálogo                     17 roles integrados/coordinados; 2 pendientes Hito 8
    demostración CLI             cuatro especialistas; procesos nuevos; red bloqueada
    segmentos                    intro + cámara + outro; MP4 pendientes
    música                       3/3 cortes cubiertos; pistas y tabla pendientes
    YouTube                      propuestas/metadatos; miniatura/capítulos pendientes
    repetición                   mismos bytes de project.json; cero llamadas nuevas
    consumo externo              ninguno

Se añadieron 33 pruebas respecto del cierre del Hito 6. Cubren contratos, textos
literales, numeración, cobertura musical, empaque, capítulos, procedencia, aportes,
hashes, enlaces simbólicos, atribución, aislamiento de modo, respuesta guardada,
journal, proveedor interceptado y CLI independiente. Los ocho módulos nuevos y
cinco archivos de pruebas permanecen bajo 150 líneas. No hay dependencias nuevas
ni IDs de modelos codificados en Python.

Aceptación local del Hito 6, 2026-09-06 23:56Z:

    uv run ruff check .          All checks passed!
    uv run pytest -q             143 passed in 17.51s
    demostración CLI            procesos nuevos, conexiones explícitamente bloqueadas
    cobertura                   tres cortes, dos recursos; 3/3 cubiertos
    producción visual           0/2 imágenes; pendientes y prompts reales en manifiesto
    repetición                  mismos bytes de project.json, sin llamadas adicionales
    artefactos                  JSON/CSV plan + manifiestos visuales versionados
    archivos nuevos             siete módulos; cinco archivos de pruebas; todos <=150 líneas
    consumo remoto              ninguno; adaptador OpenAI interceptado en pruebas

Las 36 pruebas añadidas cubren cobertura, rutas, duplicados, fuentes, estados
inventados, configuración, fórmulas CSV, recepción, hashes, procedencia, mezcla de
modos, entradas obsoletas, respuesta guardada, journal y ejecución CLI independiente.
El registro no aprueba recursos y nunca abre READY_FOR_EDIT. No hay dependencias nuevas.

Cierre técnico del Hito 5, 2026-09-06 23:38Z:

    uv run ruff check .          All checks passed!
    uv run pytest -q             107 passed
    adaptador                   ElevenLabsSynthesizer (implementación nueva)
    entrada                     corte_025.txt original; 101 caracteres literales
    llamada remota              un intento, una autorización, respuesta completa
    recuperación                segundo proceso, conexiones de red bloqueadas
    repetición                  tercer proceso, mismos bytes de manifiesto y MP3
    resultado                   MP3 mono, 44.1 kHz, 192 kbps; 127312 bytes
    duración medida con afinfo  estimada en 5.276735 s

Evidencia persistente en `prueba_proyecto_real/prueba_adaptador_motor/`:
`10_manifiestos/prueba_adaptador.json`, intento y
`04_audio/corte_001.mp3`. El corte técnico 001 corresponde al TXT original 025;
el manifiesto conserva ruta y hash de origen. SHA-256 del MP3:
`fead9887e272b6a29c4b2a5aa5fdc7534002e64e7c558c6893d626bd45881c7d`.
Se comprobó que la clave no aparece en ningún archivo de la prueba. No existe
`project.json` en el diagnóstico, ni se crearon aprobaciones editoriales ficticias.

Archivos nuevos: `diagnostics/audio_probe.py` (136 líneas),
`herramientas/audio/probar_adaptador.py` (47), `tests/test_audio_probe.py` (117)
y el inicializador del paquete. Los 11 casos nuevos cubren denegación, recuperación,
repetición, resultado incierto, modificación de texto/voz/audio, tamaño máximo,
edición concurrente y conservación de archivos preexistentes. Ninguna prueba
predeterminada usa red; la llamada real se ejecutó mediante la herramienta manual.

Smoke test real de ElevenLabs, 2026-09-06 23:21Z:

    entrada                     prueba_elevenlabs/corte_025.txt
    consumo presentado          100 caracteres; confirmación manual `s`
    resultado                   prueba_elevenlabs/corte_25.mp3; 136045 bytes
    formato                     MP3 mono, 44.1 kHz, 192 kbps
    duración estimada           5.668571 s
    SHA-256                     82308ad32acba9950597899c85b42d0fa5beaca9f42ea64fdff64149b11bdbdf

La prueba usó el argumento manual `--carpeta` del script legado y variables del
sistema sin imprimir secretos. Confirma conectividad y síntesis, pero no valida
todavía los manifiestos ni la recuperación del adaptador nuevo. El usuario debe
escuchar el archivo para aceptar pronunciación y calidad. El usuario lo escuchó
y aprobó explícitamente a las 23:23Z.

Configuración de modelos, 2026-09-06 23:02Z:

    uv run ruff check .          All checks passed!
    uv run pytest -q             96 passed
    produccion doctor            ElevenLabs configurado; conexión no verificada
    búsqueda en src/produccion   ningún ID gpt-* ni eleven_* en Python
    archivos locales             .env para secretos; .env_modelos para modelos

No se llamó a OpenAI ni ElevenLabs. `.env_modelos.example` documenta las variables
sin fijar valores; `.env_modelos` está ignorado y conserva la selección local.

Evidencia del Hito 5 local, 2026-09-06 22:30Z:

    uv run ruff check .          All checks passed!
    uv run pytest -q             95 passed
    Demo CLI con audio          PRODUCTION; dos aprobaciones editoriales de prueba
    proyecto verificar          0 errores
    repetir audio generar       mismos bytes de project.json, sin nuevas llamadas
    /usr/bin/afinfo (simulado)   MP3 44.1 kHz, duración estimada 0.521667 s
    archivos nuevos             todos <=150 líneas físicas

La CLI se ejecutó desde `/tmp` con `.venv/bin/python -m produccion` en procesos
independientes, desde creación del canal hasta generación simulada y verificación.
El proyecto y el MP3 de inspección fueron temporales y se eliminaron al terminar.
Las únicas confirmaciones usadas fueron sobre material de prueba. `doctor`:
ambiente local correcto; OpenAI y ElevenLabs opcionales no configurados.

Evidencia del Hito 4, 2026-09-06 17:04Z:

    uv run ruff check .          All checks passed!
    uv run pytest                66 passed
    ejecutar tras Idea          AWAITING_BRIEF_APPROVAL, revisión 2
    aprobar brief + ejecutar    AWAITING_SCRIPT_APPROVAL, revisión 5
    aprobar guion               PRODUCTION, revisión 6; 2 aprobaciones
    proyecto verificar          0 errores

La prueba CLI usó una carpeta temporal en `/tmp`, procesos independientes y
confirmaciones `y` sobre contenido marcado SIMULACIÓN. La carpeta se eliminó al
terminar. Código nuevo: `orchestration/departments.py`, `workflow_cli.py` y
`tests/test_editorial.py`; se ampliaron engine, contratos, ejecutores y guards de
almacenamiento. No se agregaron dependencias.

Evidencia del Hito 3, 2026-09-06 03:49Z:

    uv run ruff check .               All checks passed!
    uv run pytest                     53 passed
    agente acciones (IDEA)            idea_producer, revisión 0
    agente ejecutar (simulado)        RESEARCH, revisión 1, un artefacto
    proyecto verificar                0 errores
    agente ejecutar (repetido)        mismos bytes de project.json

Código nuevo: `agents/{contracts,registry,executor,openai_executor}.py`,
`orchestration/engine.py`, `agent_cli.py` y `tests/test_agents.py`.
`TaskRecord` conserva procedencia del ejecutor y hashes; `Transaction` admite
archivos generados. No se instalaron nuevas dependencias. La documentación del
adaptador se contrastó con las firmas locales del SDK y las páginas oficiales
de Agents SDK y Structured Outputs indicadas en `README.md`.

Evidencia del Hito 2, 2026-09-06 03:35Z:

    uv run ruff check .               All checks passed!
    uv run pytest                     35 passed
    proyecto crear                    IDEA, revisión 0, perfil v1
    proyecto verificar                0 errores, 0 artefactos pendientes
    crear de nuevo / renombrar canal   project.json conserva los mismos bytes

Los comandos de la demostración se ejecutaron en procesos independientes mediante
`.venv/bin/python -m produccion`, en una carpeta temporal eliminada al terminar.
Código nuevo: `domain/{models,states,layout}.py`,
`storage/{files,channel_store,project_store,event_log}.py`, `project_cli.py` y
`tests/test_projects.py`. `README.md` incluye uso y recuperación.

Evidencia del Hito 1, 2026-09-06 03:17Z:

    uv sync --locked              Audited 55 packages
    uv run ruff check .           All checks passed!
    uv run pytest                 8 passed
    uv run produccion doctor      Python, ambiente y repositorio: ok
                                  OpenAI y ElevenLabs: opcional no configurado

Archivos implementados: `pyproject.toml`, `uv.lock`, `.python-version`, `.gitignore`, `.env.example`, `README.md`, `src/produccion/{__init__,__main__,cli,config,doctor}.py` y `tests/test_doctor.py`.

Evidencia existente al redactar el plan:

    .venv/pyvenv.cfg       ambiente Python 3.11.3 creado por uv
    herramientas/audio/7_audio_custom.py
                            herramienta manual funcional de ElevenLabs
    arquitectura/estructura_proyecto.md
                            contrato de rutas y nombres por video
    arquitectura/flujo_produccion.md
                            orden y convergencia de departamentos

Aquí se agregarán únicamente salidas breves de demostraciones, fallas inesperadas relevantes y decisiones respaldadas por prototipos.

## Interfaces and Dependencies

Desde el Hito 7, `Hito7Coordinator.payload(state, role)` resuelve ProductionInput,
PackagingInput o MetadataInput desde artefactos vigentes; `validate` aplica los
contratos de HostOutput, MusicOutput, PackagingOutput y MetadataOutput. Engine
los ejecuta como roles de modelo recuperables y `Hito7Store.accept` guarda JSON,
vista, IDs activos y pendientes. `ContributionStore.register(root, receipt,
expected_kind)` recibe `ContributionReceipt` para `host_video`, `music_track` o
`youtube_thumbnail`. ProjectState añade `active_host_segments_id`,
`active_music_id`, `active_packaging_id` y `active_metadata_id` opcionales para
mantener compatibilidad con proyectos anteriores. Los cuatro contratos son v2.

Desde el Hito 6, `VisualCoordinator.payload(state)` resuelve VisualInput y
`validate(state, output)` comprueba VisualPlan. WorkflowEngine ejecuta
`visual_producer` con intentos recuperables; `visual_asset_producer` delega a
`VisualCoordinator.prepare(root)`, sin modelos ni red. `register(root, receipt)`
recibe un VisualReceipt; `report(root)` devuelve CoordinationOutput calculado.
`VisualStore` guarda planes y versiones VisualAssets mediante ProjectStore.
ProjectState incorpora `active_visual_plan_id` y `active_visual_assets_id`, ambos
opcionales para conservar lectura de proyectos anteriores. El esquema de los dos
roles visuales se elevó a contrato 2; no cambió el catálogo de 19 roles.

La revisión visual posterior usa Visual Assets schema v3 y contratos 9/8. Cada
recurso persiste exactamente una vía: `narrative_generation` con prompt y recibo
generado; `deterministic_render` con especificación, renderer y sin prompt; o
`source_only` con URL exacta y sin generación. Schema v2 continúa legible para
auditoría histórica. VisualReviewChecks añade controles específicos de texto y
datos generados, interfaces/documentos falsos, sobriedad y composición
determinística. Un cambio de instrucciones vuelve accionable un plan obsoleto aun
si conserva un manifiesto anterior; aceptar el plan nuevo despeja únicamente el
puntero activo de recursos, no borra artefactos históricos.

Al terminar el Hito 3 deben existir, como mínimo, estas interfaces conceptuales. Los nombres pueden ajustarse solo si el cambio se registra y conserva el contrato.

En `src/produccion/domain/states.py`:

    class WorkflowState(str, Enum): ...
    def allowed_transitions(state: WorkflowState) -> set[WorkflowState]: ...

En `src/produccion/domain/models.py`:

    class ProjectState(BaseModel):
        project_id: UUID
        title: str
        root: Path
        stage: WorkflowState
        revision: int
        artifacts: dict[str, ArtifactRecord]
        approvals: list[ApprovalRecord]
        tasks: dict[str, TaskRecord]

    class ArtifactRecord(BaseModel): ...
    class ApprovalRecord(BaseModel): ...
    class TaskRecord(BaseModel): ...

En `src/produccion/storage/project_store.py`:

    class ProjectStore:
        def load(self, root: Path) -> ProjectState: ...
        def create(self, state: ProjectState, *, allow_nonempty: bool = False) -> ProjectState: ...
        def save(self, state: ProjectState, expected_revision: int, generated_files: dict[str, str] | None = None) -> ProjectState: ...
        def verify(self, root: Path) -> tuple[ProjectState, list[str]]: ...
        def recover(self, root: Path) -> ProjectState: ...

En `src/produccion/agents/executor.py`:

    class AgentExecutor(Protocol):
        name: str
        model: str | None
        def run(self, request: AgentRequest) -> AgentResult: ...

En `src/produccion/orchestration/engine.py`:

    class WorkflowEngine:
        def next_actions(self, project: ProjectState) -> list[Action]: ...
        def apply_result(self, project: ProjectState, request: AgentRequest, result: AgentResult) -> ProjectState: ...
        def prepare(self, project: ProjectState, agent_id: str, payload: dict, executor: AgentExecutor) -> AgentRequest: ...
        def run(self, root: Path, agent_id: str, payload: dict, executor: AgentExecutor, *, retry: bool = False) -> ProjectState: ...

Desde el Hito 4, `WorkflowEngine.record_approval(root, checkpoint, version, sha256,
approved_by, expected_revision)` guarda una aprobación exacta y
`advance(root, executor)` continúa hasta un checkpoint o producción.
`ResearchInput`, `WriterInput` y `ValidatorInput` definen las entradas resueltas
por `InvestigationCoordinator` y `EditorialCoordinator`. `ResearchOutput` v2
contiene fuentes y hechos estructurados con referencias cruzadas validadas.

En `src/produccion/integrations/elevenlabs.py`:

    class SpeechSynthesizer(Protocol):
        def preflight(self, batch: AudioBatch) -> AudioPreflight: ...
        def synthesize(self, item: AudioItem, idempotency_key: str) -> ProducedAudio: ...

En `src/produccion/orchestration/audio.py`:

    class AudioCoordinator:
        def cut(self, root, *, target_words=48, acts=()): ...
        def prepare(self, root, synth): ...
        def preflight(self, root, synth, *, retry_cuts=()): ...
        def authorize(self, root, synth, revision, reviewed_hash, actor, *, retry_cuts=()): ...
        def run(self, root, synth, *, retry_cuts=()): ...
        def report(self, root): ...

`prepare` guarda `10_manifiestos/audio_vNNNNNN.json` sin consumo. `authorize`
comprueba revisión y hash del preflight presentado. `run` delega a AudioProducer
bajo `.execution.lock`; la voz y el texto deben coincidir con el lote fijado.
AudioAttempts guarda respuesta y hash antes del renombrado al destino final.
`active_cuts_id` y `active_audio_id` en ProjectState señalan las versiones vigentes.
Los TaskRecord locales usan `executor=local|simulated|elevenlabs` según su función.
Cada manifiesto conserva toda la configuración de voz, nunca claves.

Las dependencias se fijan en `pyproject.toml` y `uv.lock`. Las claves reales se leen
desde entorno o configuración local ignorada y nunca se incluyen en manifiestos,
registros, pruebas ni errores. Los identificadores no secretos de modelos y la
procedencia del ejecutor sí se registran para reproducibilidad.

## Revision Notes

- 2026-09-07 — La auditoría final dividió las pruebas de recepción visual y de
  manipulación de evidencia; todos los archivos nuevos desde el Hito 5 respetan
  el máximo de 150 líneas sin comprimir código ni perder cobertura.

- 2026-09-07 — Hito 9 y plan completo cerrados. `requirements.txt` se regeneró
  desde el lockfile; reapertura independiente, Doctor, sincronización offline,
  integridad, 244 pruebas, Ruff, ausencia de secretos e idempotencia aprobaron.
  El resumen reproducible vive en `piloto_real_hito9/CIERRE_HITO9.md`.

- 2026-09-07 — Production Packager cerró el piloto en `READY_FOR_EDIT` con 130
  archivos. El paquete excluye audios y miniaturas sustituidos, incluye unión v8
  r002, revisión auditiva y miniatura v3, y conserva como pendientes sólo intro,
  outro y ocho pistas; capítulos se agregan después de editar.

- 2026-09-07 — Añadidos `audio aprobar-union` y el manifiesto de revisión auditiva
  idempotente. El usuario validó la unión v8 r002 y Control incluyó esa evidencia
  en `control_r000281`.

- 2026-09-07 — Corregidos selección activa de recursos y AudioJoiner versionado.
  La unión correcta v8 quedó como `narracion_completa_v008_r002.mp3` (542.798 s);
  `control_r000279` revisa 35 audios v8, esa unión y miniatura v3, excluye históricos
  y reporta sólo intro, outro y ocho pistas como pendientes no bloqueantes.

- 2026-09-07 — Índice, contrato, operación y estructura alineados con los comandos
  `revisar-texto-miniatura` y `aprobar-miniatura`; se corrigió además el orden de
  las instrucciones de checkpoints y handoff en la guía operativa.

- 2026-09-07 — Metadatos reales generados con `gpt-5.6-sol` desde el empaque v3;
  descripción, hashtags, etiquetas y notas de carga quedaron activos en revisión
  277. Los capítulos esperan los tiempos finales de edición y YouTube no fue
  contactado.

- 2026-09-07 — `empaque_v003` y `miniatura_v003.png` creados por corrección humana
  del copy, con versiones previas intactas; PNG 1280×720 registrado con procedencia
  y hash en revisión 275. El usuario la aprobó y la revisión quedó persistida en
  revisión 276 sin añadir un checkpoint editorial.

- 2026-09-07 — `miniatura_v002.png` generada, corregida por identidad y registrada
  con fuente oficial; estado `produced`, sin inferir aprobación del usuario.

- 2026-09-07 — Empaque v2 generado bajo barreras de CTR móvil; v1 permanece
  intacto y ambas miniaturas siguen pendientes, sin archivos inventados.

- 2026-09-07 — Empaque real de YouTube persistido en revisión 271: propuesta
  principal más cuatro alternativas; no se creó ni aprobó la miniatura final.

- 2026-09-07 — Guía musical migrada de actos a escenas. El piloto produjo 8
  escenas sobre 35 cortes, solo como JSON/Markdown; 8 MP3 siguen pendientes.

- 2026-09-07 — Textos reales del conductor generados y persistidos en revisión
  269; no se generaron videos ni se infirió que GeminiFlow hubiera terminado.

- 2026-09-07 — README, índice operativo, contrato general y arquitectura visual
  alineados con la producción real 35/35 y el renderer PDF; GeminiFlow continúa
  como aporte humano pendiente no bloqueante.

- 2026-09-07 — Revisión semántica delegada concluida por Coordinador Visual:
  `visuales_v000268` registra 35/35 recursos verificados contra sus hashes.
  `VISUAL_COMPLETE`, proyecto íntegro en `PRODUCTION`; sigue Control y Entrega.

- 2026-09-07 — Producción del Plan Visual v7 completada: 35/35 recibidos con
  procedencia, prompts y especificaciones persistidas. Se añadió render de páginas
  PDF y composición multirrecorte; 233 pruebas, Ruff y proyecto íntegros. Tres
  recursos ya verificados; 32 esperan el control semántico independiente.

- 2026-09-07 — Aprobación humana del trío híbrido registrada mediante tres
  revisiones semánticas independientes. Narrativa, explicación y evidencia pasan
  sus controles específicos; manifiesto vigente en revisión 204, 32 pendientes.

- 2026-09-07 — Primer trío híbrido real: narrativa API, explicación Matplotlib y
  evidencia oficial compuesta con Pillow. Tres hashes y procedencias registrados,
  sin aprobación automática; 225 pruebas, Ruff e integridad local aprobados.

- 2026-09-07 — Plan Visual v7 aceptado tras el ciclo limitado a tres intentos.
  v5 descubrió un compuesto ajeno a `source_only`; v6, un dato unido desde dos
  fuentes; v7 resolvió ambos. Cobertura 35/35, 35 recursos, cero imágenes.

- 2026-09-07 — Contrato visual híbrido derivado de 123 referencias: tres vías
  exclusivas, barreras contra datos/documentos sintéticos, revisión específica,
  compatibilidad histórica y replanificación recuperable. 221 pruebas y Ruff;
  piloto íntegro, Plan v4 obsoleto, cero llamadas externas.

- 2026-09-07 00:19Z — Cierre local del Hito 7: cuatro especialistas, textos para
  GeminiFlow, actos musicales, empaque/metadatos y recibos recuperables. 176
  pruebas, Ruff y CLI sin red; cero consumo externo. Hito 8 no iniciado.

- 2026-09-06 23:56Z — Cierre local del Hito 6: 143 pruebas, Ruff, demostración sin
  red en procesos nuevos, configuración por rol, cobertura y recepción versionada.
  Documentados los límites: generador no conectado, revisiones de plan aún no
  importables y recursos recibidos pendientes de verificación. Hito 7 no iniciado.

- 2026-09-06 — Aprobación auditiva del adaptador nuevo registrada; inicio y diseño
  detallado de Hito 6, con plan, cobertura y recursos pendientes, sin gasto remoto.

- 2026-09-06 23:38Z — Cierre técnico del Hito 5 con prueba del adaptador nuevo:
  una llamada autorizada de 101 caracteres, recuperación y repetición sin red,
  MP3 válido, hashes conservados, 107 pruebas locales y Ruff. Se corrigió la
  dependencia innecesaria de importación; su diseño queda aplazado. Hito 6 pendiente.

- 2026-09-06 — Fuente vigente resuelta por el usuario: TXT revisados manualmente;
  Markdown histórico. Se añadió el diseño de revisión manual versionada,
  aprobaciones y seguimiento de audios afectados. Solo documentación, sin nuevas
  llamadas ni cambios de código o archivos del video.

- 2026-09-06 — Diseño de importación externa: comparación por secciones (91
  coincidencias, diferencias en 12/61/76), detección de toma a cámara, incorporación
  documental separada de aprobación editorial y necesidad de seleccionar un lote
  parcial de audio. Solo documentación; implementación y decisiones pendientes.

- 2026-09-06 23:23Z — El usuario aprobó voz, pronunciación y calidad del MP3 real.
  La importación del material externo al motor sigue pendiente; no se inició Hito 6.

- 2026-09-06 23:21Z — Primera síntesis real autorizada: el script legado produjo
  un MP3 válido desde un único corte de 100 caracteres. El material externo no es
  un proyecto del motor; la validación remota del adaptador nuevo sigue pendiente.
  No se inició el Hito 6.

- 2026-09-06 23:11Z — Se reservó `OPENAI_MODEL_IMAGE_GENERATOR` en
  `.env_modelos` y en la configuración tipada. La generación no está integrada
  ni se inició el Hito 6. Ruff y 96 pruebas siguen aprobados.

- 2026-09-06 23:02Z — Configuración por especialista: modelos movidos a
  `.env_modelos`, secretos conservados en `.env`, resolución OpenAI por agente,
  ElevenLabs reconocido por `doctor`, 96 pruebas y Ruff. Sin consumo remoto ni
  inicio del Hito 6.

- 2026-09-06 22:30Z — Hito 5 local: separación por responsabilidades, máximo 150 líneas por archivo nuevo, cortes y audio recuperables, CLI, 95 pruebas y demostración. Validación remota explícitamente pendiente por falta de configuración y lote autorizado. No se inició el Hito 6.

- 2026-09-06 17:04Z — Cierre del Hito 4: coordinación departamental, fuentes web, ciclos editoriales, aprobaciones exactas, 66 pruebas y demostración CLI. Se documentaron límites de validación real y reinicio de rondas únicamente tras nuevo brief aprobado.

- 2026-09-06 03:49Z — Cierre del Hito 3: plataforma, recorrido Idea Producer, protección frente a resultados inválidos, persistencia conjunta, 53 pruebas y demostración simulada. Se actualizaron interfaces, límites de integración y recuperación.

- 2026-09-06 03:35Z — Cierre del Hito 2: perfiles, persistencia, CLI, recuperación, 35 pruebas y demostración externa. Se actualizaron las interfaces reales, comandos y límites operativos.

- 2026-09-06 03:20Z — Ajuste posterior al Hito 1: identidad técnica neutral y nombre de canal configurable. El Hito 2 incluye identidad estable y perfil versionado por canal; implementación multicanal pendiente.

- 2026-09-06 03:17Z — Se cerró el Hito 1 con instalación reproducible, diagnóstico y ocho pruebas. Se documentaron alcance, configuración local, exclusión de caché y evidencia de validación.

- 2026-09-06 01:40Z — Se creó el ExecPlan inicial a partir de la arquitectura documental acordada y del formato oficial de ExecPlans. Se definieron nueve hitos, aceptación observable, recuperación e interfaces mínimas; todavía no se inició la implementación.

- 2026-09-07 — Ajuste operativo posterior al Plan Visual v1: timeout exclusivo
  de Visual Producer elevado a 300 segundos por decisión del usuario, conservando
  Research en 180, los demás roles en 60 y cero reintentos HTTP.

- 2026-09-07 — Revisión visual operativa: contrato v7 con un recurso exacto por
  corte, planes versionados e inmutables y Plan Visual v2 real validado 42/42.
  Plan v1 se conservó; 199 pruebas y Ruff aprobaron; no se generaron imágenes.

- 2026-09-07 — Contrato visual v8: de uno a cuatro cortes consecutivos por recurso,
  agrupación opcional gobernada por continuidad de idea. 201 pruebas y Ruff pasan;
  no hubo llamada externa ni se generó Plan Visual v3.

- 2026-09-07 — Visual Producer real registró Plan Visual v3, revisión 99: 42/42
  asignaciones válidas, todas individuales; v1/v2 intactos, sin imágenes creadas.

- 2026-09-07 — Evidencia real endurecida como invariante `source_only`: sin prompt
  ni generación, URL exacta y hash obligatorios, con cruce final de Control.
  Esquema de recursos v2, contrato v7, 203 pruebas y Ruff; Plan v3 permanece vigente.

- 2026-09-07 — Revisión semántica visual incorporada antes de Control y Entrega:
  alineación, legibilidad, fuente, contexto y autenticidad ligadas al hash; rechazo
  recuperable. 207 pruebas y Ruff pasan; piloto intacto, sin imágenes producidas.

- 2026-09-07 — Claim Auditor integrado como rol 20: mapa factual independiente,
  fuentes exactas del brief, cobertura de cifras y guard de Control. Modelo local
  configurable, 300 s, 211 pruebas y Ruff; llamada real del piloto aún pendiente.

- 2026-09-07 — Primer Claim Auditor real rechazado por contrato sin avance. Se
  preservó revisión 99 y se añadieron diagnósticos seguros por guard; 211 pruebas
  pasan. Reintento real pendiente de autorización explícita.

- 2026-09-07 — Segundo Claim Auditor real registrado: mapa v2 con 47 afirmaciones,
  42 respaldadas y veredicto global `RECHAZADO` por cinco fallas únicas. Proyecto
  en revisión 100; corrección editorial y actualización de derivados pendientes.

- 2026-09-07 — Recuperación factual cerrada: auditoría movida antes del Checkpoint
  2, retorno tipado a Writer/Research, Guion v3 aprobado por Validator y mapa v3
  aprobado 48/48. Se añadió invalidación y nombres versionados para derivados de
  un guion sustituido; el piloto espera aprobación humana en revisión 104.

- 2026-09-07 — Enmienda humana v4 versionada y auditada. La fecha DOJ de 2020 fue
  rechazada y una nueva investigación la corrigió a 21 de marzo de 2024 con fuente
  oficial. Brief v2 espera aprobación humana en revisión 107; 0 errores locales.

- 2026-09-07 — Brief v2 aprobado; Guion v8 conserva los dos párrafos humanos con
  DOJ corregido a 2024. Validator 3/3 y mapa factual v8 30/30 aprobaron. El piloto
  está íntegro en revisión 117 y espera aprobación humana del guion.

- 2026-09-07 — Guion v8 aprobado por el usuario y producción reiniciada con 35
  cortes versionados. Preflight real de ElevenLabs preparado para 8,536 caracteres;
  no se llamó al servicio y el lote espera autorización explícita.

- 2026-09-07 — Lote ElevenLabs v8 completado: 35/35 cortes. La unión de 596.849 s
  reportada entonces fue auditada después y resultó enlazada a audios históricos;
  no constituye la narración continua canónica de v8.
