# Contenido Humano, Música y YouTube — Hito 7

El Hito 7 produce textos y guías verificables, sin generar videos, descargar
música ni publicar en YouTube. Los cuatro especialistas usan el guion y brief
aprobados y el mismo manifiesto de cortes que consumen Audio y Visual.
En `comercial_automatico`, el corredor ejecuta estos especialistas, produce la
miniatura mediante Visual Asset Producer y envía textos y PNG a revisión Gemini.

## Contenido humano

Host Segments Writer entrega `08_conductor/segmentos_v001.json` y su vista
Markdown. Intro y outro viven fuera de la numeración de cortes; las apariciones
intermedias usan `camara_NNN` y se relacionan con cortes existentes. Cada segmento
separa `spoken_text`, el texto literal para decir o entregar a GeminiFlow, de
encuadre, tono, gesto y ambiente. La vista incluye el texto una sola vez y pide
mantenerlo literalmente al generar el video. Cada segmento dura de 5 a 20 segundos
y tiene como máximo 55 palabras. La introducción termina en «Acompáñame.» y la
salida en «Seguimos.»; el motor rechaza y vuelve a pedir lo que no cumpla.

El motor declara un MP4 pendiente bajo la carpeta correspondiente para cada
segmento. Producir el texto no crea esos archivos. El usuario puede grabarlos o
generarlos externamente y colocarlos en la ruta indicada por `project.json`.

## Música

Music Producer entrega `07_musica/guia_musical_v001.json` y una vista Markdown.
Las escenas `escena_NNN` dividen todos los cortes una vez y en orden. Sus límites
responden a cambios narrativos, emocionales o argumentales, nunca a una cuota fija
de cortes. Cada escena incluye título, función narrativa, intención musical,
energía, tempo aproximado, instrumentación, atmósfera, búsqueda, filtros, elementos
a evitar, transición y nivel bajo la voz. La tabla de selección inicia vacía; el
especialista no busca, elige ni descarga pistas.

Por escena se registra como pendiente `07_musica/escena_NNN_pista.mp3`. El usuario
busca y elige en la Biblioteca de audio de YouTube. Al recibir el archivo, el
motor exige enlace y atribución; cuando no sea obligatoria, debe declararse esa
condición explícitamente en vez de dejar el campo vacío.

