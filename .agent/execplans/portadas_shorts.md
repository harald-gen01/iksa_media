# Portadas de los shorts de las ramas

## Purpose / Big Picture

Cada short de una rama sale con su portada: la imagen fija que se ve antes de
reproducir y en la cuadrícula. Antes el usuario las hacía a mano. Ahora
`produccion rama facebook` deja `READY_FOR_EDIT/short_NN/portada.jpg` junto al video.

## Progress

- [x] 2026-10-23 — Diseño acordado con el usuario: fondo generado (opción A), sin
  rostros, texto en el cuadrado central y flechas o velas decorativas permitidas.
- [x] 2026-10-23 — Código: `ramas/portadas.py`, `portada_fondo.py`,
  `portada_cuadro.py`, `contratos_portada.py`, agentes `cover_producer` y
  `cover_reviewer`, paso en `flujo.py` y portada en la entrega. Prueba 7
  (`tests/test_ramas_portadas.py`). Vista sin gasto de la composición.
- [ ] Validación con el siguiente video real, con el OK de gasto del usuario
  (3 llamadas de OpenAI, 3 imágenes y 3 de Gemini, más reintentos).

## Surprises & Discoveries

- **Especificación oficial de Meta** ([IG User Media, Instagram Graph API](https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media),
  consultada el 2026-10-23): portada de Reel en JPEG, 8 MB como máximo, sRGB,
  recomendada 9:16. Al compartir el Reel al feed se usa el cuadrado 1:1 del
  centro. No hay especificación oficial para la cuadrícula del perfil ni para
  portadas de Facebook.
- La frase rechazada no puede volver al productor como nota de texto libre (regla de
  `domain/output_rejection.py`); vuelve como entrada estructurada con la portada
  anterior y la revisión, igual que el ciclo guionista → revisor.

## Decision Log

- Agente aparte, `cover_producer`, en vez del guionista: cambiar el contrato del
  guionista reescribiría los shorts de cualquier video en curso.
- Una llamada del productor por short, no una por video: cada rechazo de frase se
  corrige solo en su short y con su propio recibo.
- El motor compone la frase (Impact, blanca con contorno negro, última línea en
  amarillo 253, 212, 101, como las portadas manuales del usuario); la IA nunca
  escribe texto. Zona de texto 440–1080 px, dentro del cuadrado central (420–1500).
- Los rechazos de frase y de fondo cuentan juntos; al llegar a
  `max_resource_revisions` el short se detiene con `COVER_REVIEW_LIMIT`.

## Validation and Acceptance

`uv run produccion rama facebook --ruta <video nuevo> --perfil <canal.json>` deja
una `portada.jpg` de 1080×1920 por short, sin rostros ni texto generado, con la
frase completa dentro del cuadrado central. Repetir el comando no vuelve a pagar.

## Outcomes & Retrospective

Pendiente de la validación real.
