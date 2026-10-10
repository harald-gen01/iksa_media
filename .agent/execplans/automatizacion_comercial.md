# Automatizar el motor comercial después del Research Brief

Estado: **CERRADO** — Hitos A–G implementados; piloto real en `READY_FOR_EDIT`.

Acta de cierre conforme a [`.agent/PLANS.md`](../PLANS.md). La versión íntegra,
con la bitácora de cada hito y de los pilotos, se consulta en Git:

    git show a53a980:.agent/execplans/automatizacion_comercial.md

## Qué entregó

El modo `comercial_automatico`: una aplicación local con credenciales del cliente
(BYOK) donde OpenAI escribe y produce, Gemini valida y audita, y el código
comprueba contratos, hashes, cifras, fuentes, cobertura y estado.

| Hito | Resultado |
| :--- | :--- |
| A | Modos `supervisado` y `comercial_automatico`; promoción técnica del guion sin aprobación humana. |
| B | Gemini para Validator y Claim Auditor; enrutamiento por rol con `PROVIDER_<ROL>` y `MODEL_<ROL>`. |
| C | Ciclos editoriales autónomos, promoción multiproveedor ligada al perfil y enmiendas versionadas con reauditoría. |
| D | Política de consumo, reserva de cuota antes de llamar y corredor `flujo automatico` reanudable. |
| E | Audio técnico y unión, recursos visuales y miniatura física con revisión independiente de Gemini. |
| F | Control comercial y publicación recuperable de `READY_FOR_EDIT`. |
| G | Piloto comercial real hasta `READY_FOR_EDIT` con una sola aprobación humana, la del brief. |
| H | Calidad visual de origen: evidencia real para todo dato material y composición determinística para explicaciones. |

Trabajo posterior al cierre: descarga automática de PDF y HTML por cada URL del
brief, detección de páginas anti-bot y sustitución versionada mediante aportes
manuales cuando la descarga falla.

## Dónde quedó documentado

- Modos, checkpoints y promoción: [`AGENTS.md`](../../AGENTS.md) y
  `arquitectura/flujo_produccion.md`.
- Perfiles y proveedores: `arquitectura/enrutamiento_proveedores.md`.
- Política de consumo y corredor: `arquitectura/consumo_automatico.md`.
- Producción y revisiones: `arquitectura/produccion_automatica.md`,
  `arquitectura/departamento_audio.md` y `arquitectura/departamento_visual.md`.
- Fuentes, snapshots y aportes: `arquitectura/evidencia_documental.md`.
- Instalación BYOK, privacidad y entrega: `arquitectura/entrega_comercial.md`.
- Operación diaria: `arquitectura/operacion.md` y [`README.md`](../../README.md).

## Invariantes que siguen vigentes

- Ningún modelo modifica `project.json`, aprueba su propia salida ni registra una
  decisión; quien revisa es independiente de quien produjo.
- Una autorización automática es una decisión técnica de política ligada a
  versión y hash; nunca se guarda como aprobación humana.
- No existe una cuarta ronda de Validator ni una cuarta revisión de los mismos bytes.
- El consumo real exige perfil, credenciales y política; un cambio de límites es
  una política nueva y no reinicia el consumo acumulado.
- Solo los MP4 del conductor y las pistas musicales pueden quedar pendientes.
- Versión SaaS, Gemini Flow, edición y publicación quedan fuera.

## Qué quedó sustituido

Este plan dejó una aprobación humana por video, la del Research Brief. La elimina
`auditoria_escalabilidad_cero_toques.md`, que es el plan activo.
