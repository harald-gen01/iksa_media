# Hito F — Operación local y entrega comercial

El motor es una aplicación local BYOK: el cliente aporta sus credenciales y
elige modelos. No hay servicio alojado, cobro integrado ni publicación automática.
El Hito G quedó demostrado con un piloto comercial real que llegó a
`READY_FOR_EDIT`; las pruebas locales continúan protegiendo su regresión sin
consumir proveedores.

## Instalación y configuración

Usar una copia del repositorio correspondiente a la versión entregada, Python
3.11 y uv. Desde esa raíz:

```sh
uv sync --locked
uv run produccion doctor
```

Todo Python se ejecuta en `.venv`. Crear `.env` desde `.env.example` y
`.env_modelos` desde `.env_modelos.example` solo si no existen; nunca sobrescribir
la configuración previa. Completar credenciales en `.env`, modelos exactos y
proveedores en `.env_modelos`. No fijar secretos en código, perfiles ni proyectos.
Doctor verifica presencia local, no acredita conexión ni disponibilidad remota.

El canal tiene un ID estable independiente de su nombre visible. Cada video
requiere una raíz absoluta elegida por el cliente, fuera del repositorio si así
lo desea; no se infiere ni reutiliza una carpeta de proyecto sin autorización.

```sh
uv run produccion proyecto crear --ruta RUTA_ABSOLUTA --titulo TITULO --perfil PERFIL_JSON --modo comercial_automatico
uv run produccion perfil-ejecucion fijar --ruta RUTA_ABSOLUTA
uv run produccion flujo automatico --ruta RUTA_ABSOLUTA --ejecucion real --entrada RUTA_ABSOLUTA/idea/idea.json --max-acciones 100
```

El usuario debe guardar su idea en `RUTA_ABSOLUTA/idea/idea.json` antes del primer
recorrido; el motor no inventa la idea ni usa una entrada temporal. Crear el
proyecto registra automáticamente una instantánea de la política canónica. Para
cambiar sus límites de forma explícita se usa `consumo registrar`; una nueva
versión no reinicia el consumo acumulado.

Consultar [perfiles](enrutamiento_proveedores.md) y [política de consumo](consumo_automatico.md)
para opciones y formatos. El corredor investiga, valida fuentes y se detiene en el
brief. Después de leerlo, el usuario registra el único checkpoint humano comercial
con versión y hash exactos:

```sh
uv run produccion aprobar brief --ruta RUTA_ABSOLUTA --version VERSION --sha256 SHA256 --por usuario --confirmar
uv run produccion flujo automatico --ruta RUTA_ABSOLUTA --ejecucion real --max-acciones 100
```

Repetir `flujo automatico` sin `--entrada` continúa desde el primer pendiente
hasta entrega, bloqueo o límite operativo; no repite trabajo ya recibido.
En simulación usar otro proyecto y `--ejecucion simulada`, sin credenciales ni
consumo real. No mezclar modos de ejecución. La guía de un paquete simulado
advierte explícitamente que no debe publicarse.

## Datos y consumo

OpenAI recibe las entradas necesarias para los autores y generación narrativa;
Gemini recibe brief, guion, textos o imágenes para sus revisiones, sin identidad
del autor en la vista de revisión. ElevenLabs recibe cada texto de locución.
Research y auditoría pueden consultar fuentes; las evidencias documentales se
adquieren de las URLs exactas registradas. Los datos enviados salen del equipo.

Antes de autorizar, el cliente debe revisar las condiciones vigentes de cada
proveedor y confirmar que puede enviar esas fuentes y materiales. La aceptación
guardada en la política no configura retención, derechos ni controles remotos.
El motor no promete ausencia de conservación externa. Las cuotas son cantidades
discretas acumuladas, no precios ni un tope monetario. El cliente controla cuentas,
facturación y revocación de claves directamente con los proveedores.

## Entrega y diagnóstico

```sh
uv run produccion flujo estado --ruta RUTA_ABSOLUTA
uv run produccion control validar --ruta RUTA_ABSOLUTA
uv run produccion entrega preparar --ruta RUTA_ABSOLUTA
uv run produccion proyecto verificar --ruta RUTA_ABSOLUTA
```

Control exige promoción del guion, perfiles compatibles, auditoría factual,
revisiones independientes actuales, audio completo/técnicamente comprobado y
unido, cobertura visual completa, miniatura y metadatos. La guía y el inventario
se publican junto con los archivos comprobados. Solo MP4 del conductor y pistas
musicales pendientes permanecen como trabajo humano no bloqueante. La edición
en iMovie y la publicación siguen bajo control del usuario.

`CONTROL_BLOCKED` identifica el primer control fallido; `control validar` muestra
el diagnóstico completo. Restaurar o generar una versión válida, sin fingir una
aprobación. `ACTION_LIMIT` permite repetir. `UNKNOWN_EXTERNAL_RESULT` requiere
reconciliar la reserva con evidencia antes de reintentar; no borrar ni adivinar
su estado. Un journal pendiente exige `proyecto recuperar`.

Repetir entrega comprueba archivos y hashes del paquete, sin nuevas llamadas.
Un archivo cambiado o ajeno bloquea y se conserva. Una nueva versión puede
archivar automáticamente una entrega anterior registrada solo si está intacta;
la copia queda recuperable en `10_manifiestos/entregas_anteriores/<id>/`.

## Evidencia de aceptación

El piloto real terminó en `READY_FOR_EDIT` con una sola aprobación humana del
Research Brief. Entregó 299 archivos: brief y fuentes, 34 cortes, 34 MP3 y
narración unida, 34 visuales, guía musical, segmentos del conductor, empaque,
metadatos, miniatura e inventario. `proyecto verificar` reportó cero errores; la
suite final aprobó 461 pruebas, además de Ruff, Doctor y `git diff --check`.
Los once artefactos pendientes del proyecto son exclusivamente MP4 del conductor
y pistas musicales permitidas por este contrato.

## Distribuir el motor

Distribuir una versión revisada del repositorio, no un archivo de todo el disco.
Incluir código, instrucciones, documentación, ejemplos y archivos de dependencias
fijadas. Excluir `.env`, `.env_modelos`, cachés, `.venv`, proyectos, audios, imágenes,
paquetes de videos y credenciales. Los `.example` sí se incluyen. Revisar el
inventario de distribución antes de enviarlo; `.gitignore` ayuda, pero no reemplaza
esa revisión. Esta entrega requiere el repositorio y sus instrucciones, no solo
instalar una rueda Python aislada.
