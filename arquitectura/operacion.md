# Operación y mantenimiento

## Iniciar o reanudar

Cada video usa una raíz absoluta elegida por el usuario. Antes de trabajar:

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
si lo aprueba se abre el Checkpoint 2.
Los checkpoints se registran exclusivamente con `aprobar brief` y `aprobar guion`
después de revisar sus archivos y hashes. Ambos comandos preguntan `[y/N]` por
defecto. Si la aprobación humana ya fue
expresada al orquestador, este puede añadir `--confirmar`; versión, hash y
verificación siguen siendo obligatorios y no se infiere ninguna aprobación.

En `PRODUCTION`, completar Audio, Visual, Contenido Humano, Música, Packaging y
Metadata. Una corrección humana limitada al copy se versiona sin repetir al
modelo; después de producir y registrar el PNG, su revisión se conserva contra el
hash exacto:

```sh
uv run produccion youtube revisar-texto-miniatura --ruta RUTA --texto 'TEXTO EXACTO'
uv run produccion youtube registrar-miniatura --ruta RUTA --recibo RECIBO.json
uv run produccion youtube aprobar-miniatura --ruta RUTA --confirmar
uv run produccion youtube metadatos --ruta RUTA --ejecutor openai
```

La aprobación de miniatura no es un tercer checkpoint y no modifica la imagen.

Cuando Audio termine, `produccion audio unir --ruta RUTA` crea opcionalmente una
narración continua para revisión auditiva. Es un derivado local sin recodificación;
los cortes permanecen como fuentes canónicas para el montaje. Después de escuchar
el archivo vigente, registrar la decisión sin modificarlo:

```sh
uv run produccion audio aprobar-union --ruta RUTA --confirmar
```

Cuando las salidas vigentes estén listas, ejecutar:

```sh
uv run produccion control validar --ruta RUTA
uv run produccion entrega preparar --ruta RUTA
```

Los ejecutores simulados son solo para proyectos de prueba. OpenAI y ElevenLabs
son opciones explícitas; sus preflights, checkpoints y autorizaciones de lote no
se infieren por tener credenciales configuradas.

## Recuperación

Si existe `.project.pending.json`, ejecutar `proyecto recuperar` antes de cualquier
otra escritura. Los intentos externos inciertos no se repiten automáticamente.
Su registro conserva únicamente un diagnóstico seguro —clase y, cuando existan,
estado HTTP, código y request ID— sin cuerpo remoto, prompt ni credenciales.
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
