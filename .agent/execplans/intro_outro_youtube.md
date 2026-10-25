# Intro y outro generados del video de YouTube — acta de cierre

Cerrado el 2026-10-25. La versión íntegra del plan, con su bitácora de decisiones,
puede consultarse en el commit `09f4a8e` (`git show 09f4a8e:.agent/execplans/intro_outro_youtube.md`).

## Qué entregó

`produccion producir` y `produccion video ensamblar` entregan el video de YouTube
de principio a fin, sin tomas grabadas por el usuario:

    banner → negro → portada → negro → intro → negro → contenido
    contenido → negro → outro → negro → banner → fundido a negro

- Hito 1: `HostSegment.image_prompt`, obligatorio en intro y outro y `null` en las
  tomas a cámara; contrato del conductor v4.
- Hito 2: perfil `<perfil>.youtube.json` (`domain/youtube_brand.py`) con los archivos
  de marca, la voz del conductor y su velocidad; `ELEVENLABS_MODEL_HOST`.
- Hito 3: voz e imagen del intro y del outro en `08_conductor/generado/`, con
  reserva, recibo, control técnico de audio y revisión Gemini de la imagen
  (`orchestration/host_pieces.py` y sus módulos de apoyo).
- Hito 4: línea de tiempo pura (`domain/video_frame.py`), armado FFmpeg con
  difuminados y audio por capas (`integrations/video_frame.py`, `audio_layers.py`)
  y `video_final/` con solo `video_base_vNNN.mp4` y `video_musica_vNNN.mp4`.
- Hito 5: documentación.

Pruebas: 3 (contrato del conductor, línea de tiempo y reanudación sin volver a
llamar a ElevenLabs ni al generador). Verificación real: un video comercial en
`READY_FOR_EDIT` produjo los dos videos completos con 9 capítulos; el base queda
sin música y el de música lleva la de marca en la apertura y el cierre. El usuario
los aprobó.

## Dónde quedó documentado

- [`arquitectura/video_base.md`](../../arquitectura/video_base.md): salida, apertura y
  cierre, piezas del conductor, audio y perfil de marca.
- [`arquitectura/estructura_proyecto.md`](../../arquitectura/estructura_proyecto.md):
  `08_conductor/generado/`, `10_manifiestos/armado/` y `video_final/`.
- `AGENTS.md` (Host Segments Writer y Video Assembler) e `index.md`.

## Decisiones que conviene recordar

- Corre después de la entrega, como la música: no cambia el paquete verificado;
  `host_video` sigue como pendiente opcional.
- Sin pegarle a Facebook: no importa nada de `src/produccion/ramas/` ni cambia
  `VideoRenderer` ni `AudioInspector`; la voz es un cliente propio.
- La voz del conductor se acelera en el armado con `atempo` (`host_voice_tempo`,
  hoy 1.1): ElevenLabs no ajusta la velocidad de esa voz.
- FFmpeg exige en `xfade` y `concat` el mismo SAR y cadencia fija (`setsar=1`,
  `fps`), y la salida se fuerza a `yuv420p` de rango TV.
- Para reintentar una salida de modelo rechazada se usa
  `flujo automatico --reintentar-seguro`; reanudar sin él reutiliza el recibo.

## Qué quedó fuera

- Tomas a cámara intermedias del conductor dentro del contenido.
- La música de marca solo entra en el video con música; sin pistas de Lyria o
  propias no hay video con música.
