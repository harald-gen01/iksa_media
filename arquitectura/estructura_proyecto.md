# Estructura estándar de un proyecto de video

Este documento define dónde deben vivir y cómo deben organizarse los artefactos de cada video de **producción de videos**.

Es un contrato transversal: todos los agentes deben respetarlo y el Orchestrator debe hacerlo cumplir.

---

## Ruta del proyecto

Cada video se asociará a un `channel_id` estable y a una versión del perfil del
canal. El nombre visible será un dato de ese perfil, nunca parte obligatoria de
la ruta ni del identificador del video. Los proyectos conservarán la versión
del perfil utilizada para que un cambio posterior de nombre o estilo no altere
artefactos aprobados. Implementado en el Hito 2: `channel_profile` contiene la copia
del perfil y su versión en `project.json`. `canal crear` y `canal renombrar`
administran el JSON reutilizable del perfil en una ruta elegida por el usuario.

El usuario elige explícitamente la ruta raíz de cada video.

La carpeta puede vivir fuera del repositorio `/ruta/local/produccion`. El sistema no debe usar una carpeta interna `proyectos/` como destino predeterminado ni seleccionar una ubicación permanente por cuenta propia.

Todos los artefactos del video, incluido `project.json`, deben permanecer dentro de la ruta autorizada.

---

## Estructura estándar

```text
RUTA_ELEGIDA_POR_EL_USUARIO/
├── project.json
├── 01_investigacion/
├── 02_guion/
│   ├── versiones/
│   └── aprobado/
├── 03_cortes/
├── 04_audio/
├── 05_plan_visual/
├── 06_visuales/
├── 07_musica/
├── 08_conductor/
│   ├── intro/
│   ├── tomas_a_camara/
│   └── outro/
├── 09_empaque_youtube/
├── 10_manifiestos/
├── READY_FOR_EDIT/
└── video_final/
```

---

## Responsabilidad de cada carpeta

| Ruta | Contenido |
| :--- | :--- |
| `project.json` | Estado, versiones, aprobaciones, rutas y pendientes |
| `01_investigacion/` | Idea elegida, Research Brief y registro de fuentes |
| `02_guion/versiones/` | Versiones Writer 1, 2 y 3 y diagnósticos del Validator |
| `02_guion/aprobado/` | Única versión final autorizada |
| `03_cortes/` | Un archivo de texto por corte y su manifiesto |
| `04_audio/` | Un archivo de narración por corte |
| `05_plan_visual/` | Plan maestro en formato humano y legible por máquina |
| `06_visuales/` | Recursos visuales finales, uno por archivo |
| `07_musica/` | Guía musical y pistas elegidas por el usuario |
| `08_conductor/intro/` | Tomas de introducción externas a los cortes |
| `08_conductor/tomas_a_camara/` | Apariciones del conductor dentro del documental |
| `08_conductor/outro/` | Tomas de salida externas a los cortes |
| `09_empaque_youtube/` | Título, miniatura, descripción, hashtags y etiquetas |
| `10_manifiestos/` | Inventarios de cortes, audio, visuales, música y entrega |
| `READY_FOR_EDIT/` | Copia organizada de artefactos verificados para iMovie |
| `video_final/` | Exportaciones realizadas por el usuario |

---

## Convenciones de nombres

### Cortes y audio

Usar tres dígitos y el mismo identificador en texto y audio:

```text
corte_001.txt
corte_001.mp3
```

La secuencia debe ser continua y comenzar en `001`.

### Visuales

Usar identificador de tres dígitos, tipo y descripción breve:

```text
visual_001_explicacion_compromisos_totales.png
visual_002_evidencia_reporte_microsoft.png
visual_003_narrativa_centro_de_datos.png
```

El nombre debe coincidir exactamente con el plan visual maestro.

### Música

La guía usa escenas de tres dígitos:

```text
escena_001
escena_002
escena_003
```

El Music Producer no descarga ni selecciona música. El usuario registra la pista elegida, artista, enlace y atribución en el manifiesto musical.

### Tomas del conductor

```text
intro_toma_001.mp4
camara_toma_001.mp4
outro_toma_001.mp4
```

El manifiesto debe señalar qué toma eligió el usuario. La introducción y el outro no forman parte de la numeración de cortes. Una toma a cámara dentro del documental sí debe relacionarse con su corte.

---

## Versiones y aprobaciones

Desde el Hito 4, `active_brief_id`, `active_script_id` y `active_diagnosis_id`
identifican las versiones vigentes. `editorial_cycle` y `validator_round` separan
los ciclos de revisión del número global de versión del guion. Cada aprobación
registra el ID, versión y SHA-256 exactos del artefacto, junto con usuario y fecha.
Las vistas de lectura y los reportes de coordinación tienen también hashes.

- Los borradores permanecen en carpetas de versiones.
- Un archivo aprobado no debe sobrescribirse.
- Solo los artefactos autorizados pasan a las carpetas `aprobado/` o `READY_FOR_EDIT/`.
- Cada aprobación humana debe registrarse en `project.json`.
- El número de versión del archivo debe coincidir con el manifiesto.
- El Production Packager no debe incluir borradores.

---

