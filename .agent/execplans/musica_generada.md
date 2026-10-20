# Generar las pistas musicales con Lyria y entregar el video con y sin música

Estado: **ACTIVO** — hitos 1 a 4 terminados; falta la prueba real; el usuario autoriza cada hito.

Este ExecPlan se mantiene conforme a [`.agent/PLANS.md`](../PLANS.md).

## Purpose / Big Picture

Hoy el motor entrega la guía musical por escena y el usuario busca cada pista a
mano. El resultado buscado es que el usuario elija, por configuración o por
video, una de tres opciones de música:

- `ninguna` (por defecto): se entrega solo el video sin música.
- `propia`: el usuario coloca sus pistas en `07_musica/` y el motor las mezcla.
  Los derechos de esas pistas son responsabilidad del usuario.
- `lyria`: un agente nuevo genera una pista instrumental, sin voz, por escena, y
  el motor entrega dos videos: uno sin música y otro con música.

Demostración: `uv run produccion producir --idea '…' --musica lyria` termina en
`READY_FOR_EDIT` y deja en `video_final/` `video_base_v001.mp4` (sin música) y
`video_musica_v001.mp4` (con las pistas generadas), una pista por escena en
`07_musica/`, y cada pista copiada a la biblioteca de audio con su metadata.

## Progress

- [x] 2026-10-10 — Diseño acordado con el usuario (opción A, tres modos,
  biblioteca, límite de 16 pistas).
- [x] 2026-10-10 — Hito 1: agente `music_track_producer`, adaptador de Lyria y
  recurso de consumo `music_tracks`, probados con un generador ficticio.
- [x] 2026-10-10 — Hito 2: `--musica ninguna | propia | lyria` en `configurar`,
  `producir` y `video ensamblar`; cada pista mezclada declara su origen.
- [x] 2026-10-10 — Hito 3: biblioteca de audio (`--biblioteca`), una entrada por
  hash con su metadata; la copia es repetible y nunca incluye pistas aportadas.
- [x] 2026-10-10 — Hito 4: contrato en `AGENTS.md` y guías actualizadas; el
  detalle permanente vive en `arquitectura/video_base.md`.
- [x] 2026-10-10 — `coordinador_musical`: reparte las escenas sin pista, verifica
  cada entrega contra su recibo y conserva la biblioteca.
- [x] 2026-10-10 — Departamento de Postproducción: `coordinador_postproduccion`
  encarga y verifica; `video_assembler` queda como agente registrado.
- [x] 2026-10-10 — Hito 5, primera parte: Lyria real sobre un video ya entregado
  (`video ensamblar --musica lyria`): 7 de 7 pistas recibidas, mezcladas y
  copiadas a la biblioteca; el proyecto sigue verificando sin errores.
- [x] 2026-10-11 — La solicitud abre con el ánimo y el género que pide cada
  escena, incluye sus términos de búsqueda y pide 15 segundos de margen; las
  fallas de Lyria registran su motivo. Pendiente oírlo en un video real.
- [x] 2026-10-14 — Esquema exacto de la solicitud (`MusicRequest`): Music
  Producer entrega el bloque `lyria` en inglés con género y ánimo de una lista
  cerrada tomada de las guías oficiales de Lyria e intensidad; se valida al nacer
  la guía y en el Coordinador Musical antes de reservar. Sustituye la lectura de
  ánimo y género por prefijo dentro de los filtros. Pendiente oírlo en un video real.
- [x] 2026-10-14 — El Coordinador Musical encarga la guía a Music Producer y la
  verifica; todo el departamento queda bajo su jefe.
- [ ] Hito 5, segunda parte: un video nuevo completo con `producir --musica lyria`.
- [ ] El usuario escucha el resultado: ausencia de voz, calidad y empalmes.

## Surprises & Discoveries

- La librería `google-genai` 2.22 instalada ya expone `client.interactions`, la
  interfaz que Lyria requiere; no se agrega ninguna dependencia.
- Precio publicado el 2026-10-10: 0.08 USD por pieza de `lyria-3.5`, sin nivel
  gratuito. Los términos de la API de Gemini (vigentes desde 2026-03-23) dicen
  que Google no reclama propiedad sobre el contenido generado.
- Un proyecto de prueba simulado no trae política de consumo; sin política la
  generación informa `POLICY_REQUIRED` y no llama al proveedor.
- Lyria respeta la duración pedida solo de forma aproximada: en la prueba real
  entregó entre 9 segundos menos y 23 más que la escena. Una pista más corta se
  repite desde su inicio en los últimos segundos de la escena.
- Lyria no admite corregir una pista: cada intento es una generación nueva y
  pagada, y el resultado no es determinista.

## Decision Log

- 2026-10-10 — **La música se genera después de `READY_FOR_EDIT`** y no entra al
  paquete de entrega ni a su verificación. Razón: una falla de música nunca
  detiene ni invalida un video entregado, y el usuario recibe ambas versiones
  para decidir.
