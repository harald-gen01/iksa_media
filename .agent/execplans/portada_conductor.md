# Portada de YouTube con el rostro del conductor — acta de cierre

Cerrado el 2026-10-26. La versión íntegra del plan, con su bitácora de decisiones,
puede consultarse en el commit `68feb31` (`git show 68feb31:.agent/execplans/portada_conductor.md`).

## Qué entregó

Cada video nuevo tiene dos portadas:

- **La de adentro del video**, sin personas: `09_empaque_youtube/miniatura_vNNN.png`,
  en `READY_FOR_EDIT` y en la apertura del video. Su texto nombra el tema.
- **La que se sube a YouTube**, con el rostro real del conductor:
  `video_final/portada_youtube_vNNN.png`, junto a los dos videos completos.

`produccion producir` y `produccion video ensamblar` la generan después de los videos:

- Paso previo: la miniatura sale siempre sin personas (`60d03a4`).
- Hito 1: `YoutubeBrand.host_photos` (`{path, gesture}`) en `<perfil>.youtube.json`.
- Hito 2: `OpenAIImages.edit(prompt, images)`, una imagen a partir de otras.
- Hito 3: `orchestration/host_cover.py` y `host_cover_inputs.py`: el fondo sin texto de la
  miniatura vigente y la primera foto del perfil van al generador; el texto se compone
  igual que en la miniatura y Production Reviewer la compara con la foto.
- Hito 4: `commission_cover` en Postproducción; una falla deja el aviso «Portada para
  YouTube pendiente» y no detiene los videos.

Pruebas: 2 (perfil con foto inexistente; rechazo con reanudación sin volver a llamar).
Verificación real: un video comercial nuevo en `READY_FOR_EDIT` produjo la portada con
el rostro reconocible del conductor; Gemini y el usuario la aprobaron.

## Dónde quedó documentado

- [`arquitectura/video_base.md`](../../arquitectura/video_base.md): «Portada para YouTube».
- [`arquitectura/estructura_proyecto.md`](../../arquitectura/estructura_proyecto.md):
  `08_conductor/generado/` y `video_final/`.
- `AGENTS.md` (Packaging Producer y Video Assembler) e `index.md`.

## Decisiones que conviene recordar

- `READY_FOR_EDIT` no cambia: está sellada con su lista exacta de archivos, así que la
  portada vive en `video_final/`.
- La foto se copia a `08_conductor/generado/` porque Gemini solo adjunta archivos de la
  carpeta del video. Las fotos no entran en los hashes del video.
- El modelo de imágenes configurado rechaza `input_fidelity` con un 400; sin él, el
  rostro se conserva. Un 4xx del proveedor en las piezas del conductor detiene con
  `OUTPUT_REJECTED` y libera la reserva, como en las imágenes del video; reanudar
  lo pide otra vez sin resolver nada a mano.

## Qué quedó fuera

- Escoger el gesto de la foto según el tema: hoy se usa la primera de `host_photos`.
