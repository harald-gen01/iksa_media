# Construir el motor local de producción multiagente

Estado: **CERRADO** — Hitos 1–9 aceptados el 2026-09-07.

Acta de cierre conforme a [`.agent/PLANS.md`](../PLANS.md). La versión íntegra,
con la bitácora de cada hito, se consulta en Git:

    git show 37221b2:.agent/execplans/motor_produccion.md

## Qué entregó

Una aplicación local de línea de comandos (`produccion`) que lleva un video desde
una idea hasta un paquete `READY_FOR_EDIT` en una carpeta externa al repositorio.

| Hito | Resultado |
| :--- | :--- |
| 1 | Paquete `motor-produccion`, `.venv` con uv, `doctor` y configuración sin secretos en código. |
| 2 | `project.json` versionado, hashes, escritura atómica, perfiles de canal y verificación de integridad. |
| 3 | Catálogo de 19 roles con instrucciones, esquemas estrictos y ejecutores simulado y OpenAI. |
| 4 | Investigación y Editorial: brief, Writer, Validator con tres pasadas como máximo y Claim Auditor. |
| 5 | Script Cutter, síntesis ElevenLabs recuperable y unión de audio por stream copy. |
| 6 | Plan visual por cortes, recursos con procedencia y revisión semántica por hash. |
| 7 | Segmentos del conductor, guía musical, empaque y metadatos de YouTube. |
| 8 | Production Validator y Production Packager con publicación atómica. |
| 9 | Recorrido completo, operación, reanudación y un piloto real hasta `READY_FOR_EDIT`. |

## Dónde quedó documentado

- Contrato de agentes y estado compartido: [`AGENTS.md`](../../AGENTS.md).
- Estructura de carpetas de un video: `arquitectura/estructura_proyecto.md`.
- Flujo y transiciones: `arquitectura/flujo_produccion.md`.
- Audio, Visual, Hito 7, Control y Entrega: `arquitectura/departamento_audio.md`,
  `arquitectura/departamento_visual.md`, `arquitectura/hito7_contenidos.md`,
  `arquitectura/control_entrega.md`.
- Operación y reanudación: `arquitectura/operacion.md` y [`README.md`](../../README.md).

## Invariantes que siguen vigentes

- `ProjectStore` es la única frontera de persistencia; toda escritura es atómica y
  está ligada a versión y SHA-256.
- Un artefacto autorizado no se sustituye: se crea una versión nueva.
- Un resultado externo recibido se recupera sin repetir la llamada ni el gasto.
- Control y Entrega resuelven recursos desde manifiestos activos; las versiones
  históricas se conservan y no se empaquetan.
- Las pruebas no consumen red ni APIs.
- La edición en iMovie y la publicación en YouTube no forman parte del motor.

## Qué quedó sustituido

Este plan se construyó con dos checkpoints humanos por video: aprobación del
Research Brief y aprobación del guion. La aprobación del guion fue reemplazada
por la promoción automática en `automatizacion_comercial.md`. La aprobación del
brief se elimina en `auditoria_escalabilidad_cero_toques.md`. El recorrido
vigente no pide validaciones humanas por video.

## Qué quedó fuera

- Importación general de proyectos externos sin manifiesto.
- Edición versionada de cortes después de producir audio.
- Revisión de los archivos anteriores al Hito 5 que exceden 150 líneas.
