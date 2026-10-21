# Ramas de plataforma: shorts de Facebook

## Purpose / Big Picture

La investigación (Research Brief y fuentes) es el tronco común y la parte más
cara del motor. Se hace una sola vez por tema. De ese tronco nace la rama YouTube,
que es el motor actual y produce el video largo hasta `READY_FOR_EDIT`. Este plan
agrega la **rama Facebook**: con la misma investigación produce hasta 3 shorts
verticales de unos 60 s, ya armados, y el paquete de publicación de cada uno.

La rama YouTube no se modifica. Instagram o TikTok se enchufan con su carpeta de
plataforma mientras su formato sea video corto con voz y post.

    Investigación (tronco) ─┬─ rama YouTube   (existente, no cambia)
                            ├─ rama Facebook  (este plan)
                            ├─ rama Instagram (futura: solo carpeta)
                            └─ rama TikTok    (futura: solo carpeta)

Demostración final, desde `/ruta/local/produccion3`:

    uv run produccion rama facebook --ruta <carpeta del video>

- Si la rama YouTube del video no está en `READY_FOR_EDIT`, el comando se niega
  sin gastar.
- Si lo está, deja en `<video>/ramas/facebook/READY_FOR_EDIT/` una carpeta por
  short (`short_01/` a `short_03/`) con `short.mp4` armado (voz, imágenes, cifras
  en pantalla, fuente al pie y música) y el paquete de Facebook: `post.txt` y
  `guion.txt`.
- Repetir el comando no vuelve a gastar lo que ya tiene recibo.

## Progress

- [x] 2026-10-19 — R0: plataforma, perfil y manifiesto de la rama. Prueba 1 de 5.
- [x] 2026-10-19 — R1: `short_writer`, reglas deterministas y consumo con recibos.
- [x] 2026-10-19 — R2: `short_reviewer`, rondas y guiones aprobados. Prueba 2 de 5.
- [x] 2026-10-20 — R3: `ramas/voz.py` (solo Stability y Similarity) y `ramas/locucion.py`
  (un MP3 por bloque, inspector del motor, reintento como YouTube hasta
  `max_resource_revisions`, `voz/locucion.json` con duraciones). Prueba 3 de 5
  (`tests/test_ramas_voz.py`). Corrida real: 15 bloques aprobados por el usuario.
- [ ] R4 — Cuadros verticales, música y armado de cada short.
- [ ] R5 — Entrega y documentación.

## Surprises & Discoveries

- **El perfil del canal no admite una sección de Facebook.** `ChannelProfile` se
  copia en `project.json` y no puede cambiar (`storage/project_store.py`). Además
  viaja completo a todos los agentes de YouTube (`agents/openai_executor.py`). Por
  eso el perfil de la rama va en un archivo aparte.
- **Los ejecutores solo aceptan roles fijos.** `agents/executor.py`
  (`validate_request`) y `config.py` (`model_for`, `provider_for`) solo conocen los
  roles de YouTube; por eso la rama tiene ejecutores propios.
- **ElevenLabs** (elevenlabs.io/docs, eleven-v4 y text-to-speech/convert, 2026-10-18):
  `eleven_v4` se llama con `text_to_speech.convert`; solo usa Stability y
  Similarity (sin Style ni Speed, así que la duración no se controla por
  velocidad); `language_code` `es` («Spanish (LatAm)»); no acepta pausas SSML;
  10 000 caracteres por solicitud; `mp3_44100_192` requiere plan Creator o superior.
- **Imágenes de YouTube.** Las narrativas miden 1536×1024
  (`integrations/image_generation.py`). Por contrato, las escenas realistas no
  llevan texto ni cifras; las gráficas y la evidencia documental sí.
- **Data dura, no solo dinero (2026-10-19).** Cifra exacta con fuente en cualquier
  unidad; el dinero en dólares, que comprueba el revisor.
- **Prueba real (2026-10-19).** 1 llamada, 3 shorts; el mínimo de palabras forzaba relleno.

## Decision Log

### Acordado con el usuario (2026-10-18 y 2026-10-19)

**Tronco y ramas**
- La rama Facebook arranca con la rama YouTube en `READY_FOR_EDIT`. Su entrada
  principal es el brief aprobado; reutiliza afirmaciones auditadas, imágenes y
  música. Nunca escribe en `project.json` ni en carpetas de YouTube.
