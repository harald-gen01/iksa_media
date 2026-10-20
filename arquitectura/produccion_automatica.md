# Producción automática — Hito E

El corredor comercial continúa después de la promoción editorial y los cortes.
E produce y revisa entregables; desde F, Control y empaquetado cierran el recorrido
en `READY_FOR_EDIT`. G quedó demostrado mediante un piloto comercial real con una
sola aprobación humana del Research Brief.
Consultar [Control y operación comercial](entrega_comercial.md).

Desde la raíz del repositorio, con el proyecto y política ya registrados:

```sh
uv run produccion flujo automatico --ruta RUTA_ABSOLUTA --ejecucion simulada --max-acciones 100
uv run produccion flujo automatico --ruta RUTA_ABSOLUTA --ejecucion real
uv run produccion flujo estado --ruta RUTA_ABSOLUTA
uv run produccion proyecto verificar --ruta RUTA_ABSOLUTA
```

`--ejecucion real` requiere credenciales, perfil fijado y cuota disponible. No
mezclar ambas ejecuciones en un proyecto. `ACTION_LIMIT` permite repetir el
comando; no borra entregas ni reinicia presupuesto. No existe aprobación humana
nueva del guion, lote de audio o miniatura en este corredor. Una nueva versión de
brief sí requiere aprobación humana. Música y MP4 del conductor quedan a cargo
del usuario; no se llama a Gemini Flow ni se edita o publica por su cuenta.

## Proveedores y controles

- OpenAI conserva todos los autores. Gemini ejecuta `production_reviewer` con
  `PRODUCTION_REVIEW_MODEL`, obligatorio en `.env_modelos`; no hereda otro modelo.
  El rol y sus instrucciones se fijan en el perfil de ejecución.
- Al corregir, Visual Producer recibe en `previous_plan` su plan vigente y
  devuelve el plan completo, cambiando solo los recursos que el diagnóstico
  señala. El plan corregido registra `previous_plan_id` en su procedencia.
- Un recurso cuyo visual no cambió entre versiones del plan hereda archivo, recibo
  y verificación del manifiesto anterior, y su prompt conserva la misma clave por
  contenido; no se vuelve a generar ni a revisar. Un recurso rechazado nunca se
  hereda. El revisor de una imagen recibe solo su recurso del plan, no el plan
  completo. Los planes producidos antes de esta regla conservan sus claves y
  revisiones originales.
- `OPENAI_MODEL_IMAGE_GENERATOR` fija el modelo de imágenes compatible con Images
  API y salida PNG. Generación narrativa y fondo de miniatura reservan una imagen
  antes de llamar, sin reintentos automáticos del SDK. Solo los prompts generativos
  reciben revisión previa; el copy de miniatura se compone localmente y los bytes
  finales siempre requieren revisión Gemini.
- ElevenLabs usa la voz y modelo configurados. Reserva caracteres antes de cada
  corte. FFmpeg verifica MP3 a 44.1 kHz/192 kbps, decodificación, duración y silencios;
  el contrato verifica correspondencia texto/corte y orden. La unión conserva ese
  orden sin recodificar. Son controles técnicos, no reconocimiento del habla.
- Se rechazan duración nula o de 300 segundos, más de 45 % de silencio, silencio
  continuo de tres segundos y velocidades fuera de 0.8–5 palabras por segundo.
  Estas heurísticas pueden rechazar pausas intencionales: no equivalen a juicio
  editorial. En simulación se omiten silencio/velocidad, no decodificación.
- Un fallo técnico cierto habilita regenerar solo el corte fallido, sujeto a
  cuota. Tres fallos técnicos de un corte detienen la producción.

Los textos de plan visual, prompts, conductor, música, packaging y metadata
reciben revisiones separadas APROBADO/CORREGIR. El diagnóstico vuelve al autor
original, nunca convierte a Gemini en Writer. Cada imagen se revisa contra sus
bytes y entradas exactas. El adaptador no envía identidad/modelo del autor. El plan
visual y cada imagen llevan además el texto que dice la voz en sus cortes, para
que el revisor rechace una placa con cifras que no se narran ahí o con el mismo
texto que otra.
La miniatura se evalúa junto con título y propuesta editorial. Tres rechazos de
una versión de miniatura regresan a Packaging Producer para crear una propuesta
nueva; no autorizan una cuarta revisión de los mismos bytes. Los demás recursos
bloquean al agotar su línea de revisiones. Reiniciar el proceso no borra el
historial.

