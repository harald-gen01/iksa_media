# Intro y outro generados del video de YouTube

## Purpose / Big Picture

Hoy el video de YouTube sale sin apertura ni cierre: el intro y el outro del
conductor quedan como tomas pendientes que el usuario grababa con un generador de
video externo, midiendo palabras a mano. Después de este plan, `produccion
producir` (y `produccion video ensamblar`) entregan el video de principio a fin:

    banner → negro → portada → negro → intro (voz + imagen) → negro → contenido
    contenido → negro → outro (voz + imagen) → negro → banner → fundido a negro

La voz del intro y del outro es la del usuario en ElevenLabs con el modelo de
`ELEVENLABS_MODEL_HOST`; la imagen de cada uno se genera a partir de su texto. El
video base no lleva música; el video con música añade la música de marca en la
apertura y en el cierre. Grabar una toma propia queda como opción, nunca como
requisito.

## Progress

- [x] 2026-10-25 — Diseño acordado con el usuario (secuencia, tiempos, voz, música,
  imágenes y archivos de marca).
- [x] 2026-10-25 — Hito 1 — `HostSegment.image_prompt`, obligatorio en intro y outro y
  `null` en las tomas a cámara; contrato del conductor v4. Suite: 619 passed.
- [x] 2026-10-25 — Hito 2 — `domain/youtube_brand.py` (`load_youtube_brand`) y
  `Settings.elevenlabs_model_host`; perfil `canal_principal.youtube.json` creado.
- [x] 2026-10-25 — Hito 3 — `orchestration/host_pieces.py` (`commission_host_pieces`),
  `host_image.py`, `host_image_review.py`, `host_ledger.py`, `integrations/host_voice.py`
  y `domain/host_pieces.py`; prueba `tests/test_host_pieces.py`.
- [x] 2026-10-25 — Hito 4 — `domain/video_frame.py` (línea de tiempo pura),
  `integrations/video_frame.py` y `audio_layers.py` (FFmpeg), `orchestration/frame_inputs.py`
  y `video_framing.py`; `commission_frame` en Postproducción. Prueba
  `tests/test_video_frame.py`; armado real verificado con un proyecto simulado.
- [ ] Hito 5 — Documentación y validación real con el video en curso.

## Surprises & Discoveries

- El contenido ya deja 1 s de aire quieto, sin voz, al inicio y al final
  (`arquitectura/video_base.md`). Los difuminados de 0.5 s hacia y desde el
  contenido caben dentro de ese aire sin cortar la narración.
- Los capítulos no viven en la descripción (`MetadataOutput.chapters` debe ir
  vacío); solo están en los metadatos del MP4 y en `escenas_vNNN.md`, que el
  armado calcula. Basta con recorrerlos por la duración de la apertura.
- El esquema estricto de OpenAI vuelve obligatorio todo campo; `image_prompt`
  queda como texto o `null`, y el contrato decide cuál toca a cada segmento.
- `fondo_inicio.png` y `fondo_final.png` son hoy el mismo archivo (mismo hash); el
  perfil los conserva separados por si cambian.
- La revisión de la imagen se arma como una solicitud normal de `production_reviewer`
  con la etapa vigente (`READY_FOR_EDIT`); `GeminiExecutor` la acepta sin cambios, pero
  necesita `project_root` para adjuntar el PNG. El Hito 4 lo construye así.
- `produccion video ensamblar` no recibe `--perfil`, pero `.produccion.json` ya declara
  `channel_profile`: el armado toma de ahí `<perfil>.youtube.json`, sin opción nueva.
- FFmpeg exige en `xfade` y `concat` la misma relación de aspecto de píxel y una
  cadencia fija: el banner JPEG trae SAR 20625:20624 y `concat` deja la cadencia en
  1/0. Cada entrada lleva `setsar=1` y `fps`, y la salida se fuerza a `yuv420p` de
  rango TV (sin eso salía 4:4:4 de rango completo, que no todos los reproductores abren).

## Decision Log

- **Después de la entrega, como la música.** Voz, imagen y armado del intro y del
  outro corren en Postproducción, después de `READY_FOR_EDIT`. No cambian el
  paquete verificado por Control y Entrega; `host_video` sigue como pendiente
  opcional para quien quiera grabar una toma propia.