## Manifiestos obligatorios

Desde el Hito 5, `active_cuts_id` y `active_audio_id` en `project.json` señalan
`10_manifiestos/cortes_vNNN.json` y el último `audio_vNNNNNN.json`, respectivamente.
El manifiesto de cortes incluye texto literal, orden, acto (o `null` explícito),
palabras, ruta y SHA-256. Audio y Visual deben consumir este mismo manifiesto.
Los TXT se guardan únicamente en `03_cortes/` y los MP3 en `04_audio/`.
La primera versión conserva nombres `corte_NNN`; si se aprueba un guion posterior,
sus derivados usan prefijo `vNNN_` para no sobrescribir ni confundir los archivos
anteriores. Aprobar la nueva versión invalida todos los punteros de producción
dependientes y obliga a regenerarlos desde el nuevo manifiesto.

`10_manifiestos/sintesis/` conserva intentos numerados por clave de trabajo y,
durante la recepción, los MP3 temporales. Es información operativa que no debe
copiarse al paquete de edición. Una respuesta recibida puede recuperarse desde
ahí o desde su destino definitivo; un resultado externo incierto no habilita
otra llamada automática. Los detalles están en [Departamento de Audio](./departamento_audio.md).

Desde el Hito 2, `10_manifiestos/events.jsonl` registra una entrada por revisión
del estado. La raíz contiene además `.project.lock` para coordinar procesos y,
solo durante una actualización, `.project.pending.json` para recuperarla. Son
archivos operativos del proyecto, no artefactos para incluir en la entrega.

`10_manifiestos/` debe contener, según la etapa:

- manifiesto de cortes;
- manifiesto de audio;
- manifiesto visual;
- manifiesto musical;
- manifiesto del conductor;
- manifiesto de empaque;
- inventario final de entrega.

El plan visual puede entregarse como hoja de cálculo para uso humano, pero debe existir también en CSV o JSON para validación automática.

Desde el Hito 6, `active_visual_plan_id` apunta al JSON canónico registrado en
`05_plan_visual/`, acompañado por un CSV de lectura. `visual_coverage` relaciona
cada corte con exactamente un recurso; un recurso puede cubrir de uno a cuatro
cortes consecutivos cuando la narración mantiene la misma idea.
`active_visual_assets_id` señala el manifiesto de
recursos vigente en `10_manifiestos/visuales_vNNNNNN.json`; las versiones anteriores
se conservan. Este manifiesto actualiza los estados sin sobrescribir el plan.
Contiene prompts, fuentes, pendientes, recibos y revisiones semánticas ligadas a
los hashes de los archivos aportados
bajo `06_visuales/`. Recibido no equivale a verificado. No se importan ediciones
directas al CSV ni se generan imágenes automáticamente; consultar
[Departamento Visual](./departamento_visual.md).

`active_claim_audit_id` referencia el mapa factual vigente bajo
`02_guion/versiones/mapa_afirmaciones_vNNN.json`, acompañado por Markdown. Cada
entrada conserva extracto literal, clasificación, fuente y veredicto; Control
exige una auditoría aprobada sobre el brief y guion vigentes.

Desde el Hito 7, `active_host_segments_id`, `active_music_id`,
`active_packaging_id` y `active_metadata_id` señalan las salidas canónicas vigentes.
Cada una tiene una vista Markdown. Los MP4 del conductor, MP3 elegidos por escena y
la miniatura comienzan como artefactos pendientes en sus carpetas estándar.
Cuando el usuario coloca y registra un archivo, `10_manifiestos/recibo_<ID>.json`
conserva ruta, hash y procedencia; el artefacto pasa a producido, nunca a aprobado
o verificado. La revisión humana de la miniatura se conserva por separado en
`10_manifiestos/revision_miniatura_youtube_vNNN.json`, ligada a versión y hash;
no cambia el estado del PNG ni crea otro checkpoint. Consultar
[Contenido Humano, Música y YouTube](./hito7_contenidos.md).

Desde el Hito 8, `active_validation_id` identifica el último veredicto estructurado
de Production Validator y `active_delivery_id` el inventario publicado por
Production Packager. `READY_FOR_EDIT/` refleja las rutas relativas de los
artefactos vigentes, contiene `inventario.json` e `INSTRUCCIONES_IMOVIE.md` y nunca
incluye borradores, credenciales, bitácoras operativas ni pendientes inexistentes.
Los pendientes humanos se enumeran en el inventario. Consultar
[Control y Entrega](./control_entrega.md).

---

## Archivos del sistema

- `.DS_Store` y otros archivos temporales no forman parte del proyecto.
- El ambiente virtual y el código del sistema nunca se copian a la carpeta del video.
- Las credenciales no deben guardarse en el proyecto.
- Los archivos inexistentes se registran como pendientes; ningún agente debe fingir que fueron producidos.

---

## Límite de automatización

Los agentes preparan y verifican el paquete `READY_FOR_EDIT`.

El usuario:

1. selecciona y descarga la música desde la Biblioteca de audio de YouTube;
2. selecciona las tomas finales del conductor;
3. edita el documental en iMovie;
4. exporta el archivo final;
5. publica o programa el video en YouTube.
