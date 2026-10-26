# Portada de YouTube con el rostro del conductor

## Purpose / Big Picture

Hoy cada video nuevo tiene una sola miniatura, `09_empaque_youtube/miniatura_vNNN.png`,
sin personas: va en el paquete `READY_FOR_EDIT` y en la apertura del video. El
usuario quiere dos portadas:

- **La de adentro del video**, sin rostro: la miniatura actual, que no cambia.
- **La que se sube a YouTube**, con el rostro real del conductor, nunca con una
  cara inventada.

Después de este plan, `produccion producir` y `produccion video ensamblar` dejan,
además de los dos videos completos, una portada para subir a YouTube: la misma
escena y el mismo texto de la miniatura, con el conductor a la derecha a partir de
una de sus fotos con fondo verde. Gemini la compara con esa foto y la rechaza si el
rostro no es el suyo.

## Progress

- [x] 2026-10-25 — Paso previo: la miniatura sale siempre sin personas (commit `60d03a4`).
- [x] 2026-10-25 — Hito 1 — `HostPhoto` y `YoutubeBrand.host_photos`; el perfil anota las
  cuatro fotos verdes. Prueba `tests/test_youtube_brand.py`.
- [x] 2026-10-25 — Hito 2 — `OpenAIImages.edit(prompt, images)`;
  sin prueba propia, se prueba en el Hito 3.
- [x] 2026-10-25 — Hito 3 — `orchestration/host_cover.py` (`host_cover`) y
  `host_cover_inputs.py`; la revisión de `host_image_review.py` quedó reutilizable
  (`review`). Prueba `tests/test_host_cover.py`.
- [x] 2026-10-25 — Hito 4 — `commission_cover` en Postproducción; `video_cli.frame` la
  encarga después de los videos y una falla queda en el aviso «Portada para YouTube
  pendiente». El resumen de `producir` llama `avisos` a esas notas. Documentado en
  `video_base.md`, `estructura_proyecto.md`, `AGENTS.md` e `index.md`.
- [x] 2026-10-26 — Prueba real con un video nuevo: el modelo rechazó `input_fidelity`; sin
  él, la portada salió con el rostro del conductor, Gemini la aprobó y el usuario también.

## Surprises & Discoveries

- El SDK instalado (`openai` 3.8.0) ofrece `images.edit` con `input_fidelity`, pero el
  modelo de imágenes configurado lo rechaza con un 400 (`invalid_input_fidelity_model`).
  En la prueba real se quitó el parámetro: sin él, el rostro de la foto se conserva.
- La miniatura guarda su fondo sin texto como artefacto `_origen` con su recibo
  (`orchestration/thumbnail_reuse.py`, `original_from_receipt`). Se puede partir de
  ese fondo y volver a componer el texto con `integrations/production_render.thumbnail`.
- La instrucción de Production Reviewer dice desde el paso previo que la miniatura no
  lleva personas. La revisión de la portada con el conductor necesita la excepción
  explícita: solo el conductor de la foto de referencia y nadie más.

## Decision Log

- **La foto se copia al proyecto.** Gemini solo adjunta archivos de la carpeta del video:
  la foto vive en `08_conductor/generado/foto_conductor_<hash>.<ext>` y la portada en
  revisión en `08_conductor/generado/portada_youtube.png`; solo la aprobada pasa a
  `video_final/`.

- **Después de la entrega, como el intro y el outro.** La portada con el conductor se
  produce en Postproducción, después de `READY_FOR_EDIT`. No cambia el paquete
  verificado ni Control y Entrega; si falla, el aviso lo dice y los videos se entregan.
- **El agente de la portada no cambia.** La portada con el conductor usa el texto, el
  resaltado y el fondo sin texto de la miniatura vigente; solo añade al conductor.
- **Fotos en el perfil, no en el código.** `host_photos` en `<perfil>.youtube.json`, con
  ruta absoluta y gesto de cada foto. Las fotos se quedan en la carpeta de marca.
