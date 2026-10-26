# Cómo debe trabajar Codex

`index.md` es el punto de entrada operativo de **producción de videos**.
[`AGENTS.md`](./AGENTS.md) contiene el contrato completo del sistema.

## Producir un video

Un video nuevo se produce con un solo comando, sin aprobaciones humanas:

```sh
uv run produccion producir --idea 'IDEA'
uv run produccion producir --reanudar /RUTA/ABSOLUTA/DEL/VIDEO
```

La configuración inicial se hace una vez con `produccion configurar`. El motor
crea la carpeta del video dentro de la raíz configurada, autoriza el brief por
política y avanza hasta `READY_FOR_EDIT` o hasta un bloqueo operativo
(credenciales, presupuesto, fuentes inaccesibles o límite de revisiones). La
rutina completa está en
[operación](./arquitectura/operacion.md#rutina-para-un-video-nuevo). Instalación y
configuración: [`README.md`](./README.md).

Con el video en `READY_FOR_EDIT`, los shorts de Facebook se producen con
`uv run produccion rama facebook --ruta /RUTA/ABSOLUTA/DEL/VIDEO --perfil /RUTA/DEL/PERFIL.json`;
véase [ramas](./arquitectura/ramas.md).

Todo comando se ejecuta desde `/ruta/local/produccion3` mediante
`uv run`. Las pruebas se ejecutan con `uv run python -m pytest`.

## Dónde está cada cosa

| Necesidad | Documento |
| :--- | :--- |
| Comandos de uso diario, en una hoja | [`GUIA.md`](./GUIA.md) |
| Rutina de un video, reanudación y recuperación | [`arquitectura/operacion.md`](./arquitectura/operacion.md) |
| Comandos de cada etapa por separado y modo supervisado | [`arquitectura/comandos_por_etapa.md`](./arquitectura/comandos_por_etapa.md) |
| Orden, dependencias y ciclos entre agentes | [`arquitectura/flujo_produccion.md`](./arquitectura/flujo_produccion.md) |
| Quién manda a quién y anatomía de una llamada con modelo | [`arquitectura/mapa_mando.md`](./arquitectura/mapa_mando.md) |
| Carpetas y artefactos obligatorios de un video | [`arquitectura/estructura_proyecto.md`](./arquitectura/estructura_proyecto.md) |
| Proveedores, modelos y perfil de ejecución | [`arquitectura/enrutamiento_proveedores.md`](./arquitectura/enrutamiento_proveedores.md) |
| Política de consumo, bloqueos y reanudación | [`arquitectura/consumo_automatico.md`](./arquitectura/consumo_automatico.md) |
| Fuentes, snapshots, navegador y aportes | [`arquitectura/evidencia_documental.md`](./arquitectura/evidencia_documental.md) |
| Audio | [`arquitectura/departamento_audio.md`](./arquitectura/departamento_audio.md) |
| Plan y recursos visuales | [`arquitectura/departamento_visual.md`](./arquitectura/departamento_visual.md) |
| Conductor, música, título, miniatura y metadatos | [`arquitectura/hito7_contenidos.md`](./arquitectura/hito7_contenidos.md) |
| Producción, revisiones y replanteamiento | [`arquitectura/produccion_automatica.md`](./arquitectura/produccion_automatica.md) |
| Video completo, apertura y cierre de marca, piezas del conductor, Ken Burns, música generada o propia y biblioteca de audio | [`arquitectura/video_base.md`](./arquitectura/video_base.md) |
| Control, entrega e instalación comercial | [`arquitectura/control_entrega.md`](./arquitectura/control_entrega.md), [`arquitectura/entrega_comercial.md`](./arquitectura/entrega_comercial.md) |
| Shorts verticales de otra plataforma a partir de un video entregado | [`arquitectura/ramas.md`](./arquitectura/ramas.md) |
| Trabajo de ingeniería amplio y planes vigentes | [`.agent/PLANS.md`](./.agent/PLANS.md) |

El modo `comercial_automatico` es el recorrido vigente y no pide aprobaciones
humanas. El modo `supervisado` conserva las aprobaciones del brief y del guion y
sigue disponible mediante los comandos por etapa. Ninguna ruta llama a
GeminiFlow, descarga música, edita ni publica. La música solo se genera cuando el
usuario elige `--musica lyria`, después de la entrega.

Antes de comenzar:

1. Leer `AGENTS.md`.
2. Leer y mantener el ExecPlan activo cuando la tarea sea una capacidad nueva o un cambio transversal.
3. Leer `arquitectura/estructura_proyecto.md` cuando se creen o administren artefactos.
4. Leer `agentes/orchestrator_general.md` cuando la solicitud abarque más de una etapa.
5. Identificar si la solicitud corresponde a una etapa aislada o al flujo completo.
6. Para un video nuevo, usar `produccion producir`; la carpeta se crea dentro de
   la raíz que el usuario configuró.
7. Para un video existente, obtener su ruta y buscar ahí `project.json`.
8. Cargar únicamente las instrucciones del rol requerido.
9. Ejecutar la etapa y registrar su resultado.

---

## Enrutamiento de tareas

### Seleccionar o formular una idea

Departamento: Investigación.

Coordinación: `agentes/departamentos/investigacion/coordinador_investigacion.md`.

Especialista: `agentes/departamentos/investigacion/idea_producer.md`.

Entrada: una o varias propuestas.

Salida: idea elegida, pregunta central e hipótesis provisional.

No realizar todavía la investigación profunda.

### Investigar una idea o tema

Departamento: Investigación.

Coordinación: `agentes/departamentos/investigacion/coordinador_investigacion.md`.

Especialista: `agentes/departamentos/investigacion/research_producer.md`.

Entrada: idea inicial.

Salida: Research Brief de 11 secciones y estado `AWAITING_BRIEF_APPROVAL`. En
comercial, el corredor lo autoriza por política y continúa; en supervisado espera
la aprobación del usuario.

No escribir el guion durante esta etapa.

### Escribir o corregir un guion

Departamento: Editorial.

Coordinación: `agentes/departamentos/editorial/coordinador_editorial.md`.

Especialista: `agentes/departamentos/editorial/writer.md`.

Entrada: Research Brief autorizado. Para una corrección, agregar el diagnóstico más reciente del Validator.

Salida: nueva versión del guion y estado `VALIDATING`.

No validar la propia versión.

### Revisar un guion

Departamento: Editorial.

Coordinación: `agentes/departamentos/editorial/coordinador_editorial.md`.

Especialista: `agentes/departamentos/editorial/validator.md`.

Entrada: Research Brief, guion y número de pasada.

Salida: veredicto y diagnóstico. Aplicar la transición correspondiente:

| Veredicto | Transición |
| :--- | :--- |
| `APROBADO` | Ejecutar Claim Auditor; después usar checkpoint de guion en supervisado o promoción técnica en comercial |
| `APROBADO CON OBSERVACIONES` | Solo válido en la tercera pasada; ejecutar la misma ruta factual y de autorización por modo |
| `REESCRIBIR` | Regresar al Writer, si aún queda una ronda |
| `REPLANTEAR` | Regresar al Research Producer |

Nunca ejecutar una cuarta ronda Writer → Validator.

### Diseñar el plan visual

Departamento: Visual.

Coordinación: `agentes/departamentos/visual/coordinador_visual.md`.

Especialista: `agentes/departamentos/visual/visual_producer.md`.

Entrada: guion aprobado y autorizado para producción.

Salida: plan visual maestro con cobertura completa de cortes.

No confundir la introducción ni la salida personales con los cortes de narración.

### Preparar producción

Después del Checkpoint 2 supervisado o de la promoción técnica comercial, enrutar
cada función a su agente:

| Función | Agente | Salida |
| :--- | :--- | :--- |
| Dividir el guion | `agentes/departamentos/audio/script_cutter.md` | Textos y manifiesto de cortes |
| Escribir intro y salida | `agentes/departamentos/contenido_humano/host_segments_writer.md` | Segmentos del conductor y prompts de su imagen |
| Sintetizar narración | `agentes/departamentos/audio/audio_producer.md` | Audios o manifiesto pendiente |
| Diseñar visuales | `agentes/departamentos/visual/visual_producer.md` | Plan visual maestro |
| Producir visuales | `agentes/departamentos/visual/visual_asset_producer.md` | Recursos y procedencia |
| Definir música por escena | `agentes/departamentos/musical/music_producer.md` | Mapa de escenas y guía para la Biblioteca de audio de YouTube |
| Generar pistas, si se pide | `agentes/departamentos/musical/music_track_producer.md` | Una pista instrumental por escena, después de la entrega |
| Armar el video | `agentes/departamentos/postproduccion/video_assembler.md` | Video completo sin música, con pistas video completo con música, y portada para YouTube con el conductor |
| Crear título y miniatura | `agentes/departamentos/youtube/packaging_producer.md` | Paquete de clic |
| Preparar descripción y etiquetas | `agentes/departamentos/youtube/metadata_producer.md` | Metadatos |
| Revisar integridad | `agentes/departamentos/control_entrega/production_validator.md` | Veredicto de producción |
| Organizar entrega | `agentes/departamentos/control_entrega/production_packager.md` | Paquete `READY_FOR_EDIT` |

La edición en iMovie y la publicación en YouTube corresponden al usuario.

---

## Flujo completo desde una idea

Cuando el usuario solicite desarrollar un video completo, seguir el diagrama canónico de [`arquitectura/flujo_produccion.md`](./arquitectura/flujo_produccion.md).

En `comercial_automatico`, Codex recibe la idea, ejecuta `produccion producir` y
no se detiene para pedir aprobaciones: el brief se autoriza por política y la
política de consumo registrada sustituye las confirmaciones de lotes. Solo un
bloqueo operativo detiene el recorrido; Codex informa su código y mensaje, y tras
corregir la causa continúa con `--reanudar` desde el manifiesto, sin repetir
etapas válidas ni llamadas recibidas. En modo supervisado respeta los dos
checkpoints editoriales y las autorizaciones de consumo aplicables.

---

## Regla de reanudación

La carpeta del video vive fuera de este repositorio, dentro de la raíz que el
usuario configuró o en la ruta que él indique.

Si la ruta elegida ya contiene `project.json`:

1. verificar que los artefactos registrados existan;
2. leer la etapa y el último veredicto;
3. conservar todo lo aprobado;
4. continuar desde la primera tarea pendiente.

El sistema no debe crear ni usar una carpeta interna `proyectos/` como destino predeterminado.

La historia de cada video (errores, recibos y bitácora) vive en la carpeta de su proyecto. El motor no guarda ni menciona videos producidos: las lecciones se incorporan como reglas generales.

---

## Reglas editoriales permanentes

- La historia debe sostenerse con evidencia.
- Los datos deben mover o defender la historia.
- El guion debe comprenderse solo con audio.
- La duración la determina el material.
- El Validator encuentra problemas y el Writer los corrige.
- Cada función de producción pertenece a un agente distinto.
- Ningún productor aprueba su propio trabajo.
- El ritmo visual sigue el progreso narrativo.
- Todo visual debe mostrar, demostrar o explicar.
- La introducción y la salida no son cortes.
- El título y la miniatura deben complementarse.
- La edición y la publicación quedan bajo control del usuario.

Si el rigor vuelve aburrida una versión, se busca una mejor historia o una forma más clara de contarla. No se inventan hechos, causalidades ni certezas.
