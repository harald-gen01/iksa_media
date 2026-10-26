# Consumo y reanudación comercial — Hitos D–G

`flujo automatico` ejecuta una acción persistente a la vez en proyectos
`comercial_automatico`. En real exige el perfil de proveedores y una política
registrada. OpenAI escribe; Gemini valida y audita. No hay checkpoint
humano: cada brief, incluido el de un replanteamiento, recibe una autorización
técnica de política ligada a su versión y hash.

El recorrido implementado automatiza Investigación, Editorial, cortes, audio,
visuales, contenidos de producción, revisiones, Control y entrega atómica hasta
`READY_FOR_EDIT`. Consultar
[producción automática](produccion_automatica.md). Los comandos departamentales
continúan disponibles. Un proyecto que ya llegó a `READY_FOR_EDIT` se reconoce
como completo. Las pruebas usan proveedores locales o transportes interceptados;
G comprobó además el recorrido con proveedores reales.

## Política por proyecto

La política autoriza proveedores y cantidades discretas. Se registra con autor,
fecha y motivo en `10_manifiestos/politica_consumo_vNNN.json`, aprobado e
inmutable. Cada revisión conserva ID y hash de la anterior. Los límites nuevos
se aplican al consumo acumulado de toda la vida del proyecto; no reinician cuota.
Repetir los mismos límites conserva la versión existente.

## Política comercial predeterminada

Este bloque es la fuente canónica para todo proyecto nuevo en modo
`comercial_automatico`. El motor lo valida y registra automáticamente como una
instantánea inmutable ligada al proyecto.

<!-- CONSUMPTION_POLICY_CANONICAL_START -->
```json
{
  "providers": ["openai", "gemini", "elevenlabs"],
  "openai_calls": 100,
  "gemini_calls": 150,
  "elevenlabs_characters": 20000,
  "images": 50,
  "music_tracks": 16,
  "max_attempts_per_work": 10,
  "max_resource_revisions": 6,
  "provider_terms_accepted": true
}
```
<!-- CONSUMPTION_POLICY_CANONICAL_END -->

Son techos acumulados, no consumo esperado ni cuotas que deban agotarse. El
corredor se bloquea antes de iniciar una operación que exceda cualquiera de ellos;
no los amplía automáticamente.

