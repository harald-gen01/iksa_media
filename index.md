# Cómo debe trabajar Codex

Un video nuevo se produce con un solo comando, sin aprobaciones humanas:
`uv run produccion producir --idea 'IDEA'`, y se continúa con
`uv run produccion producir --reanudar RUTA`. La configuración inicial se hace una
vez con `produccion configurar`. La rutina completa está en
[operación](arquitectura/operacion.md#rutina-para-un-video-nuevo). Los comandos por
etapa que se describen abajo siguen disponibles para diagnóstico y para el modo
supervisado.

Para instalar y usar el motor local, consultar [`README.md`](./README.md). El motor
proporciona `produccion doctor`, `produccion canal crear/renombrar` y
`produccion proyecto crear/estado/verificar/recuperar`, siempre mediante `uv run`.

Desde el Hito 4, `produccion ejecutar --ruta RUTA --hasta-checkpoint` continúa
Investigación y Editorial hasta una aprobación humana o producción. `produccion
aprobar brief/guion` requiere versión, SHA-256 y confirmación en terminal. El
catálogo y las etapas aisladas se consultan mediante `produccion agente`.
La simulación se reserva para proyectos de prueba.

Hito A comercial: `proyecto crear --modo comercial_automatico` fija un modo
distinto del `supervisado` predeterminado. Después del brief aprobado,
Validator y Claim Auditor aprobatorios
crean una promoción técnica con hashes y abren `PRODUCTION` sin aprobación humana
del guion. Los proyectos históricos conservan su modo supervisado. Consultar
el [ExecPlan comercial](.agent/execplans/automatizacion_comercial.md) para la
implementación y evidencia final.

Hito B implementado: `--ejecutor configurado` enruta por rol; Gemini integra
Validator y Claim Auditor. `perfil-ejecucion estado/fijar/revisar` administra
configuración versionada. Hito C incorpora autonomía editorial, promoción ligada
al perfil y reauditoría de enmiendas. Hito D exige política registrada para consumo
real y añade `flujo automatico --ejecucion simulada|real`. Hito E continúa con
audio, visuales, textos y miniatura revisados. F añade Control comercial y entrega
`READY_FOR_EDIT` únicamente con recursos y revisiones vigentes. G quedó validado
con un piloto comercial real; desde entonces el brief se autoriza por política y
el recorrido comercial no pide ninguna aprobación humana.
Consultar [entrega comercial](arquitectura/entrega_comercial.md) y
[producción automática](arquitectura/produccion_automatica.md).
Consultar [consumo automático](arquitectura/consumo_automatico.md).
Detalles: [enrutamiento de proveedores](arquitectura/enrutamiento_proveedores.md).

Desde el Hito 5, `ejecutar` sobre un guion aprobado delega los cortes al Departamento
de Audio. `produccion cortes crear` permite pedir esa etapa por separado.
`produccion audio preflight/generar --ruta RUTA --sintetizador simulado|elevenlabs`
prepara o ejecuta la síntesis por lote. Estos comandos manuales conservan su
confirmación de consumo; el corredor comercial usa la política registrada sin
pedir otra aprobación de lote. Los pendientes conservan su autorización al reanudar.
Consultar [la implementación de Audio](./arquitectura/departamento_audio.md) para
responsabilidades, recuperación y el límite de 150 líneas por módulo nuevo.

Desde el Hito 6, `produccion visual planificar --ruta RUTA --ejecutor simulado|openai`
genera el plan con cobertura validada. `visual preparar` crea prompts y fuentes
pendientes sin imágenes ni consumo; `visual registrar --recibo RUTA_JSON` recibe
archivos aportados con hash y procedencia, sin aprobarlos. Los comandos
`visual renderizar-barras`, `visual renderizar-diagrama`,
`visual renderizar-pagina-pdf` y `visual componer-evidencia` producen capas
determinísticas locales; ninguno genera evidencia con IA. `visual verificar`
registra la revisión independiente contra el mismo hash y `visual estado` consulta
el avance. Ver [Departamento Visual](./arquitectura/departamento_visual.md).

Desde el Hito 7, `produccion humano generar`, `musica generar`, `youtube empaque`
y `youtube metadatos` permiten operar cada especialidad por separado. Los comandos
`registrar` reciben MP4, pistas y miniatura aportados con hash y procedencia; la
revisión humana de miniatura corresponde a esa ruta supervisada. En
`comercial_automatico`, el corredor genera y revisa con Gemini los textos y la
miniatura sin aprobación humana adicional. Ninguna ruta llama a GeminiFlow,
descarga música ni publica. Ver
[Contenido Humano, Música y YouTube](./arquitectura/hito7_contenidos.md).

Desde el Hito 8, `produccion control validar` comprueba aprobaciones, contratos,
cobertura y hashes. `produccion entrega preparar` publica por renombrado una copia
inventariada en `READY_FOR_EDIT`. En comercial, solo los MP4 del conductor y las
pistas musicales pueden seguir `pending` sin bloquear; audio, visuales y miniatura
deben estar producidos y revisados. Ver [Control y Entrega](./arquitectura/control_entrega.md).

Para abrir un proyecto en otro proceso, identificar su primer pendiente y aplicar
los protocolos de recuperación, consultar
[Operación y mantenimiento](./arquitectura/operacion.md).

`index.md` es el punto de entrada operativo de **producción de videos**. `AGENTS.md` contiene el contrato completo del sistema.

El mapa visual del sistema está en [`arquitectura/flujo_produccion.md`](./arquitectura/flujo_produccion.md).

La estructura obligatoria de cada video está en [`arquitectura/estructura_proyecto.md`](./arquitectura/estructura_proyecto.md).

Las reglas para trabajo de ingeniería amplio están en [`.agent/PLANS.md`](./.agent/PLANS.md). El plan vivo del motor de producción está en [`.agent/execplans/motor_produccion.md`](./.agent/execplans/motor_produccion.md).

Antes de comenzar:

1. Leer `AGENTS.md`.
2. Leer y mantener el ExecPlan activo cuando la tarea sea una capacidad nueva o un cambio transversal.
3. Leer `arquitectura/estructura_proyecto.md` cuando se creen o administren artefactos.
4. Leer `agentes/orchestrator_general.md` cuando la solicitud abarque más de una etapa.
5. Identificar si la solicitud corresponde a una etapa aislada o al flujo completo.
6. Obtener del usuario la ruta donde vivirá el proyecto, si es un video nuevo.
7. Buscar `project.json` dentro de esa ruta, si el proyecto ya existe.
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

Salida: Research Brief de 10 secciones y estado `AWAITING_BRIEF_APPROVAL`.

No escribir el guion durante esta etapa.

### Escribir o corregir un guion

Departamento: Editorial.

Coordinación: `agentes/departamentos/editorial/coordinador_editorial.md`.

Especialista: `agentes/departamentos/editorial/writer.md`.

Entrada: Research Brief aprobado. Para una corrección, agregar el diagnóstico más reciente del Validator.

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
| Escribir intro y salida | `agentes/departamentos/contenido_humano/host_segments_writer.md` | Segmentos del conductor |
| Sintetizar narración | `agentes/departamentos/audio/audio_producer.md` | Audios o manifiesto pendiente |
| Diseñar visuales | `agentes/departamentos/visual/visual_producer.md` | Plan visual maestro |
| Producir visuales | `agentes/departamentos/visual/visual_asset_producer.md` | Recursos y procedencia |
| Definir música por escena | `agentes/departamentos/musical/music_producer.md` | Mapa de escenas y guía para la Biblioteca de audio de YouTube |
| Crear título y miniatura | `agentes/departamentos/youtube/packaging_producer.md` | Paquete de clic |
| Preparar descripción y etiquetas | `agentes/departamentos/youtube/metadata_producer.md` | Metadatos |
| Revisar integridad | `agentes/departamentos/control_entrega/production_validator.md` | Veredicto de producción |
| Organizar entrega | `agentes/departamentos/control_entrega/production_packager.md` | Paquete `READY_FOR_EDIT` |

La edición en iMovie y la publicación en YouTube corresponden al usuario.

---

## Flujo completo desde una idea

Cuando el usuario solicite desarrollar un video completo, seguir el diagrama canónico de [`arquitectura/flujo_produccion.md`](./arquitectura/flujo_produccion.md).

En modo supervisado, Codex respeta los dos checkpoints editoriales y las
autorizaciones de consumo aplicables. En `comercial_automatico`, recibe del usuario
la ruta y la idea, conserva `idea/idea.json`, se detiene únicamente para aprobar
cada Research Brief nuevo y después ejecuta `flujo automatico` hasta
`READY_FOR_EDIT`, salvo un bloqueo real. La política registrada sustituye las
confirmaciones rutinarias de lotes. Al reanudar, continúa desde el manifiesto sin
repetir etapas válidas ni llamadas recibidas.

---

## Regla de reanudación

La carpeta del video puede vivir fuera de este repositorio y siempre debe ser elegida por el usuario.

Si la ruta elegida ya contiene `project.json`:

1. verificar que los artefactos registrados existan;
2. leer la etapa y el último veredicto;
3. conservar todo lo aprobado;
4. continuar desde la primera tarea pendiente.

El sistema no debe crear ni usar una carpeta interna `proyectos/` como destino predeterminado.

Una bitácora dentro de `flujos/` documenta lo ocurrido, pero no sustituye el manifiesto operativo del proyecto.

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