- 2026-10-10 — **Generar es de un agente propio** del departamento Musical;
  `music_producer` sigue definiendo el criterio y el ensamblador solo mezcla.
  Razón: cada función de producción pertenece a un agente distinto.
- 2026-10-10 — **Los especialistas no se llaman entre sí.** Dentro de un
  departamento reparte y verifica su coordinador; entre departamentos, el
  orquestador, que después de la entrega es el comando `producir` o
  `video ensamblar`. `music_producer` sigue recibiendo su encargo directo del
  corredor; emparejarlo queda fuera de este plan.
- 2026-10-10 — **El prompt se arma en código** con los campos que
  `music_producer` ya entrega. No se modifican instrucciones de agentes
  existentes.
- 2026-10-14 — **Lo que se manda a Lyria tiene un esquema en código y se
  rechaza si no cumple.** Razón: el ánimo se perdió en un video real porque la
  guía escribió «Ánimo:» y el código buscaba «Estado de ánimo:». Sustituye la
  decisión del 2026-10-10 de armar el prompt sin cambiar instrucciones: Music
  Producer ahora entrega el bloque `lyria`. Los géneros incluyen la lista
  completa de AI Studio para que otros tonos de canal sean posibles; «Dramatic»
  no está en ninguna guía y no se admite.
- 2026-10-14 — **El Coordinador Musical encarga y verifica la guía.** Sustituye
  la parte de la decisión del 2026-10-10 que dejaba a `music_producer` con su
  encargo directo del corredor. El armado del encargo y la verificación pasan
  de `Hito7Coordinator` a `orchestration/music_guide.py` sin cambiar su
  contenido: la guía vigente no se rehace. Host, Packaging y Metadata siguen en
  `Hito7Coordinator`; el archivado común (`Hito7Store`) es herramienta de apoyo.
- 2026-10-14 — **Todo lo que va a Lyria se escribe en inglés.** Ninguna guía
  oficial lo exige; sus ejemplos y su vocabulario están en inglés y así no se
  mezclan idiomas. Los textos con letras del español se rechazan (detección
  parcial). La parte en español de la guía queda para YouTube.
- 2026-10-10 — **No se diseña compatibilidad con videos anteriores.** El sistema
  está en pruebas; la capacidad se valida en un video nuevo.
- 2026-10-10 — **Si una escena falla, se mezclan las demás** y la escena queda
  sin música, informada en el resumen. Volver a armar genera solo la faltante.
- 2026-10-10 — **Reutilizar pistas de la biblioteca queda fuera**: la biblioteca
  solo guarda. Decidir si una escena usa una pista existente o genera una nueva
  se resolverá cuando existan las primeras pistas; el índice podrá pasar a un
  SQLite local sencillo.
- 2026-10-10 — **Nadie revisa por modelo que la pista no traiga voz**; lo juzga
  el usuario al oírla. Se reconsidera si Lyria ignora la instrucción.

## Outcomes & Retrospective

Sin resultados todavía.

## Context and Orientation

Términos: una *escena* es un grupo de cortes consecutivos con una misma
intención musical; la define `music_producer` en `07_musica/guia_musical_vNNN.json`
con atmósfera, energía, tempo, instrumentación, intención y lo que debe evitarse.
Una *pista* es el MP3 de una escena, `07_musica/escena_NNN_pista.mp3`.

Estado actual:

- `src/produccion/orchestration/video_assembly.py` ensambla el video base y
  calcula inicio y fin de cada escena (`domain/video_assembly.py: scene_marks`).
- `src/produccion/orchestration/video_music.py: mix_music` mezcla toda pista
  presente en `07_musica/`, nivelada 20 LU bajo la voz, con fundido cruzado
  (entrada de 2 s, salida de 5 s) y repetición si la pista es más corta.
- `src/produccion/video_cli.py: assemble_video` encadena ambos pasos y hoy
  mezcla siempre que encuentre pistas.
- `src/produccion/orchestration/consumption_budget.py` ofrece `reserve` y
  `settle`: toda llamada pagada reserva cuota contra la política del proyecto
  (`domain/consumption.py: ConsumptionLimits`) antes de ejecutarse.
- `src/produccion/agents/registry.py` enlaza cada rol con sus instrucciones y
  contratos; el perfil de ejecución de un video nuevo incluye todos los roles.
- `src/produccion/orchestration/idea_production.py: ProductionDefaults` es la
  configuración local de `.produccion.json`.

## Plan of Work

**Hito 1 — Agente, adaptador y consumo.** Se da de alta `music_track_producer`
como especialista local del departamento Musical, con su archivo
`agentes/departamentos/musical/music_track_producer.md`. `integrations/lyria.py`
envía una sola solicitud por pista, sin reintentos automáticos, y devuelve los
bytes del MP3. `domain/music_generation.py` define el prompt (siempre
«instrumental, sin voces, sin letra, sin coros», más duración y criterio de la
escena) y el recibo de cada pista. `orchestration/music_generation.py` recorre
las escenas sin archivo, reserva una unidad del recurso nuevo `music_tracks`,
genera, guarda la pista de forma atómica y registra el recibo. `ConsumptionLimits`
gana `music_tracks` (0 si la política no lo declara; 16 en la política canónica).
Prueba: con un generador ficticio se crean las pistas faltantes, no se regenera
una existente, se respeta el límite y una falla deja la escena sin pista.

