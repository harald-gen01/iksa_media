# Ramas de plataforma: shorts de Facebook — acta de cierre

Cerrado el 2026-10-21. La versión íntegra del plan, con su bitácora de decisiones,
puede consultarse en el commit `d1bc611` (`git show d1bc611:.agent/execplans/facebook_reel.md`).

## Qué entregó

La investigación quedó como tronco común. Con la rama YouTube en `READY_FOR_EDIT`,
`uv run produccion rama facebook --ruta <video> --perfil <canal.json> [--youtube URL]`
produce hasta 3 shorts verticales armados y su paquete de publicación en
`<video>/ramas/facebook/READY_FOR_EDIT/`, sin tocar la rama YouTube.

- R0–R2: plataforma (`ramas/facebook/`), perfil de la rama junto al perfil del
  canal, manifiesto `rama.json` con libro de consumo propio, guionista OpenAI,
  reglas deterministas y revisor Gemini por short.
- R3: voz `eleven_v4`, un MP3 por bloque con el inspector técnico del motor.
- R4: visuales nativos 1080×1920; gráficas y tarjetas redibujadas desde su receta
  sobre el fondo de marca; escenas generadas en vertical y revisadas por Gemini.
- R5: armado estático con difuminados, portada y logo sonoro de marca, voz desde
  0.5 s y música de YouTube a 9 LU bajo la voz.
- R6: comando `produccion rama`, flujo completo reanudable (`ramas/flujo.py`) y
  entrega por renombrado con inventario, archivo de versiones anteriores y
  detección de cambios externos (`ramas/entrega.py`). El link de YouTube se guarda
  en `rama.json` y solo entra al post de la entrega.

Pruebas: 6, en `tests/test_ramas*.py` (arranque y límites; guion y revisión; voz;
visuales; armado; entrega). Verificación final: el comando real sobre un video
con la rama ya producida reutilizó todos sus recibos (cero llamadas) y publicó
la entrega; repetirlo no cambió nada.

## Dónde quedó documentado

- [`arquitectura/ramas.md`](../../arquitectura/ramas.md): tronco y ramas, comando,
  salida, reglas de los shorts y cómo agregar una plataforma.
- `AGENTS.md` (sección «Ramas de plataforma») e `index.md`.
- Reglas para los agentes en `ramas/facebook/reglas.md`; medidas, tiempos y
  niveles en `ramas/facebook/formato.json`; límites en `ramas/facebook/limites.json`.

## Decisiones que conviene recordar

- Facebook no reutiliza imágenes 16:9 de YouTube: a calzador en 9:16 se veía mal.
- Zona segura según la guía de anuncios de Meta para Instagram Reels (14 % arriba,
  35 % abajo y 6 % a los lados); no hay medida publicada para Facebook orgánico.
- `eleven_v4` solo acepta Stability y Similarity; la duración no se controla por
  velocidad.
- Una llamada fallida cuenta como consumida; no hay estado incierto en las ramas.
- Sin modo simulado: la rama solo tiene ejecución real.

## Qué quedó fuera

- Instagram y TikTok: falta su carpeta `ramas/<plataforma>/`, su perfil y su
  `.env_modelos_<plataforma>`.
- Publicar o programar: lo hace el usuario.
- El logo sonoro se generó una vez fuera del libro de la rama; es un archivo de marca.