Después de la entrega, y solo si se pide `--musica lyria`, Music Track Producer
genera las pistas instrumentales a partir de esta guía, sin modificarla. Esa ruta
no cambia el pendiente del paquete ni añade un checkpoint; se describe en
[video base](video_base.md#música).

## Empaque y metadatos

Packaging Producer guarda `09_empaque_youtube/empaque_v001.json` y Markdown con
una promesa, pareja principal y hasta cuatro alternativas. Cada opción contiene
título, texto y composición de miniatura, complementariedad y defensa factual.
El título admite hasta 60 caracteres; el texto de miniatura, hasta cuatro palabras;
y `thumbnail_elements`, hasta tres elementos. La promesa debe comenzar pronto,
usar lenguaje general y evitar urgencia o emociones no respaldadas. La miniatura
queda pendiente en `09_empaque_youtube/miniatura_v001.png` durante la operación
aislada o supervisada. En comercial, el fondo se genera con el modelo de imágenes,
el copy se compone una sola vez de forma local y Gemini revisa el PNG resultante.

Si el usuario corrige únicamente ese texto, `youtube revisar-texto-miniatura`
crea una versión local nueva del empaque, conserva intactas las anteriores,
invalida los metadatos derivados y abre una miniatura pendiente con el mismo
número de versión. La operación no llama a un modelo ni modifica un PNG.

`youtube revisar-titulo --titulo 'TÍTULO'` hace lo mismo con el título elegido
por el usuario. En `comercial_automatico` ambas correcciones funcionan también
sobre un video ya entregado: el proyecto vuelve a `PRODUCTION` solo para empaque,
miniatura, metadatos, Control y Entrega; guion, audio y visuales no se tocan.
Packaging Producer no sobrescribe una revisión local. Si la escena de la
miniatura no cambió, el motor recompone el copy sobre el fondo ya producido, sin
generar otra imagen. Gemini revisa igualmente el empaque y el PNG resultantes, y
Control valida la procedencia siguiendo la revisión hasta el empaque que escribió
el modelo.

La pareja principal alimenta Metadata Producer como propuesta vigente; no se
registra una tercera aprobación humana ni se afirma que el usuario la eligió.
Metadata guarda descripción, hashtags, etiquetas y notas. En esta etapa no hay
tiempos finales, por lo que los capítulos deben quedar vacíos. Ningún componente
autentica, publica o programa contenido en YouTube.

Cada versión comercial de miniatura conserva el original generado, la composición,
hashes y recibos. Si el rechazo corresponde al layout, puede recomponerse
localmente desde el original ya recibido sin reservar otra imagen; el nuevo recibo
enlaza al padre y Gemini revisa los bytes nuevos. Tres rechazos de una versión
regresan el diagnóstico a Packaging Producer para crear otra propuesta, sin una
cuarta revisión de los mismos bytes.

## Modelos, artefactos y recuperación

Los modelos se eligen exclusivamente en `.env_modelos` mediante
`OPENAI_MODEL_HOST_SEGMENTS_WRITER`, `OPENAI_MODEL_MUSIC_PRODUCER`,
`OPENAI_MODEL_PACKAGING_PRODUCER` y `OPENAI_MODEL_METADATA_PRODUCER`. Elegir
`--ejecutor openai` inicia esas llamadas en operación aislada; el corredor
comercial usa el perfil multiproveedor fijado. La opción manual inicial es
simulada. La clave sigue en `.env` y nunca se copia a un proyecto.

Cada JSON conserva ID del proyecto, artefacto, versión, estado, solicitud, agente,
ejecutor, modelo, contrato y hash de instrucciones. `project.json` contiene el ID
activo, tarea y pendientes. La respuesta del modelo se guarda antes de aplicar el
artefacto: una repetición compatible recupera o conserva trabajo; un resultado
externo incierto exige reconciliar la reserva con autor y evidencia antes de un
`--reintentar-seguro`. No se mezclan modos reales y simulados en un proyecto.

Para un archivo externo ya colocado en su ruta, los comandos `humano registrar`,
`musica registrar` y `youtube registrar-miniatura` reciben un JSON con
`artifact_id`, SHA-256, origen, persona que registra y, cuando corresponda, enlace
y atribución. El registro verifica archivo, tamaño, ruta y hash; crea un recibo en
`10_manifiestos/` y cambia el estado a `produced`. Nunca copia archivos externos,
los reemplaza, ni certifica calidad, formato, derechos o fidelidad. Todo permanece
pendiente de Control y Entrega.

En modo supervisado, `youtube aprobar-miniatura --confirmar` registra la revisión
humana sobre la miniatura vigente ya producida. Conserva versión, hash, persona y
fecha en `10_manifiestos/`; no crea otro checkpoint, no altera la imagen y es
idempotente. En comercial, la revisión independiente de Gemini sustituye ese paso
operativo y no fabrica una aprobación humana.

Los originales JSON/Markdown son inmutables. Una interrupción durante el registro
se recupera mediante `produccion proyecto recuperar`. Repetir la misma salida o
el mismo recibo conserva revisión y bytes. Archivos modificados, enlaces simbólicos,
hashes o procedencias distintos se rechazan.

Si cambian las instrucciones o entradas de un especialista del Hito 7, el motor
habilita una revisión nueva y conserva la anterior: por ejemplo, `empaque_v002`
reemplaza el puntero vigente sin sobrescribir `empaque_v001`. Los recursos externos
pendientes también conservan su versión correspondiente. Una corrección humana de
copy sigue la misma regla de inmutabilidad y queda registrada como tarea local.