`music_tracks` limita las pistas que Music Track Producer genera después de la
entrega. Cada versión de una escena cuenta una unidad, también las que el
proveedor respondió sin audio utilizable. Una política que no declara el campo
no permite generar música. Agotar este límite no bloquea el video: la escena
queda sin pista y el video base se entrega. Véase
[video base](video_base.md#música).

`provider_terms_accepted` registra aceptación de las condiciones de los
proveedores elegidos. La ejecución real les transmite los materiales necesarios
para su tarea. Research Producer puede usar las herramientas de investigación
permitidas por su contrato; Claim Auditor recibe únicamente los snapshots y URLs
del Research Brief aprobado, sin Google Search ni descubrimiento de fuentes
nuevas. Las claves permanecen en `.env`. Esta aceptación operativa se registra
al configurar consumo y no es una aprobación editorial.

`openai_calls` y `gemini_calls` son cuotas conservadoras de llamadas al modelo:
Research OpenAI reserva tres, el máximo de turnos configurado; los demás roles
reservan una. Una respuesta recibida conserva el cargo reservado aunque Research
haya terminado antes. No son precios, tokens, ni un límite monetario de la cuenta
externa. Las herramientas alojadas del proveedor no tienen cuotas independientes
en esta política. `elevenlabs_characters` suma el texto exacto de cada corte
intentado. `images` cuenta cada generación externa reservada; renders
determinísticos, adquisición de evidencia y recomposición local no consumen esa
cuota. `max_resource_revisions` limita nuevas versiones del mismo recurso. La política
canónica lo fija en 3; una política registrada para un video admite hasta 10.

`max_attempts_per_work` limita intentos de las mismas entradas, modelo y rol.
`max_resource_revisions` limita versiones nuevas adicionales a la inicial, por
rol, ciclo editorial y versión de instrucciones; en audio, por guion y corte.
Una revisión explícita del perfil que cambia las instrucciones abre una línea de
revisión nueva sin borrar ni liberar el consumo histórico. Las tres rondas de
Validator siguen sujetas a su límite editorial independiente.
La segunda tanda de Investigación, que el corredor abre por política, amplía solo el
espacio de versiones de Research Producer hasta completar los candidatos de esa
tanda. No cambia el valor canónico ni amplía revisiones de otros especialistas.

## Comandos

Ejecutar desde la raíz del sistema; `RUTA` es la raíz absoluta del video elegida
por el usuario. El corredor real registra automáticamente una instantánea del
bloque canónico anterior cuando el proyecto comercial todavía no tiene política:

```sh
uv run produccion consumo estado --ruta RUTA
uv run produccion flujo automatico --ruta RUTA --ejecucion real --entrada RUTA/idea/idea.json
uv run produccion flujo automatico --ruta RUTA --ejecucion real --max-acciones 20
uv run produccion flujo estado --ruta RUTA
```

`consumo registrar --archivo LIMITES.json` se reserva para una revisión de política
explícitamente autorizada; no forma parte de la creación normal de cada proyecto.

`RUTA/idea/idea.json` es la entrada canónica dentro del proyecto. Tiene `ideas`
(lista de textos) y `audience_context` (texto), ambos proporcionados explícitamente
por el usuario. Solo se requiere al ejecutar Idea Producer. Para pruebas sin servicios, usar
`--ejecucion simulada`; no necesita política ni crea reservas reales. El modo no
puede cambiarse en el mismo proyecto.

`--max-acciones` admite de 1 a 1000. Alcanzarlo deja estado `idle` y razón
`ACTION_LIMIT`; repetir continúa con el primer pendiente. Llegar al brief no
detiene el corredor: la acción `autorizar_brief` registra
`10_manifiestos/autorizacion_brief_vNNN.json` y pasa a `WRITING`.

En ejecución comercial real, cada brief candidato debe superar primero la
adquisición y extracción determinística de todas sus fuentes. Un fallo genera un
diagnóstico `source_preflight` y vuelve automáticamente a Research Producer. El
máximo total de candidatos del ciclo es `max_attempts_per_work`, incluido el
primero. Al agotarlo, el corredor abre por política una única segunda tanda con
el mismo límite y registra `autorizacion_preflight_cNNN_b002.json` con autoridad
`commercial_policy`; no pide intervención humana. Solo al agotar también la
segunda tanda `SOURCE_PREFLIGHT_EXHAUSTED` bloquea el proyecto, sin autorizar un
brief inválido. Una fuente sustituta debe ser una URL consultada en la búsqueda
web registrada de esa ejecución, descargarse y superar la extracción; nunca se
acepta contenido generado ni una referencia recordada. Cada diagnóstico
acumula las URLs rechazadas durante el ciclo; reutilizar una se rechaza localmente
como `SOURCE_URL_PREVIOUSLY_REJECTED`, sin volver a descargarla.

## Reservas, recibos y bloqueos

Antes de una llamada real se publica una reserva en un nuevo
`10_manifiestos/consumo_vNNNNNN.json`. Las instantáneas y sus artefactos son
inmutables. El bloqueo de ejecución y la revisión del proyecto impiden reservas
concurrentes. La clave de trabajo incluye entradas, proyecto, etapa, rol, modelo,
contrato e instrucciones, pero excluye la revisión administrativa del manifiesto.

Las respuestas de modelos se guardan como
`10_manifiestos/recibo_consumo_UUID.json`, con la solicitud enviada y la respuesta
estructurada. Solo un resultado idéntico al recibo puede aplicarse. Al reanudar,
el motor comprueba las mismas entradas y adapta exclusivamente el sobre local a
la revisión administrativa vigente; no vuelve a llamar. El artefacto producido
conserva ID de intento y recibo. Los recibos son registros locales, no entregables
publicables ni cuerpos de error remotos.

ElevenLabs participa en la misma política incluso desde los comandos manuales
de audio. Sus respuestas se recuperan desde el registro de síntesis y el MP3 por
hash. El corredor comercial comprueba la política antes de cada corte, conserva
la autorización del lote y reanuda desde los resultados ya recibidos.

El campo `automation` de `project.json` separa `idle`, `running`, `blocked` y
`complete` de la etapa narrativa. Guarda acción y, al bloquear, código, mensaje
seguro e identidad del intento cuando existe. El registro operativo puede informar
integridad rota sin modificar ni autorizar el artefacto dañado.

| Código | Reanudación |
| :--- | :--- |
| `POLICY_REQUIRED` | Registrar límites autorizados. |
| `PROVIDER_NOT_ALLOWED` | Revisar proveedor o registrar la política correspondiente. |
| `CONFIGURATION_REQUIRED` | Corregir modelos o credenciales locales. |
| `BUDGET_EXHAUSTED` | Registrar límites suficientes; se conserva el consumo acumulado. |
| `ATTEMPT_LIMIT` / `REVISION_LIMIT` | Revisar entradas o ampliar explícitamente el límite pertinente. |
| `SOURCE_INACCESSIBLE` | Corregir disponibilidad; repetir intenta auditar bajo la cuota existente. |
| `SOURCE_PREFLIGHT_EXHAUSTED` | Investigación agotó sus intentos de fuentes; requiere decisión humana, sin cuarto candidato automático. |
| `UNKNOWN_EXTERNAL_RESULT` | Reconciliar la reserva con evidencia antes de otra llamada. El campo `diagnostic` del bloqueo nombra el tipo de falla. |
| `PROVIDER_LIMIT` | El proveedor respondió 429: límite de uso o saldo agotado. El intento queda `consumed` y se detiene sin reintentar. Revisar la cuenta y reanudar; no hace falta `consumo resolver`. |
| `OUTPUT_REJECTED` | Revisar el contrato; un reintento cierto requiere `--reintentar-seguro`. Un brief con URLs ajenas a la búsqueda registrada no bloquea: vuelve a Research Producer con `rechazo_fuentes_cNNN_NNN.json`. |
| `INTEGRITY_ERROR` | Restaurar o incorporar el cambio por el procedimiento del artefacto. |
| `CONTROL_BLOCKED` | Consultar `control validar`, restaurar las entradas/revisiones indicadas y repetir. |
| `RESOURCE_UNCHANGED` | La regeneración es idéntica al archivo rechazado: replantear el recurso. |
| `REVIEW_LIMIT` / `AUDIO_QUALITY_LIMIT` | Tres rechazos. En textos, prompts e imágenes que vuelven a un autor, el corredor concede antes un único replanteamiento automático; el bloqueo aparece al agotar también esa segunda ronda. Nunca se aprueba automáticamente. |
| `RENDER_SPEC_REQUIRED` | Corregir el plan con una receta determinística compatible. |

Una falla con resultado conocido no bloquea: si el proveedor respondió sin salida
aplicable (`ModelBehaviorError` de OpenAI, `gemini_invalid_result` o un 500, 502,
503 o 504 de Gemini), el corredor marca el intento como `consumed`, conserva su
cargo y repite la llamada mientras no se alcance `max_attempts_per_work`. Al
agotarlo, el último intento queda `uncertain` y bloquea. Los tiempos de espera y
los errores de conexión siguen siendo inciertos y nunca se repiten solos.

Un 429 de OpenAI, Gemini o Lyria no queda incierto. La guía de errores de Gemini
(`ai.google.dev/gemini-api/docs/troubleshooting`) lo describe como límite de
uso, y también como saldo prepagado agotado, caso en que pide no reintentar; no
dice si se cobra. Por eso el corredor marca el intento como `consumed` (protege
el límite de la política), se detiene con `PROVIDER_LIMIT` y, al reanudar, vuelve
a pedir el mismo trabajo dentro de `max_attempts_per_work`. En música, el 429
detiene el encargo y las escenas restantes quedan para el siguiente ensamblado.

Una reserva `reserved` tras una caída se trata como incierta. Ampliar presupuesto,
cambiar configuración o usar `--reintentar-seguro` no autoriza repetirla.
Cuando existe evidencia externa, registrarla explícitamente:

```sh
uv run produccion consumo resolver --ruta RUTA --intento UUID --resultado not_sent --por AUTOR --evidencia EVIDENCIA
uv run produccion consumo resolver --ruta RUTA --intento UUID --resultado consumed --por AUTOR --evidencia EVIDENCIA
```

`not_sent` indica que se comprobó que la llamada no se envió y libera esa reserva.
`consumed` conserva el cargo y marca el resultado como resuelto sin salida
aplicable; una llamada nueva requiere `--reintentar-seguro` y cuota suficiente.
En comandos manuales de audio se conserva `--reintentar-corte` y la autorización
del intento. En el corredor comercial se usa `--reintentar-seguro`, sujeto a la resolución
y política vigente. Nunca resolver por suposición ni borrar intentos.

Si existe `.project.pending.json`, ejecutar primero
`uv run produccion proyecto recuperar --ruta RUTA`. La transacción recupera el
recibo, la reserva o la salida ya guardada. Una respuesta con recibo válido se
publica sin otra llamada incluso si se indicó reintento seguro.
