# Contenido Humano, Música y YouTube — Hito 7

El Hito 7 produce textos y guías verificables, sin generar videos, descargar
música ni publicar en YouTube. Los cuatro especialistas usan el guion y brief
aprobados y el mismo manifiesto de cortes que consumen Audio y Visual.

## Contenido humano

Host Segments Writer entrega `08_conductor/segmentos_v001.json` y su vista
Markdown. Intro y outro viven fuera de la numeración de cortes; las apariciones
intermedias usan `camara_NNN` y se relacionan con cortes existentes. Cada segmento
separa `spoken_text`, el texto literal para decir o entregar a GeminiFlow, de
encuadre, tono, gesto y ambiente. La vista incluye el texto una sola vez y pide
mantenerlo literalmente al generar el video.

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

## Empaque y metadatos

Packaging Producer guarda `09_empaque_youtube/empaque_v001.json` y Markdown con
una promesa, pareja principal y hasta cuatro alternativas. Cada opción contiene
título, texto y composición de miniatura, complementariedad y defensa factual.
El título admite hasta 60 caracteres; el texto de miniatura, hasta cuatro palabras;
y `thumbnail_elements`, hasta tres elementos. La promesa debe comenzar pronto,
usar lenguaje general y evitar urgencia o emociones no respaldadas. La miniatura
queda pendiente en `09_empaque_youtube/miniatura_v001.png`.

Si el usuario corrige únicamente ese texto, `youtube revisar-texto-miniatura`
crea una versión local nueva del empaque, conserva intactas las anteriores,
invalida los metadatos derivados y abre una miniatura pendiente con el mismo
número de versión. La operación no llama a un modelo ni modifica un PNG.

La pareja principal alimenta Metadata Producer como propuesta vigente; no se
registra una tercera aprobación humana ni se afirma que el usuario la eligió.
Metadata guarda descripción, hashtags, etiquetas y notas. En esta etapa no hay
tiempos finales, por lo que los capítulos deben quedar vacíos. Ningún componente
autentica, publica o programa contenido en YouTube.

## Modelos, artefactos y recuperación

Los modelos se eligen exclusivamente en `.env_modelos` mediante
`OPENAI_MODEL_HOST_SEGMENTS_WRITER`, `OPENAI_MODEL_MUSIC_PRODUCER`,
`OPENAI_MODEL_PACKAGING_PRODUCER` y `OPENAI_MODEL_METADATA_PRODUCER`. Elegir
`--ejecutor openai` es la única forma de iniciar esas llamadas; la opción inicial
es simulada. La clave sigue en `.env` y nunca se copia a un proyecto.

Cada JSON conserva ID del proyecto, artefacto, versión, estado, solicitud, agente,
ejecutor, modelo, contrato y hash de instrucciones. `project.json` contiene el ID
activo, tarea y pendientes. La respuesta del modelo se guarda antes de aplicar el
artefacto: una repetición compatible recupera o conserva trabajo; un resultado
externo incierto exige `--reintentar` explícito. No se mezclan modos reales y
simulados en un proyecto.

Para un archivo externo ya colocado en su ruta, los comandos `humano registrar`,
`musica registrar` y `youtube registrar-miniatura` reciben un JSON con
`artifact_id`, SHA-256, origen, persona que registra y, cuando corresponda, enlace
y atribución. El registro verifica archivo, tamaño, ruta y hash; crea un recibo en
`10_manifiestos/` y cambia el estado a `produced`. Nunca copia archivos externos,
los reemplaza, ni certifica calidad, formato, derechos o fidelidad. Todo permanece
pendiente de Control y Entrega.

`youtube aprobar-miniatura --confirmar` registra la revisión humana sobre la
miniatura vigente ya producida. Conserva versión, hash, persona y fecha en
`10_manifiestos/`; no crea otro checkpoint, no altera la imagen y es idempotente.

Los originales JSON/Markdown son inmutables. Una interrupción durante el registro
se recupera mediante `produccion proyecto recuperar`. Repetir la misma salida o
el mismo recibo conserva revisión y bytes. Archivos modificados, enlaces simbólicos,
hashes o procedencias distintos se rechazan.

Si cambian las instrucciones o entradas de un especialista del Hito 7, el motor
habilita una revisión nueva y conserva la anterior: por ejemplo, `empaque_v002`
reemplaza el puntero vigente sin sobrescribir `empaque_v001`. Los recursos externos
pendientes también conservan su versión correspondiente. Una corrección humana de
copy sigue la misma regla de inmutabilidad y queda registrada como tarea local.