- **Se guarda en `video_final/portada_youtube_vNNN.png`,** junto a los dos videos.
  `READY_FOR_EDIT` queda sellada con su lista exacta de archivos: uno agregado después
  bloquearía la reanudación. El usuario prefirió no tocar el sellado.
- **La primera foto del perfil.** El usuario decide el orden; escoger el gesto por tema
  queda para después.
- **Las fotos no entran en los hashes del video.** Solo las usa la portada; cambiar una
  foto no vuelve a armar los videos.
- **Gemini compara con la foto.** La revisión recibe la portada y la foto de
  referencia; rechaza si el rostro no coincide, si aparece otra persona o si el texto
  generado se cuela.

## Context and Orientation

- Miniatura: `orchestration/automatic_assets.py` (`produce`, `_specification`),
  `integrations/thumbnail_prompt.py` y `integrations/production_render.py`
  (`thumbnail`, que compone el texto).
- Patrón a seguir, ya probado con el intro y el outro: `orchestration/host_image.py`,
  `host_image_review.py` y `host_ledger.py` (reserva, recibo, revisión y repetición
  hasta `max_resource_revisions`).
- Perfil de YouTube: `domain/youtube_brand.py` (`load_youtube_brand`).
- Generador: `integrations/image_generation.py` (`OpenAIImages.generate`).
- Armado: `video_cli.py` (`frame`) y `orchestration/postproduction.py`.

## Plan of Work

**Hito 1 — Fotos del conductor.** `YoutubeBrand` gana `host_photos`: lista de
`{path, gesture}` con ruta absoluta que debe existir. El perfil `canal_principal.youtube.json` anota las cuatro fotos verdes.
Prueba: un perfil con una foto inexistente se rechaza.

**Hito 2 — Edición con referencia.** `OpenAIImages.edit(prompt, images)` llama a
`images.edit` con el fondo sin texto y la foto del conductor, 1536×1024 y PNG, sin reintentos automáticos. Sin prueba propia: se prueba en el Hito 3
con un generador falso.

**Hito 3 — Portada con el conductor.** Un módulo nuevo, encargado por Postproducción:
toma el fondo sin texto de la miniatura vigente y una foto, pide la edición (reserva
`images` y deja recibo), compone el texto igual que la miniatura y la manda a
Production Reviewer con la foto de referencia. Un rechazo genera otra; repetir no paga
dos veces. La instrucción del revisor gana la excepción del conductor. Prueba: un
rechazo genera otra portada y reanudar no vuelve a llamar.

**Hito 4 — Armado y documentación.** `produccion producir` y `video ensamblar` la
generan al armar; `arquitectura/video_base.md`, `estructura_proyecto.md`, `AGENTS.md`
e `index.md`. Prueba real con un video nuevo.

## Concrete Steps

Desde `/ruta/local/produccion3`:

    uv run python -m pytest tests/<prueba del hito> -q
    uv run python -m pytest -q   # suite completa antes de cada commit

## Validation and Acceptance

Con un video nuevo en `READY_FOR_EDIT`, el armado deja la portada para YouTube: la
escena y el texto de la miniatura, con el conductor reconocible a la derecha y sin
otras personas. La miniatura de adentro del video sigue sin rostro. Repetir no vuelve
a pagar. Pruebas (2): perfil con foto inexistente y rechazo con reanudación.

## Idempotence and Recovery

Cada edición reserva una imagen y deja recibo; cada revisión, una llamada de Gemini.
Se reutilizan mientras el archivo siga intacto. Una foto faltante o cambiada detiene
la portada con un mensaje claro sin tocar los videos.

## Artifacts and Notes

Costo extra por video: 1 imagen (con referencia, algo más cara) y 1 revisión de
Gemini, más los reintentos.

## Interfaces and Dependencies

Sin dependencias nuevas: `images.edit` del SDK de OpenAI ya instalado.