- No hay segunda investigación: si un dato no está en la investigación madre, no se
  dice.

**Paquete aparte, no copia del motor**
- El código vive en `src/produccion/ramas/` e importa la infraestructura existente.
- Cada plataforma tiene `ramas/<plataforma>/` con `reglas.md` (lo que leen los
  agentes), `formato.json` (lo que comprueba el motor) y `limites.json` (consumo).

**Perfil de la rama por canal**
- `<perfil>.facebook.json`, junto al perfil del canal y ligado por `channel_id`,
  guarda la voz y los hashtags fijos (`#Finanzas #SacandoElCobre`).

**Manual de shorts.** Reemplaza la plantilla anterior de 220 palabras. Va en
`reglas.md` y `formato.json`.
- **Extensión y tono.** Hasta 3 shorts; tope de 130 palabras y 60 s, sin mínimo ni
  relleno. 1 short = 1 idea. Directo, sin tecnicismos; el dato va duro y puro.
- **Estructura.**

  | Bloque | Tiempo | Contenido |
  |---|---|---|
  | HOOK | 0–5 s | Una frase con número grande |
  | DATA DURA | 5–45 s | DATO 1 y DATO 2, cada uno con cifra exacta |
  | POR QUÉ IMPORTA | 45–55 s | Consecuencia real con un dato |
  | PREGUNTA | 55–60 s | Pregunta directa para comentarios |

- **Cifras.**
  - Mínimo 2 datos duros por short, en pantalla (cifra exacta con fuente; dinero en
    dólares con B). El porqué importa lleva su dato solo si existe; si no, sin cifras.
  - Cada cifra se respalda en una afirmación RESPALDADA o en una fuente del brief.
  - Ninguna cifra se repite entre shorts.
  - Si la investigación no alcanza para 3 shorts, el motor hace 2 o 1 y lo avisa.
- **Frases prohibidas.** Las genéricas sin número («mucho dinero», «inversión
  masiva», «el futuro es la IA») se listan en `formato.json` y el motor las
  rechaza.

**Visual**
- 1080×1920. El HOOK va sobre la imagen principal con Ken Burns lento; después,
  cambios cada ~3 s que alternan fija, zoom afuera, zoom adentro y paneo.
- Las escenas realistas se recortan a 9:16; gráficas y evidencia van completas,
  sin deformar, sobre su propio fondo desenfocado.
- Texto en pantalla solo para las 2 cifras: grande, blanco y con sombra, mientras
  se dice su dato.
- **Fuente al pie** de cada cifra: abajo a la derecha, blanca al 60 %, de unos
  30 px de alto. La etiqueta corta sale de una fuente del brief.

**Audio**
- Voz de la rama: modelo `eleven_v4` en `.env_modelos_facebook` (`ELEVENLABS_MODEL_ID`);
  en el perfil, voice_id `FAIsXGpjAvNtz1TqaKxM`, stability 0.5, similarity_boost 1.0,
  `language_code` `es` y `mp3_44100_192`.
  Solo esos ajustes, con generador propio en `ramas/voz.py`;
  `integrations/elevenlabs.py` no cambia.
- Un audio por bloque; el motor mete una pausa de 0.5 s después del HOOK.
- Música: se reutiliza a volumen bajo la pista de YouTube de la escena de donde
  salen los datos. Todo video de YouTube tiene música: si falta la pista, la rama
  se detiene y lo dice.

**Entregable**
- El video armado, como en YouTube, con 1 s de aire al inicio y al final.
- El paquete de Facebook. `post.txt` lleva gancho; curiosidad con el dato;
  pregunta y 👇; una línea «Fuentes:» con nombres completos; y 3 hashtags (2 fijos
  del perfil y 1 variable).

**Revisión factual**
- La hace `short_reviewer` (Gemini) con `reglas.md`, contra el brief y las
  afirmaciones auditadas. No es el revisor de YouTube.

**Límites**
- `ramas/facebook/limites.json` usa los números canónicos de
  `arquitectura/consumo_automatico.md`:

  openai 100, gemini 150, elevenlabs 20000, images 50, music_tracks 16 y 3
  intentos por trabajo.

