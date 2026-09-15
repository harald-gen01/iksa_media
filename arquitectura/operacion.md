# Operación y mantenimiento

## Modo del proyecto

`proyecto crear --modo supervisado` conserva los checkpoints del Hito 9 y es el
valor predeterminado. `--modo comercial_automatico` habilita en el Hito A el
recorrido con una sola aprobación del brief, tanto en simulación como en ejecución
real. El modo se fija al crear el proyecto; volver a ejecutar `crear` conserva el
modo existente. Validator y Claim Auditor aprobatorios registran una promoción
técnica que Control exige. `flujo automatico --ejecucion real` usa el perfil de
proveedores y la política canónica registrada al crear el proyecto; reserva antes
de llamar, conserva recibos y se detiene solo en el brief, bloqueos reales o límite
de acciones. E produce y revisa; F controla y entrega; G confirmó el recorrido
real completo en `READY_FOR_EDIT`. Ver [producción automática](produccion_automatica.md)
y [operación BYOK y entrega](entrega_comercial.md).
Ver [consumo y reanudación](consumo_automatico.md). Hito B integra Gemini y el router configurable;
ver [enrutamiento de proveedores](enrutamiento_proveedores.md). Los comandos por
departamento siguen disponibles para el modo supervisado.

## Rutina conversacional para un video nuevo

Después de cerrar y volver a abrir VS Code, abrir la raíz del sistema
`/ruta/local/produccion` y enviar al orquestador:

```text
Bro, inicia un proyecto comercial real desde main.

Ruta del nuevo proyecto:
/RUTA/ABSOLUTA/DEL/VIDEO

Título provisional:
TÍTULO

Idea:
TEXTO COMPLETO PROPORCIONADO POR EL USUARIO

Respeta el flujo automático y detente únicamente para que yo apruebe el
Research Brief.
```

La ruta no tiene que contener previamente la estructura del video. El motor crea
`idea/`, `01_investigacion/aportes/` y todas las demás carpetas canónicas. El
orquestador guarda literalmente la idea proporcionada en `idea/idea.json`; no la
inventa, reutiliza ni coloca en un temporal.

El perfil JSON del canal se crea una sola vez y se reutiliza entre videos. Si una
sesión nueva no conoce su ubicación, el usuario añade al mensaje la ruta absoluta
de ese perfil. `.env`, `.env_modelos` y la política canónica pertenecen al sistema;
no se copian al proyecto ni se redefinen en cada ejecución.

El primer recorrido termina en `AWAITING_BRIEF_APPROVAL`. El usuario lee el brief
y responde `Aprobado el Research Brief.` El orquestador registra la versión y el
SHA-256 exactos y continúa hasta `READY_FOR_EDIT` sin solicitar aprobación humana
del guion, audio, plan visual o miniatura.

Si una fuente PDF agota la adquisición automática, el orquestador entrega URL e
ID exactos y señala `01_investigacion/aportes/`. El usuario coloca allí el original
y el motor lo registra y reutiliza sin repetir Investigación ni una descarga ya
rechazada.

Para reanudar un proyecto existente en una conversación nueva, enviar:

```text
Retoma la producción comercial desde el estado persistido en project.json.
Proyecto: /RUTA/ABSOLUTA/DEL/VIDEO
No repitas trabajo ni consumo ya terminado.
```

Operar el pipeline no requiere un modelo de interfaz de alto costo: los proveedores
y modelos del trabajo están fijados en `.env_modelos`. Un modelo de interfaz más
capaz solo se necesita cuando el usuario autoriza diagnosticar o modificar código.

## Iniciar o reanudar

Cada video usa una raíz absoluta elegida por el usuario. Para un proyecto nuevo,
el usuario proporciona ruta e idea; la entrada se guarda en `idea/idea.json`:

```sh
uv run produccion proyecto crear --ruta RUTA --titulo TITULO --perfil PERFIL_JSON --modo comercial_automatico
uv run produccion perfil-ejecucion fijar --ruta RUTA
uv run produccion flujo automatico --ruta RUTA --ejecucion real --entrada RUTA/idea/idea.json
```

El primer recorrido se detiene en `AWAITING_BRIEF_APPROVAL`. Tras revisar el
archivo vigente, se registra el único checkpoint humano comercial y se reanuda:

```sh
uv run produccion aprobar brief --ruta RUTA --version VERSION --sha256 SHA256 --por usuario --confirmar
uv run produccion flujo automatico --ruta RUTA --ejecucion real
```

Para iniciar una sesión o diagnosticar una reanudación:

