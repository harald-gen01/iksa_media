# Control y Entrega

El Hito 8 integra Production Validator y Production Packager como especialistas
locales deterministas. No invocan modelos, no consumen APIs y no corrigen el
trabajo de otros departamentos.

## Veredicto

`produccion control validar --ruta RUTA` exige etapa `PRODUCTION`, los checkpoints
vigentes de brief y guion, el TXT aprobado y las salidas canónicas de cortes,
audio, plan/recursos visuales, conductor, música, empaque y metadatos. Comprueba:

- existencia y SHA-256 de cada artefacto producido o aprobado;
- correspondencia literal de cortes y lote de audio;
- estado y hash de cada audio terminado;
- cobertura visual y correspondencia del manifiesto de recursos;
- habilitación exclusiva de visuales revisados sobre su hash exacto;
- referencias de segmentos a cámara y cobertura musical exacta.

Los veredictos son `READY_FOR_EDIT`, `INCOMPLETE` y `BLOCKED`. Cada problema indica
artefacto, responsable y criterio de aceptación. Un archivo registrado como
producido/aprobado que falta o cambió es un bloqueo. Una salida departamental
canónica todavía inexistente deja la producción incompleta.

Los recursos externos declarados `pending` —visuales, videos de GeminiFlow,
pistas, miniatura o audios aún no producidos— se incluyen en `pending_human` y no
bloquean por sí mismos. Control considera únicamente los recursos relacionados con
los manifiestos activos; borradores y derivados de versiones sustituidas no se
incluyen como producidos ni como pendientes. Esto no presenta recursos inexistentes
como creados o verificados.

## Paquete

`produccion entrega preparar --ruta RUTA` solo acepta un veredicto `READY_FOR_EDIT`. Copia las
versiones canónicas vigentes y los recursos realmente producidos, manteniendo sus
relaciones con los manifiestos activos y sus rutas relativas. No copia borradores,
versiones sustituidas, credenciales, intentos de proveedores,
bitácoras ni archivos pendientes inexistentes.

La carpeta contiene `inventario.json`, con origen, destino, tamaño y hash de cada
copia, y `INSTRUCCIONES_IMOVIE.md`. Primero se construye una carpeta hermana
`.READY_FOR_EDIT.<HASH>.tmp`; cuando coincide con el inventario se publica mediante
renombrado. Una ejecución interrumpida puede completar el mismo temporal o
reutilizar el paquete ya publicado. Cualquier contenido divergente se conserva y
produce un error para revisión manual; el motor no lo elimina ni sobrescribe.

La transición final es `PRODUCTION → READY_FOR_EDIT`. La edición en iMovie, la
elección definitiva de recursos y la publicación continúan bajo control humano.
Al hacer el handoff, `project.json` elimina mensajes departamentales ya resueltos
y conserva únicamente aportes humanos vigentes y tareas posteriores a la edición.
