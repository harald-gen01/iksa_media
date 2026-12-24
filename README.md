# Motor de producción

> ¿Buscas el diseño y las decisiones? Lee [ARQUITECTURA.md](./ARQUITECTURA.md).

Motor local que lleva un video de YouTube desde una idea hasta un paquete
`READY_FOR_EDIT`: investigación, guion, auditoría factual, cortes, audio,
visuales, textos del conductor, guía musical, título, miniatura y metadatos. El
recorrido comercial no pide aprobaciones humanas por video. La edición en iMovie
y la publicación en YouTube quedan en manos del usuario; los videos del conductor
y las pistas musicales son aportes humanos posteriores, salvo que se pida
generarlas con `--musica lyria`.

## Producir un video desde una idea

Configuración inicial, una sola vez por máquina. No guarda credenciales; queda en
`.produccion.json`, que Git ignora:

```sh
uv run produccion configurar --raiz /ruta/absoluta/proyectos_videos \
  --perfil /ruta/absoluta/canal.json --contexto 'Audiencia y tratamiento del canal'
```

Después, cada video es un solo comando:

```sh
uv run produccion producir --idea 'La idea del video'
uv run produccion producir --archivo /ruta/absoluta/idea.txt --titulo 'Título provisional'
```

El motor crea una carpeta nueva y exclusiva dentro de la raíz configurada
(`AAAAMMDD-HHMMSS-titulo`), registra el proyecto comercial, la política de
consumo, la idea y el perfil de ejecución, y avanza hasta `READY_FOR_EDIT` o hasta
un bloqueo operativo. No pide aprobaciones. La salida muestra la ruta, la etapa y,
si se detuvo, el código del bloqueo. Para continuar el mismo video:

```sh
uv run produccion producir --reanudar /ruta/absoluta/del/video
```

Al llegar a `READY_FOR_EDIT` también ensambla `video_final/video_base_vNNN.mp4`,
con la narración y los visuales, y una guía de escenas para añadir música; véase
[video base](arquitectura/video_base.md). `--sin-video` lo omite. `--musica`
elige entre `ninguna` (predeterminado), `propia` y `lyria`; con las dos últimas
entrega además `video_musica_vNNN.mp4`.

Código de salida: `0` terminado o en curso, `2` bloqueado, `1` error local.
`--contexto` sustituye la audiencia por defecto para un video, `--ejecucion
simulada` ensaya sin consumir APIs y `--json` imprime el resumen como JSON.
`--archivo` acepta texto libre o un JSON con `ideas` y `audience_context`.

Si el video se detiene, el motivo es un incidente operativo y la salida lo
nombra: credenciales, presupuesto de la política de consumo, fuentes que no se
pudieron adquirir o un recurso que agotó sus revisiones. Corregida la causa,
`--reanudar` continúa sin repetir trabajo ni gasto. Detalles en
[operación](arquitectura/operacion.md), [consumo automático](arquitectura/consumo_automatico.md)
y [evidencia documental](arquitectura/evidencia_documental.md).

## Instalación

Desde `/ruta/local/produccion3`, con uv instalado:

```sh
uv sync --locked
PLAYWRIGHT_BROWSERS_PATH=0 uv run python -m playwright install --only-shell chromium
uv run produccion doctor
uv run produccion --help
```

El segundo comando descarga Chromium sin ventana dentro de `.venv` (no en la caché
global del usuario). El motor lo usa únicamente para leer páginas públicas cuyo
texto depende de JavaScript. Hay que repetirlo si `uv sync` reinstala Playwright.

Todo Python y sus dependencias se ejecutan en `.venv`. No instalar con pip global
ni usar `uv run --active` para apuntar a otro ambiente. La versión admitida es
Python 3.11. `uv.lock` fija las dependencias reproducibles. `requirements.txt` es
una exportación compatible para consumidores externos; no sustituye a
`pyproject.toml` ni a `uv.lock` como fuentes de dependencias.