**Registro automático de los límites**
- Igual que YouTube (`default_consumption.py`, `ensure_canonical_policy`, llamado
  al crear el video), la rama registra sola `limites.json` y su hash al crearse.
  Para cambiar los números, el usuario edita el archivo o registra otra política.

**Ejecutores y modelos propios**
- La rama tiene sus propios ejecutores de OpenAI y Gemini en `ramas/`; no se toca
  `agents/executor.py` ni `config.py`.
- Todos los modelos de la rama (guionista, revisor y voz) se leen de
  `.env_modelos_<plataforma>`, que el usuario crea y Git ignora.

## Outcomes & Retrospective

Sin resultados todavía.

## Context and Orientation

La rama lee sin modificar:

- `project.json` (etapa, artefactos activos, perfil del canal); el brief aprobado
  en `01_investigacion/` (fuentes con `source_id`, título y URL).
- `ClaimAudit` (`domain/claims.py`): `claim_id`, `script_excerpt`, `assertion`,
  `source_ids`, `verdict`. Cortes en `03_cortes/`.
- Plan visual en `05_plan_visual/` (`visual_id`, tipo, cortes, archivo) e imágenes
  en `06_visuales/`; guía musical por escena y pistas en `07_musica/`.

Infraestructura que se importa sin modificarla (los ejecutores no: la rama tiene
los suyos):

- Rechazos con detalle (`domain/output_rejection.py`, `retry_note`); consumo
  (`domain/consumption.py`, con libro propio en el manifiesto de la rama); `FPS`,
  `LEAD_IN_SECONDS` y `TAIL_SECONDS` de `domain/video_assembly.py`; `atomic_write`
  y `file_lock` de `storage/files.py`.

`integrations/video_render.py` es 16:9 y no cambia.

Estructura nueva:

    ramas/facebook/          reglas.md, formato.json, limites.json
    ramas/agentes/           short_writer.md, short_reviewer.md
    src/produccion/ramas/    código común de las ramas cortas
    <video>/ramas/facebook/  rama.json, guion/, audio/, cuadros/, video/, READY_FOR_EDIT/

## Plan of Work

Cada archivo de código nuevo tiene 150 líneas como máximo.

**R0 — Plataforma y perfil.**
- `ramas/plataforma.py` carga `ramas/<id>/` y valida `formato.json` y
  `limites.json`.
- `ramas/perfil.py` (`BranchProfile`) lee `<perfil>.facebook.json` y comprueba
  que su `channel_id` sea el del video.
- `ramas/estado.py` (`BranchState`) es el manifiesto `rama.json`: copias y hashes
  de plataforma y perfil, libro de consumo y artefactos con hash.

**R1 — Guiones y posts.**
- Una llamada a `short_writer` (OpenAI) recibe el brief, las afirmaciones
  RESPALDADAS, los `visual_id` con su tipo, la fecha de referencia, el tono del
  canal y `reglas.md`.
- Devuelve de 1 a 3 shorts. Cada short trae:
  - los cinco bloques, con `spoken_text` y `visual_ids`;
  - dos cifras, cada una con `display`, respaldo (`claim_id` o `source_id`),
    `fuente_corta` y `fuente_larga`;
  - la imagen del hook;
  - las 3 líneas del post;
  - el hashtag variable.
- El motor rechaza con detalle, para reintentar con `retry_note`: más de 130
  palabras, frase prohibida, respaldo inexistente o no RESPALDADO, cifra que no
  aparece en su respaldo o que se repite entre shorts, PREGUNTA sin «?», post sin
  👇, hashtag variable que choca con los fijos y `visual_id` desconocido.

**R2 — Revisión factual.**
- `short_reviewer` (Gemini) da un veredicto por short con hallazgos por bloque. Un
  rechazo vuelve al guionista con `previous_shorts` y `review`; tras `review_rounds`
  rondas solo quedan los aprobados. Se escriben `guion/shorts_vNNN.json` y, por
  short, `short_NN_guion.txt` y `short_NN_post.txt` («Fuentes:» y hashtags fijos).

**R3 — Voz.**
- `ramas/voz.py` (`BranchVoice.synthesize`) llama a ElevenLabs; `ramas/locucion.py`
  (`voice_shorts`) produce un MP3 por bloque y short, hasta 15 en total.