- **El conductor sigue escribiendo para GeminiFlow.** Encuadre, gesto, entorno y
  tomas intermedias (`camera_segments`) se conservan como guía opcional; el armado
  solo usa `intro` y `outro`.
- **Prompt de imagen en la misma llamada.** `host_segments_writer` añade un
  `image_prompt` al intro y al outro; no hay llamada extra de OpenAI.
- **Archivos fijos de marca en un perfil del canal.**
  `<perfil>.youtube.json` junto al perfil, como `canal_principal.facebook.json`,
  con rutas absolutas en `/ruta/local/marca/canal_principal/youtube/`.
- **Negros de marca.** `fondo_inicio.png` en la apertura y `fondo_final.png` en el
  cierre; 0.7 s cada uno. Todos los difuminados duran 0.5 s.
- **Voz del conductor un 10 % más rápida.** ElevenLabs no ajusta la velocidad de esta
  voz; el armado aplica `atempo` (sin cambiar el tono) con el `host_voice_tempo` del
  perfil de YouTube, hoy 1.1. El MP3 de ElevenLabs se conserva intacto con su recibo,
  y las duraciones del armado se miden sobre la voz ya acelerada.
- **Sin pegarle a Facebook.** Las piezas del conductor solo usan código de YouTube y
  no importan nada de `src/produccion/ramas/`; la voz es un cliente propio
  (`integrations/host_voice.py`) con la forma de la llamada de la rama, no su código.
  Facebook ya usa `VideoRenderer`, `AudioInspector` y las fuentes de las placas: el
  armado de apertura y cierre va en un módulo nuevo y no cambia lo que ellos hacen.
- **Voz del conductor en el perfil.** `host_voice` en `<perfil>.youtube.json` (voz,
  estabilidad, similitud, idioma y formato, los mismos de la voz de Facebook); el
  modelo es `ELEVENLABS_MODEL_HOST`. Nada de voz ni modelo queda en el código.
- **`video_final/` solo tiene los dos videos completos.** `video_base_vNNN.mp4` (voces,
  sin música) y `video_musica_vNNN.mp4` (más Lyria y la música de marca). El contenido
  solo, su mezcla y `escenas_vNNN.md` se arman en `10_manifiestos/armado/`.
- **Difuminados centrados.** Cada difuminado reparte su mitad a cada pieza; la
  imagen se renderiza una vez y los dos videos copian la misma, cambiando solo el audio.
- **Imagen del conductor con Ken Burns** (acercamiento en el intro, alejamiento en el
  outro): la imagen generada es 3:2 y sin movimiento quedarían franjas.
- **Música de marca solo en el video con música.** `INTRO.mp3` desde el banner
  hasta que termina el difuminado hacia el contenido, con desvanecido de salida;
  `After Sunset` desde el primer negro del cierre hasta el final, con desvanecido
  de entrada y de salida. La música de Lyria sigue solo bajo el contenido.

## Context and Orientation

- `src/produccion/domain/hito7.py`: `HostSegment` y `HostOutput`, el contrato de
  `host_segments_writer` (`agentes/departamentos/contenido_humano/host_segments_writer.md`).
  Intro y outro: máximo 20 s y 55 palabras; terminan en «Acompáñame.» y «Seguimos.».
- `src/produccion/integrations/elevenlabs.py`: `ElevenLabsSynthesizer` y
  `VoiceConfig`; hoy toma `ELEVENLABS_VOICE_ID` (`.env`) y `ELEVENLABS_MODEL_ID`
  (`.env_modelos`). El usuario ya agregó `ELEVENLABS_MODEL_HOST` en `.env_modelos`.
- `src/produccion/integrations/image_generation.py` y la revisión de
  `production_reviewer`: la misma ruta que las escenas realistas (sin personas,
  rostros, texto ni números).
- `src/produccion/orchestration/video_assembly.py` (`VideoAssembler`),
  `video_music.py` (`mix_music`), `postproduction.py` (Coordinador de
  Postproducción) e `integrations/video_render.py` (`VideoRenderer.segment`,
  que ya hace Ken Burns de acercamiento y alejamiento; `assemble`; `mix`).
- `src/produccion/video_cli.py` (`assemble_video`): lo llama `producir` al llegar a
  `READY_FOR_EDIT` y `produccion video ensamblar`.