Regenerar esa exportación únicamente desde el lockfile:

```sh
uv export --locked --format requirements.txt --no-dev --no-hashes --no-emit-project --output-file requirements.txt
```

## Configuración

Hito B: usar `PROVIDER_<ROL>` y `MODEL_<ROL>` en `.env_modelos`; si se omite la
pareja, sigue funcionando `OPENAI_MODEL_<ROL>`. El ejemplo incluye los diez roles.
Gemini requiere `GEMINI_API_KEY` en `.env`. `--ejecutor configurado` fija el perfil
completo y selecciona el proveedor efectivo por especialista. Consultar
[enrutamiento de proveedores](arquitectura/enrutamiento_proveedores.md) para
modelos compatibles, procedencia de fuentes y revisión explícita del perfil.

El paquete técnico se llama `motor-produccion`; el comando sigue siendo
`produccion`. El nombre del canal se puede definir con `CHANNEL_NAME` en `.env`
o en el entorno. Es opcional y no cambia nombres de paquetes, comandos ni rutas.
`canal crear` usa ese valor cuando no se indica `--nombre`. Cada video guarda
una copia versionada del perfil del canal. Idea Producer recibe ese perfil al ejecutarse.

Los servicios son opcionales en este hito. Para prepararlos, crear `.env` en la
raíz del sistema usando `.env.example` como plantilla y completar sus valores.
El entorno del proceso tiene prioridad, incluso cuando una variable está vacía.
La CLI no busca credenciales en la carpeta actual ni en carpetas de videos.
`doctor` informa valores ausentes sin mostrar claves y sin comprobarlas en la red.
Código de salida: `0` si el ambiente local funciona; `1` si hay un error local.

La herramienta histórica `herramientas/audio/7_audio_custom.py` mantiene su propia
configuración en `herramientas/audio/config/.env` o variables del entorno. Se
conserva intacta, incluido `--carpeta`. El adaptador nuevo toma la configuración
de la raíz del sistema y conserva sus ajustes de síntesis.

## Desarrollo

```sh
uv run ruff check .
uv run python -m pytest
```

Las pruebas son locales y no consumen APIs. Ruff revisa el código nuevo; el script
histórico de audio queda excluido para conservarlo intacto. Desde el Hito 5, cada
archivo nuevo de código o pruebas tiene un máximo de 150 líneas físicas y una
responsabilidad clara; véase [AGENTS.md](AGENTS.md).

## Documentación

- [GUIA.md](GUIA.md): hoja rápida con los comandos de uso diario.
- [index.md](index.md): punto de entrada operativo.
- [AGENTS.md](AGENTS.md): contrato del sistema, agentes y reglas de trabajo.
- [Operación y mantenimiento](arquitectura/operacion.md): rutina de un video,
  reanudación y recuperación.
- [Comandos por etapa](arquitectura/comandos_por_etapa.md): referencia detallada
  para diagnóstico, etapas aisladas y modo supervisado.
- [Flujo de producción](arquitectura/flujo_produccion.md) y
  [estructura de un proyecto](arquitectura/estructura_proyecto.md).
- Por tema: [proveedores](arquitectura/enrutamiento_proveedores.md),
  [consumo](arquitectura/consumo_automatico.md),
  [evidencia documental](arquitectura/evidencia_documental.md),
  [audio](arquitectura/departamento_audio.md),
  [visual](arquitectura/departamento_visual.md),
  [contenidos y empaque](arquitectura/hito7_contenidos.md),
  [producción automática](arquitectura/produccion_automatica.md),
  [control y entrega](arquitectura/control_entrega.md) y
  [entrega comercial](arquitectura/entrega_comercial.md).
- Planes: [`.agent/PLANS.md`](.agent/PLANS.md).

La configuración del paquete sigue la [documentación de uv](https://docs.astral.sh/uv/concepts/projects/config/).
