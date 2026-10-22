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
- [x] 2026-10-20 — R4 (código): visuales nativos 9:16 (`ramas/visuales.py`,
  `graficas.py`, `cuadros.py`, `escenas.py`, `imagenes.py`, `linea_tiempo.py`) y
  `ramas/agentes/scene_reviewer.md`. Prueba 4 de 6 (`tests/test_ramas_visuales.py`).
  Vista sin gasto de los cuadros de datos del último video.
- [x] 2026-10-20 — R4 real: 4 escenas aprobadas a la primera (commit `afed0b7`).
- [x] 2026-10-20 — R5 (código): `linea_tiempo.timeline`, `montaje.py` (FFmpeg) y
  `armado.py`. Prueba 5 de 6 (`tests/test_ramas_armado.py`). Armado real de los 3
  shorts del último video, sin gasto de API.
- [x] 2026-10-20 — Portada de 0.5 s al arranque y voz en 0.5 s: 36.0, 42.1 y 37.6 s.
- [ ] R6 — Entrega y documentación.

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
- **El material de YouTube es 16:9.** Narrativas generadas en 1536×1024 y gráficas
  y tarjetas dibujadas en 1920×1080. Meterlas en 9:16 se veía mal; por eso la rama
  hace visuales nuevos. Las gráficas y tarjetas guardan su receta verificada
  (`render_recipe`) en el plan visual y se redibujan sin inventar datos.
- **`gpt-image-2.5-sunburst`** (developers.openai.com, Create image, 2026-10-20)
  acepta medidas libres divisibles entre 16 con proporción entre 1:3 y 3:1; se pide
  1152×2048, 9:16 exacto.
- **Zona segura de Reels** (guía de anuncios de Meta para Instagram Reels; no hay
  medida publicada para Facebook orgánico): libres 14 % arriba, 35 % abajo y 6 % a
  los lados.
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

**Visual (2026-10-20, con maquetas)**
- No se reutilizan imágenes de YouTube: todo nace en 1080×1920. Gráficas y
  tarjetas se redibujan desde su receta sobre el fondo de marca del perfil
  (`data_background`, fuera del motor y de los videos). Las escenas se generan en
  vertical con el prompt de YouTube y Gemini revisa cada imagen.
- Abre la portada de marca del perfil (`intro_card`) durante `intro_seconds` 0.5,
  que es todo el aire inicial (`lead_in_seconds` 0.5): la voz entra en 0.5 s. El
  aire final (`tail_seconds`) es 1 s. Valores propios de Facebook en `formato.json`.
- Con la portada suena el logo sonoro del perfil (`intro_sound`, generado una vez con
  ElevenLabs Sound Effects y elegido por el usuario), al nivel de la voz. La música
  entra con la voz, directa a su volumen, sin subida (`music_fade_in_seconds` 0).
- Todo estático: sin zoom, Ken Burns ni paneo. Difuminado de 0.5 s en cada cambio
  de imagen; la misma gráfica con otra cifra cuenta como cambio.
- La cifra (Impact), su contexto (lo que va tras `|` en `display`) y la fuente, a
  20 px, se centran en la franja 270–670 con un velo oscuro detrás. Gráficas y
  tarjetas, en la zona lisa 740–1240. Nada clave en el 35 % inferior. Todo el texto
  en blanco; en las barras, la del dato que se dice en azul y la otra en gris.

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
    ramas/agentes/           short_writer.md, short_reviewer.md, scene_reviewer.md
    src/produccion/ramas/    código común de las ramas cortas
    <video>/ramas/facebook/  rama.json, guion/, voz/, visuales/, cuadros/, video/, READY_FOR_EDIT/

## Plan of Work

Cada archivo de código nuevo tiene 150 líneas como máximo.

**R0–R3 (hechos).** `plataforma.py`, `perfil.py` y `estado.py` (manifiesto
`rama.json` con plataforma y perfil vigentes, libro de consumo y artefactos con
hash); `guionista.py`, `guion.py` y `revision.py` (rechazos deterministas con todos
los códigos a la vez y revisión de Gemini por short); `guion_entrega.py` (guion y
post por short); `voz.py` y `locucion.py` (un MP3 por bloque, inspector técnico y
reintento como YouTube). El detalle vive en el código y en `git show 4e8aaa3`.

**R4 — Visuales verticales.**
- `linea_tiempo.takes`: una toma por bloque y visual (el hook, su imagen principal),
  con la cifra del bloque si va en pantalla.
- `visuales.build_frames` compone cada toma en `cuadros/short_NN_toma_KK.png` y
  escribe `cuadros/cuadros.json`; un archivo modificado por fuera detiene.
- Escenas (`escenas.generate_scene`): reserva una imagen, genera
  (`imagenes.BranchImages`, `OPENAI_MODEL_IMAGE_GENERATOR`), revisa con Gemini
  (`GEMINI_MODEL_IMAGE_REVIEWER`, la imagen va adjunta) y, al rechazo número
  `max_resource_revisions`, se detiene con `SCENE_REVIEW_LIMIT`.
- Datos (`graficas.py`): barras, tarjeta o evidencia real completa en la zona lisa;
  si el texto no cabe ni reduciendo la letra, se detiene.

**R5 — Armado.**
- Une los cuadros con difuminados centrados en cada cambio, según la duración real
  de cada MP3, con la pausa de 0.5 s tras el hook y 1 s de aire al inicio y al final.
- `video/armado.json` guarda los hashes de entrada; sin cambios no se re-renderiza.
- Música de YouTube de la escena del primer dato, `music_below_voice_lu` (9 LU, elegido de oído; YouTube usa 17) bajo la voz.
- Resultado `video/short_NN.mp4`; más de 65 s queda como aviso, sin bloquear.

**R6 — Entrega y documentación.**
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
- La ejecución real da MP4 de 1080×1920 con la voz del perfil, las 2 cifras con su
  fuente y la pausa tras el hook; el post lleva «Fuentes:» y 3 hashtags.
- Pruebas: 6, en `tests/test_ramas*.py`: (1) arranque y límites; (2) guion y
  revisión; (3) voz; (4) escenas revisadas y cuadros verticales; (5) armado con
  difuminados, pausa y aire; (6) entrega simulada completa.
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
    ramas/voz.py: BranchVoice.synthesize(text) -> bytes
    ramas/imagenes.py: BranchImages.generate(prompt) -> bytes
    ramas/visuales.py: build_frames(store, state, platform, visuals, images, reviewer)