El acto de cada recurso es metadata narrativa de producción. Cuando Script Cutter
no recibe fronteras de actos, Visual Producer debe inferirlas de la progresión del
guion aprobado y usar etiquetas breves y estables; no altera texto ni audio y no
afirma hechos nuevos. `Acto no identificado` y `Sin acto identificado` se rechazan
localmente antes de reservar una revisión Gemini. Una revisión explícita del
perfil por cambio de instrucciones inicia una nueva línea de revisión para el
contrato corregido; conserva los rechazos históricos, pero no los cuenta contra
la versión nueva.

## Evidencia y render determinístico

Evidencia real solo desde la URL exacta del brief: imágenes directas o PDF. Se
conservan original, URL, hash y ubicación; Gemini recibe original y composición.
Los PDF se renderizan completos por página, por `#page=N` o coincidencia literal
inequívoca del dato. No hay OCR, reconstrucción sintética ni seguimiento automático
de redirecciones. Como recurso visual, HTML, login, paywall, fuente ausente o
adjuntos de más de 12 MB en conjunto quedan bloqueados; requieren una fuente/plan
compatible, no una imagen generada. Claim Auditor sí admite snapshots textuales de
HTML estático conforme a `evidencia_documental.md`. Se rechazan redes privadas y
la conexión fija una IP pública validada.

Explicativos: recetas `card` y `bars` con Pillow/Matplotlib. Barras admiten dos
valores positivos de la misma unidad, sin conversiones; cantidades, etiquetas y
extractos se comprueban literalmente contra la fuente del brief antes de aceptar
el plan o reservar Gemini. Título y cuerpo se renderizan en capas separadas. Una
receta ausente, mapas o diagramas no compatibles bloquean con
`RENDER_SPEC_REQUIRED`. No se reemplaza una gráfica por una imagen generativa ni
se ejecuta código del modelo.

## Recuperación

Respuestas binarias y recibos se guardan antes de publicar el recurso. Una caída
tras recibirlos permite recuperarlos sin otra llamada. Una reserva sin respuesta
cierta bloquea con `UNKNOWN_EXTERNAL_RESULT`; requiere `consumo resolver`, con
autor y evidencia, antes de permitir otro intento. `not_sent` libera cuota;
`consumed` conserva cuota y exige además `--reintentar-seguro`.
Los originales rechazados se conservan. Un archivo ajeno o modificado no se pisa.
Si Gemini rechaza únicamente la composición de una miniatura, el corredor puede
reutilizar el original íntegro ya recibido y recomponer localmente franja, copy y
elementos planos. El nuevo recibo enlaza al recibo padre, no reserva otra imagen y
el PNG resultante vuelve a Gemini. Una reserva externa incierta sigue requiriendo
resolución explícita y no queda ocultada por esa recomposición.

Una revisión nueva del perfil es explícita; cambiar el modelo de imágenes con
recursos activos invalida derivados y requiere una nueva producción editorial.
Cambiar Gemini invalida las revisiones de producción, no crea aprobaciones.

Referencias verificadas para los adaptadores: [OpenAI Images API](https://developers.openai.com/api/docs/guides/image-generation)
y [Gemini: comprensión de imágenes](https://ai.google.dev/gemini-api/docs/image-understanding).
Las pruebas interceptan HTTP del SDK y ejecutan un recorrido multiproveedor con
servicios ficticios. El Hito G se cerró además con un piloto real en
`READY_FOR_EDIT`; la suite final aprobó 461 pruebas y la verificación del proyecto
reportó cero errores.

## Replanteamiento automático tras tres rechazos

Cuando un recurso acumula tres rechazos del revisor, el corredor no se detiene de
inmediato. Si la corrección de ese recurso corresponde a un autor (plan visual,
prompts, imágenes narrativas o explicativas, textos del conductor, música,
empaque o metadatos), registra `10_manifiestos/replanteamiento_<hash>.json` y
abre una segunda ronda de hasta tres revisiones. Ese archivo reúne los
diagnósticos de los tres rechazos y es lo que recibe el autor en su siguiente
intento, con la instrucción de proponer un enfoque distinto en vez de ajustar la
versión anterior.

Topes: un solo replanteamiento por recurso y guion; al agotar la segunda ronda el
proyecto queda en `REVIEW_LIMIT`. El contador vive en el manifiesto del proyecto,
así que reiniciar el corredor no lo reinicia, y toda llamada sigue contando
contra la política de consumo. La evidencia de fuente (`source_only`) no se
replantea, y la miniatura conserva su propia salida: tres rechazos devuelven la
propuesta a Packaging Producer.