**Hito 2 — Modos de música.** `ProductionDefaults.music` (`ninguna` por
defecto) y la opción `--musica` en `configurar`, `producir` y `video ensamblar`.
`assemble_video` siempre entrega el video base; genera solo con `lyria`; mezcla
con `propia` y `lyria`. Con `ninguna` y pistas presentes avisa cómo mezclarlas.
En ejecución simulada `lyria` no genera y lo informa. El manifiesto de la mezcla
registra por pista si es `aportada` o `generada` (lo es cuando su hash coincide
con un recibo); el modo no se guarda para que cambiarlo no rehaga un video igual. Prueba: los tres modos sobre un proyecto ficticio.

**Hito 3 — Biblioteca de audio.** `ProductionDefaults.audio_library`, carpeta
fuera del repositorio. Cada pista generada se copia como `pistas/<hash>.mp3` con
un `<hash>.json`: prompt, modelo, duración, atmósfera, energía, tempo,
instrumentación, proyecto, escena y fecha. Sin biblioteca configurada, solo se
omite la copia. Prueba: copia idempotente y metadata completa.

**Hito 4 — Contrato y documentación.** `AGENTS.md` (catálogo, separación de
responsabilidades y el párrafo que hoy dice que el motor no genera música),
`index.md`, `README.md`, `GUIA.md`, `arquitectura/video_base.md`,
`arquitectura/consumo_automatico.md` y `arquitectura/hito7_contenidos.md`.

**Hito 5 — Prueba real.** Un video nuevo con `--musica lyria`. Requiere
autorización explícita del usuario; gasto esperado de música: 7–8 pistas,
alrededor de 0.60 USD, con techo de 1.28 USD por las 16 del límite.

## Concrete Steps

Desde `/ruta/local/produccion3`:

    uv run ruff check .
    uv run python -m pytest
    uv run produccion configurar --raiz … --perfil … --contexto '…' \
      --contacto … --musica ninguna --biblioteca /ruta/local/biblioteca_audio
    uv run produccion producir --idea '…' --musica lyria
    uv run produccion video ensamblar --ruta /ruta/del/video --musica lyria

El último comando es también la forma de regenerar: se borra el archivo de la
escena que no gustó y se vuelve a ejecutar.

## Validation and Acceptance

- Sin `--musica`, un video nuevo entrega únicamente `video_base` y no hace
  ninguna llamada de música.
- Con `--musica propia` y pistas colocadas, el resultado es idéntico al actual.
- Con `--musica lyria`, existen ambos videos, una pista por escena, un recibo por
  pista y su copia en la biblioteca; el libro de consumo muestra una reserva
  `music_tracks` recibida por pista.
- Repetir el comando no genera ni gasta de nuevo.
- Con el límite agotado, el comando informa `BUDGET_EXHAUSTED`, conserva las
  pistas ya generadas y el video base sigue disponible.
- `proyecto verificar` sigue sin errores y el corredor permanece `complete`
  después de generar y mezclar.

## Idempotence and Recovery

Una pista presente nunca se regenera. Cada generación reserva antes de llamar;
si el proveedor responde con una falla conocida la reserva queda `consumed` y se
puede repetir, y si el resultado es incierto queda `uncertain` hasta resolverse
con `consumo resolver`, como cualquier otra llamada. El MP3 se escribe a un
temporal y se renombra. La biblioteca se indexa por hash, así que copiar dos
veces la misma pista no la duplica.

## Interfaces and Dependencies

- `integrations/lyria.py`: `LyriaMusic(settings, client=None).generate(prompt) -> bytes`;
  modelo obligatorio de `GEMINI_MODEL_MUSIC` en `.env_modelos`; usa `GEMINI_API_KEY`.
- `domain/music_generation.py`: `MusicMode = Literal["ninguna","propia","lyria"]`,
  `music_prompt(scene, seconds) -> str`, `MusicReceipt`.
- `orchestration/music_coordination.py`: `commission_tracks(projects, generator, renderer, root, library=None)`
  devuelve `(estado, recibos, {escena: motivo}, hashes añadidos a la biblioteca)`.
- `orchestration/music_generation.py`: `produce_track(...)` genera una escena.
- `orchestration/music_library.py`: `sync_library(projects, state, library)` copia
  `pistas/<hash>.mp3` y `pistas/<hash>.json`.
- `orchestration/postproduction.py`: `commission_base`, `commission_mix` y
  `unmixed_tracks`.
- `video_cli.assemble_video(root, music="ninguna", generator=None)` devuelve
  `(estado, base, mezcla o None, avisos)`.
- `ConsumptionLimits.music_tracks: int`; recurso de consumo `music_tracks`,
  proveedor `gemini`.
- Sin dependencias nuevas.