```sh
uv sync --locked
uv run produccion doctor
uv run produccion proyecto estado --ruta RUTA
uv run produccion proyecto verificar --ruta RUTA
uv run produccion agente acciones --ruta RUTA
```

`estado` explica etapa, revisiones, checkpoints y pendientes. `verificar` comprueba
manifiesto, bitácora, carpetas y hashes. `acciones` enumera únicamente trabajo
automático habilitado; una lista vacía en `READY_FOR_EDIT` significa que el motor
terminó y los pendientes mostrados corresponden al usuario.

## Flujo operativo

Idea, Research, Writer y Validator avanzan con `agente ejecutar` y `ejecutar`.
Después de un veredicto aprobatorio, Claim Auditor genera el mapa factual; sólo
si lo aprueba se abre el Checkpoint 2 en modo supervisado; en modo comercial se
registra la promoción técnica sin aprobación humana adicional.
Los checkpoints se registran exclusivamente después de revisar sus archivos y
hashes. `aprobar brief` aplica a ambos modos; `aprobar guion` se usa solo en modo
supervisado. Ambos comandos preguntan `[y/N]` por defecto. Si la aprobación humana
ya fue expresada al orquestador, este puede añadir `--confirmar`; versión, hash y
verificación siguen siendo obligatorios y no se infiere ninguna aprobación.

En modo supervisado, Audio, Visual, Contenido Humano, Música, Packaging y Metadata
pueden operarse por separado. Una corrección humana limitada al copy se versiona
sin repetir al modelo; después de producir y registrar el PNG, su revisión se
conserva contra el hash exacto:

```sh
uv run produccion youtube revisar-texto-miniatura --ruta RUTA --texto 'TEXTO EXACTO'
uv run produccion youtube registrar-miniatura --ruta RUTA --recibo RECIBO.json
uv run produccion youtube aprobar-miniatura --ruta RUTA --confirmar
uv run produccion youtube metadatos --ruta RUTA --ejecutor openai
```

La aprobación supervisada de miniatura no es un tercer checkpoint y no modifica
la imagen. En `comercial_automatico`, el corredor produce la miniatura y Gemini la
revisa; estos comandos no forman parte del camino normal.

En operación aislada, `produccion audio unir --ruta RUTA` crea una narración
continua para revisión auditiva. En comercial el corredor genera y verifica esa
unión automáticamente. Es un derivado local sin recodificación; los cortes
permanecen como fuentes canónicas para el montaje. Una escucha humana opcional se
registra sin modificar el archivo:

```sh
uv run produccion audio aprobar-union --ruta RUTA --confirmar
```

En operación manual, cuando las salidas vigentes estén listas, ejecutar:

```sh
uv run produccion control validar --ruta RUTA
uv run produccion entrega preparar --ruta RUTA
```

El corredor comercial ejecuta ambas operaciones por sí mismo y termina únicamente
cuando el paquete publicado también supera la verificación de integridad.

Los ejecutores simulados son solo para proyectos de prueba. OpenAI, Gemini y
ElevenLabs son opciones explícitas del perfil; tener credenciales configuradas no
crea checkpoints ni autoriza consumo fuera de la política registrada.

## Recuperación

Si existe `.project.pending.json`, ejecutar `proyecto recuperar` antes de cualquier
otra escritura. Los intentos externos inciertos no se repiten automáticamente.
Su registro conserva únicamente un diagnóstico seguro —clase y, cuando existan,
estado HTTP, código y request ID— sin cuerpo remoto, prompt ni credenciales.
`consumo resolver` exige autor, resultado (`not_sent` o `consumed`) y evidencia;
ampliar la cuota nunca resuelve por sí solo una reserva incierta.
Un temporal `.READY_FOR_EDIT.<HASH>.tmp` compatible se completa al reintentar;
contenido divergente se conserva para revisión manual. No borrar journals,
temporales divergentes ni modificar `project.json` para forzar una transición.

## Mantenimiento

- Ejecutar `uv run ruff check .` y `uv run pytest -q` después de actualizar código.
- Regenerar `requirements.txt` sólo con el comando bloqueado documentado en
  `README.md`; no editar manualmente sus versiones.
- Mantener secretos en `.env` y modelos exactos en `.env_modelos`; nunca copiarlos
  dentro de un proyecto o de `READY_FOR_EDIT`.
- Respaldar la raíz completa del video para conservar manifiesto, bitácora,
  aprobaciones y originales.
- No mover una raíz ya creada: `project.json` fija su ruta canónica.
- Registrar aportes humanos antes del handoff; después de `READY_FOR_EDIT` se
  considera cerrada la producción automática.
