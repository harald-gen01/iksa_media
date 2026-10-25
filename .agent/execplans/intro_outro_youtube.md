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
- [ ] Hito 2 — Archivos de marca de YouTube y modelo de voz del conductor.
- [ ] Hito 3 — Voz e imagen del intro y del outro, con consumo y revisión.
- [ ] Hito 4 — Armado de apertura y cierre en el video base y en el de música.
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
armado. `Settings` lee `elevenlabs_host_model_id` de `ELEVENLABS_MODEL_HOST`; la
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