- Portada: la miniatura vigente de `09_empaque_youtube/` (artefacto
  `youtube_thumbnail`).
- Consumo: `orchestration/consumption_budget.py` (`reserve`) y recibos en
  `10_manifiestos/`; la política del proyecto limita `elevenlabs_characters`,
  `images` y `gemini_calls`.

## Plan of Work

**Hito 1 — Contrato del conductor.** `HostSegment` gana `image_prompt`
(obligatorio en intro y outro, ausente en las tomas intermedias). Las
instrucciones del conductor piden una escena sobria que ilustre su texto, con las
mismas prohibiciones de las escenas realistas. Prueba: el contrato rechaza un
intro sin `image_prompt`.

**Hito 2 — Marca y voz.** Perfil `<perfil>.youtube.json` con `banner`,
`opening_background`, `closing_background`, `intro_music` y `outro_music`
(rutas absolutas que deben existir); se registran con su hash en el manifiesto del
armado. `Settings` lee `elevenlabs_model_host` de `ELEVENLABS_MODEL_HOST`; la
voz es la misma `ELEVENLABS_VOICE_ID` del contenido.

**Hito 3 — Piezas del conductor.** Un coordinador de piezas, encargado por
Postproducción, sintetiza `intro_001.mp3` y `outro_001.mp3` con reserva de
`elevenlabs_characters` y recibo, y pasa el inspector técnico de audio. Genera
`intro_001.png` y `outro_001.png` (16:9) con reserva de `images` y las revisa
`production_reviewer` (Gemini); un rechazo genera otra imagen hasta
`max_resource_revisions`. Todo vive en `08_conductor/generado/`. Repetir no paga
dos veces.

**Hito 4 — Armado.** Una línea de tiempo pura calcula cada pieza, su duración y
sus difuminados; el renderer arma `apertura` y `cierre` y los une al contenido con
difuminados de 0.5 s dentro del aire de 1 s. La imagen del intro dura 0.5 s de
entrada + la voz + 0.3 s de aire; corta directo al negro. Video base: voz del
contenido y del conductor, sin música. Video con música: Lyria bajo el contenido
(recorrida por la duración de la apertura) y la música de marca nivelada con la
misma sonoridad de la mezcla. Capítulos y `escenas_vNNN.md` se recorren; el
primer capítulo empieza en 0:00.

**Hito 5 — Cierre.** `arquitectura/video_base.md`, `AGENTS.md` (Host Segments
Writer y Video Assembler) e `index.md`. Validación real con el video en curso.

## Concrete Steps

Desde `/ruta/local/produccion3`:

    uv run python -m pytest tests/<prueba del hito> -q
    uv run python -m pytest -q   # suite completa antes de cada commit
    uv run produccion video ensamblar --ruta /RUTA/DEL/VIDEO --musica lyria

## Validation and Acceptance

Con un video en `READY_FOR_EDIT` y la música generada, `produccion video
ensamblar` deja `video_base_vNNN.mp4` y `video_musica_vNNN.mp4` que abren con
banner (1 s, acercándose), negro (0.7 s), portada (2 s, alejándose), negro, intro
con la voz del usuario sobre su imagen, negro y el contenido; y cierran con negro,
outro, negro, banner y fundido a negro. El base no tiene música; el de música
lleva `INTRO.mp3` y `After Sunset` en sus tramos. Repetirlo no vuelve a pagar.
Pruebas (3): contrato del conductor, línea de tiempo (orden y duraciones) y
reanudación sin volver a llamar a ElevenLabs ni al generador.

## Idempotence and Recovery

Voz e imágenes se reservan antes de cada llamada y se reutilizan por recibo. El
armado conserva el hash de cada entrada (textos, audios, imágenes, archivos de
marca y miniatura); sin cambios no vuelve a renderizar. Un archivo de marca
faltante o cambiado detiene el armado con un mensaje claro y no toca el video
anterior.

## Artifacts and Notes

Costo extra por video: unos 600 caracteres de ElevenLabs, 2 imágenes y 2
revisiones de Gemini (más reintentos), sin llamadas extra de OpenAI.

## Interfaces and Dependencies

Sin dependencias nuevas: FFmpeg (`xfade`, `afade`, `amix`) del ambiente,
ElevenLabs y el generador de imágenes ya integrados.