- Antes de cada llamada se reservan caracteres; después se guarda el recibo.
- Cada MP3 pasa por `integrations/audio_quality.py`; un fallo se reintenta y deja su
  reporte en `voz/fallas/`; al llegar a `max_resource_revisions` se detiene con
  `AUDIO_QUALITY_LIMIT`, igual que YouTube.
- Al reanudar, un MP3 con recibo y hash correcto no se vuelve a pedir.

**R4 — Cuadros, música y armado.**
- `ramas/cuadros.py` adapta las imágenes según su tipo y dibuja la capa de cada
  cifra con su fuente al pie. Su renderer es `branch-frames-v1`, en
  `integrations/renderer_versions.py`.
- `ramas/armado.py` arma cada short:
  - el HOOK con Ken Burns y, después, tomas de ~3 s con movimientos alternados
    según la duración real de cada MP3;
  - la capa de la cifra durante su bloque DATO;
  - la pausa de 0.5 s y 1 s de aire al inicio y al final;
  - la música reutilizada, a volumen bajo.
- El resultado es `video/short_NN.mp4`. Una duración mayor a 65 s queda como aviso,
  sin bloquear; más corta es válida.

**R5 — Entrega y documentación.**
- Se copia a `READY_FOR_EDIT/short_NN/` el MP4, `guion.txt` y `post.txt`, con un
  inventario de hashes.
- Al reanudar se verifican los hashes; un archivo modificado por fuera nunca se
  sobrescribe.
- Documentación: `arquitectura/ramas.md` (tronco, ramas y cómo agregar una
  plataforma), una sección en `AGENTS.md` y el comando en `index.md`.

## Concrete Steps

Desde `/ruta/local/produccion3`:

    uv run python -m pytest tests/test_ramas.py
    uv run python -m pytest
    uv run produccion rama facebook --ruta <video> --ejecucion simulada
    uv run produccion rama facebook --ruta <video> --ejecucion real

La ejecución real se hace solo con el OK del usuario. La simulada usa el ejecutor
simulado y MP3 silenciosos; no se mezclan en la misma rama de un video.

## Validation and Acceptance

- Sin `READY_FOR_EDIT` de YouTube, el comando sale con código 2, no reserva consumo
  y no crea `ramas/`.
- La ejecución simulada entrega los shorts completos y `project.json` conserva su
  SHA-256.
- La ejecución real da MP4 de 1080×1920 con la voz del perfil, las 2 cifras con
  fuente al pie y la pausa tras el hook; el post lleva «Fuentes:» y 3 hashtags.
- Pruebas: 5, en `tests/test_ramas.py`: (1) la rama solo arranca con
  `READY_FOR_EDIT` y registra sola sus límites (hecha); (2) guion inválido rechazado
  con detalle y revisión que regresa al guionista; (3) voz que se reanuda sin repetir
  la llamada; (4) cuadro de gráfica sin recorte y cuenta de cuadros con pausa y aire;
  (5) entrega simulada completa.
- La suite de YouTube pasa sin cambios.

## Idempotence and Recovery

- Cada llamada externa reserva antes y guarda recibo; repetir reutiliza el recibo.
- No hay estado incierto: una llamada fallida cuenta como consumida y el siguiente
  intento cabe en `max_attempts_per_work` (`ramas/consumo.py`).
- Las escrituras usan `atomic_write` con el `file_lock` de la rama.
- Nada se escribe fuera de `<video>/ramas/<plataforma>/`.

## Artifacts and Notes

Ninguno todavía.
## Interfaces and Dependencies

No hay dependencias nuevas: `elevenlabs`, Pillow, Matplotlib e `imageio_ffmpeg` ya
están en el entorno.

    produccion rama <plataforma> --ruta PATH --ejecucion real|simulada
    ramas/plataforma.py: Platform.load(id) -> Platform
    ramas/perfil.py: BranchProfile, BranchVoiceSettings
    ramas/estado.py: BranchState
    ramas/contratos.py: ShortInput, ShortBlock, ShortFigure, Short, ShortsOutput, ShortsReview
    ramas/voz.py: BranchVoice.synthesize(text, key) -> bytes
