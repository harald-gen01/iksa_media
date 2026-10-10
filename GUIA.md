# Guía rápida de comandos

Todos se ejecutan desde `/ruta/local/produccion3`. Cualquier comando
lista sus opciones con `--help`.

## Producir un video

```sh
uv run produccion producir --idea 'La idea del video'
uv run produccion producir --archivo /ruta/a/idea.txt
```

Crea la carpeta del video, corre hasta `READY_FOR_EDIT` sin pedir aprobaciones y
arma el MP4. Al final imprime la ruta, la etapa y, si se detuvo, el motivo.

| Opción | Para qué |
| :--- | :--- |
| `--titulo 'Título provisional'` | Nombrar el proyecto y su carpeta |
| `--contexto 'Audiencia y tratamiento'` | Cambiar la audiencia solo en este video |
| `--ejecucion simulada` | Ensayar sin gastar APIs |
| `--sin-video` | Entregar el paquete sin armar el MP4 |
| `--json` | Imprimir el resumen final como JSON |

## Continuar un video que se detuvo

```sh
uv run produccion producir --reanudar /ruta/del/video
```

No repite trabajo ni gasto ya hecho.

## Añadir música

1. Abrir `video_final/escenas_v001.md` dentro de la carpeta del video: indica el
   inicio y fin de cada escena y el nombre del archivo de su pista.
2. Guardar una pista por escena en `07_musica/` con ese nombre
   (`escena_001_pista.mp3`, `escena_002_pista.mp3`, …).
3. Volver a armar; tarda segundos:

```sh
uv run produccion video ensamblar --ruta /ruta/del/video
```

Queda `video_final/video_musica_v001.mp4`. Una escena sin archivo queda sin música.

## Cambiar el título o el texto de la miniatura

```sh
uv run produccion youtube revisar-titulo --ruta /ruta/del/video --titulo 'Nuevo título'
uv run produccion youtube revisar-texto-miniatura --ruta /ruta/del/video --texto 'NUEVO TEXTO'
uv run produccion producir --reanudar /ruta/del/video
```

El tercer comando regenera miniatura, metadatos y entrega. La imagen de fondo de
la miniatura se conserva.

## Consultar sin cambiar nada

```sh
uv run produccion proyecto estado --ruta /ruta/del/video
uv run produccion proyecto verificar --ruta /ruta/del/video
uv run produccion flujo estado --ruta /ruta/del/video
uv run produccion doctor
```

| Comando | Qué dice |
| :--- | :--- |
| `proyecto estado` | Etapa, versiones y pendientes |
| `proyecto verificar` | Si falta o se alteró algún archivo |
| `flujo estado` | El último bloqueo y su mensaje |
| `doctor` | Ambiente y credenciales, sin llamar a ningún servicio |

## Si se detiene

| Código | Qué hacer |
| :--- | :--- |
| `BUDGET_EXHAUSTED` | Se agotó un límite de la política; registrar límites nuevos con `consumo registrar` y reanudar |
| `SOURCE_PREFLIGHT_EXHAUSTED` | No hubo fuentes accesibles tras dos tandas; aportar los originales en `01_investigacion/aportes/` o cambiar la idea |
| `REVIEW_LIMIT` | Un recurso agotó también su replanteamiento; revisar el diagnóstico del revisor |
| `CONFIGURATION_REQUIRED` | Falta un modelo o una credencial; correr `doctor` |
| `UNKNOWN_EXTERNAL_RESULT` | Una llamada quedó sin resultado cierto; la línea `diagnostico` nombra el tipo de falla. Resolverla con `consumo resolver` antes de reanudar |

Detalle de cada bloqueo en
[consumo automático](arquitectura/consumo_automatico.md).

## Configuración inicial

Se hace una vez por máquina y se repite solo si cambia la carpeta de proyectos,
el perfil del canal o la audiencia por defecto:

```sh
uv run produccion configurar --raiz /ruta/a/proyectos_videos \
  --perfil /ruta/a/canal.json --contexto 'Audiencia y tratamiento del canal' \
  --contacto correo@dominio.org
```

`--contacto` es el correo que el motor declara al descargar fuentes públicas.
Sitios como SEC EDGAR rechazan con 403 a quien no se identifica.

## Qué entrega cada video

| Carpeta | Contenido |
| :--- | :--- |
| `READY_FOR_EDIT/` | Paquete completo: guion, cortes, audios, visuales, miniatura, metadatos, fuentes e instrucciones |
| `video_final/` | Video armado, guía de escenas y, con pistas, el video con música |
| `07_musica/` | Guía musical por escena y las pistas que coloque el usuario |
| `08_conductor/` | Textos para grabar la introducción y la salida |

Más detalle: [README](README.md), [operación](arquitectura/operacion.md),
[video base](arquitectura/video_base.md) y
[comandos por etapa](arquitectura/comandos_por_etapa.md).
