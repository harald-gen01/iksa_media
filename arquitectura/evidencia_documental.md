# Evidencia documental local para Claim Auditor

El motor prepara fuentes antes de reservar la llamada Gemini. El preflight usa
solo las URLs del Research Brief candidato y, después del checkpoint, Claim
Auditor recibe los snapshots del brief aprobado. No usa Google Search, URL
Context ni descubre fuentes nuevas. El modo simulado y los manifiestos históricos
conservan compatibilidad.

## Original y derivados

`01_investigacion/fuentes/<clave>/` conserva `original.pdf` u `original.html`, `contenido.md`, las
páginas `pagina_NNN.png` seleccionadas y `snapshot.json`. La clave depende del
hash del brief, ID y URL exacta. El paquete se publica por renombrado tras
completar extracción/render; un fallo previo no publica un paquete parcial.
`01_investigacion/fuentes_<brief_id>.json` enlaza proyecto, brief, fecha, fuentes,
páginas, tamaños y hashes. Todos los archivos se registran como producidos y se
incluyen en Control/entrega. Eso no implica aprobación humana ni veracidad factual.

Un paquete completo se reutiliza sin descargar otra vez, incluso si falló el
registro del proyecto. Archivos modificados bloquean; no se reparan silenciosamente.
Un brief nuevo crea una identidad nueva. No existe caché global; todos los archivos
pertenecen a la raíz elegida por el usuario.
Los visuales documentales reutilizan el original del snapshot vigente cuando
existe; no vuelven a descargar otra versión de la misma URL.

## Descarga

Las fuentes documentales usan 90 segundos de timeout de socket y un presupuesto
de lectura de cuerpo de 90 segundos comprobado después de cada bloque, incluido
EOF. No es un deadline global: una lectura bloqueada puede agotar el timeout de
socket antes de comprobar el presupuesto. Las descargas no documentales conservan
30 segundos. No se añaden reintentos ni se desactiva TLS.

`SourceFetcher.fetch(..., document_only=True)` exige HTTPS en puerto 443, sin credenciales
en URL, DNS público e IP validada fijada conservando TLS/SNI. Solo acepta HTTP 200
directo, no redirecciones. Limita a 20 MB y acepta MIME PDF o `text/html` sin
compresión de transporte. PDF exige firma `%PDF-` y lectura válida del parser.
La validación TLS usa el bundle CA versionado de `certifi`; nunca desactiva la
verificación. Los bloqueos conservan el ID, la URL exacta y un código seguro de
causa para distinguir transporte, TLS, estado HTTP y procesamiento sin exponer
detalles internos.
Bloquea dominios de túneles comunes; no detecta todos
los túneles ni actúa como antivirus. HTTPS y hash prueban transporte/integridad,
no autoridad editorial ni ausencia de contenido malicioso.

## Extracción determinística

HTML: máximo 12 MB, UTF-8, elemento `html`, texto útil desde 80 caracteres (si pasa
de 200.000 se reduce de forma declarada a los bloques con los hechos del brief, sus
vecinos y los iniciales; no se rechaza),
1.000.000 de etiquetas de apertura y profundidad acotada. Se conserva el original
y Markdown con títulos y filas/celdas delimitadas. Se omiten scripts, estilos y
contenido explícitamente oculto. No se ejecuta JavaScript ni se cargan CSS,
enlaces o imágenes. No reproduce visibilidad CSS. Imágenes, recursos embebidos y
tablas con celdas combinadas se advierten como limitaciones; no se reconstruyen.
HTML usa `pages=0`, `mime_type=text/html` y el manifiesto `documents-v2`.
Los snapshots PDF anteriores se leen con valores predeterminados compatibles.
El snapshot HTML sirve a la auditoría textual; no produce una captura visual de
la página para producción. Un visual documental que la necesite sigue pendiente.

Se reutiliza `pypdfium2` instalado. Markdown conserva texto y números de página,
sin resúmenes LLM, OCR ni reconstrucción de tablas. Una página se renderiza entera
si tiene menos de 160 caracteres, sustituciones de texto, imágenes o seis números
o más. Los trazos vectoriales ordinarios no bastan por sí solos. Es una heurística
conservadora, no un detector perfecto de tablas. Un escaneo se envía como PNG.
Los PNG de auditoría intentan escala 2 y bajan determinísticamente a 1 o 0.75 solo
si el conjunto excede 10 MB. El PDF original no cambia y los recursos finales se
renderizan de nuevo desde ese original. Los PNG derivados conservan sus dimensiones
y usan una paleta adaptativa de 128 colores para respetar el límite agregado de la
solicitud sin trasladar el peso de color completo a Gemini.

Los PDF y las imágenes de fuentes externas se abren en un proceso aparte, sin
credenciales y con límites de tiempo, CPU y tamaño de archivo. El límite de memoria
no se aplica en macOS. Ese proceso no equivale a un sandbox del sistema operativo.

### Segundo intento con navegador

Cuando la descarga directa de una página HTML funciona pero su texto no existe
sin ejecutar JavaScript (`HTML_CONTENT_UNAVAILABLE`), el motor abre la misma URL
en Chromium sin ventana, en un subproceso sin credenciales, sin perfil del
usuario y con el sandbox de Chromium activo. Toda su red pasa por un proxy local
que solo acepta HTTPS por el puerto 443 y solo conecta con la dirección pública que
él mismo validó; eso incluye redirecciones y ventanas emergentes. Rechaza direcciones privadas,
multicast y traducciones IPv6 de una dirección privada, igual que la descarga
directa, que también exige HTTPS. Admite 64 conexiones a la vez y 50 MB por conexión.
Lo que una página pida por HTTP sin cifrar no se carga. Conserva `original.html` tal
como lo entregó el servidor y deriva `contenido.md` del DOM renderizado; el
snapshot queda con `acquisition: browser` y el texto declara que es derivado e
incluye el SHA-256 del DOM. Claim Auditor recibe esa advertencia.

El navegador no evade controles de acceso. Una respuesta 401, 403, 407, 429 o
451, una redirección a inicio de sesión o una verificación que ocupa el lugar del
contenido produce `SOURCE_ACCESS_CONTROL`, y una página de desafío anti-robot
que no entrega texto sigue fallando; en ambos casos Investigación sustituye la
fuente. Un 403 de la descarga directa no se reintenta con navegador. Los aportes
manuales y los PDF no pasan por el navegador.

La descarga directa se identifica como `ProductionEvidence/1.0`. Solo a `sec.gov` y
sus subdominios añade el correo `contact_email` de `.produccion.json` (`configurar
--contacto`): SEC EDGAR exige esa declaración y responde 403 sin ella. Identificarse no evade ningún control: un
sitio que rechaza a clientes automatizados sigue produciendo el mismo fallo.

Límites: 20 fuentes, 100 páginas por PDF, 200.000 caracteres por documento,
dimensión máxima 2.000 puntos, 8 millones de píxeles por render, 10 MB de PNG por
documento y 14 MB de derivados documentales por llamada.

Un documento real que excede un límite no se rechaza: se reduce de forma
declarada y se conserva todo el texto que cabe.

- Más de 100 páginas o de 200.000 caracteres: se lee localmente el texto de hasta
  1.000 páginas y se conservan primero las que contienen los hechos que el brief
  atribuye a esa fuente (frase literal o todas sus cifras), después sus páginas
  vecinas y por último las iniciales, hasta llenar el límite. No interviene
  ningún modelo. `contenido.md` abre con `Documento truncado: se extrajeron las
  páginas 1–8, 212–215 de 300`. Lo no extraído no puede sustentar afirmaciones.
- Más de 10 MB de PNG aun a escala 0.75: se renderizan primero las páginas sin
  texto suficiente, luego las que tienen imágenes y al final las posibles tablas.
  Cada página sin render queda marcada `Imagen omitida por límite de medios`.
- Una página que excede dimensión o píxeles baja de escala o queda sin imagen.
- Más de 14 MB entre todas las fuentes: se retiran imágenes de página, de mayor a
  menor, del manifiesto de evidencia; nunca texto ni fuentes.

Solo bloquea un documento del que no queda evidencia utilizable: sin texto y sin
ninguna página renderizable, o cuyo texto solo ya excede el límite de la llamada.
Reducir evidencia nunca facilita una aprobación: Claim Auditor sigue exigiendo un
extracto literal del material entregado y rechaza lo que no encuentra.

La extracción corre en subproceso con entorno mínimo sin claves, límite de
45 segundos totales, 30 de CPU, tamaño de archivos y core dumps desactivados.
En Linux limita espacio de direcciones a 2 GB; macOS no ofrece aquí ese mismo
límite. Es aislamiento de fallos, no un contenedor de seguridad multiusuario.
Un servicio alojado necesitaría aislamiento de red/sistema y memoria impuesto
por el SO. El parser no inicializa formularios, sigue enlaces ni ejecuta JavaScript.

## Auditoría

La solicitud incluye referencia/hash del manifiesto documental. Gemini recibe
brief/guion, Markdown y PNG tras comprobar sus hashes. Los registros `retrieved`
representan descarga local; no se atribuyen a URL Context. Recibo y tarea enlazan
la solicitud exacta, y promoción vuelve a validar evidencia vigente. El auditor
cita página y extracto en el diagnóstico; JSON válido no implica aprobación factual.

En modo comercial real, la misma preparación ocurre antes de exponer el Research
Brief al checkpoint. Si alguna fuente falla, el sistema registra source_id, URL y
código seguro en un diagnóstico y vuelve a Research Producer. El número total de
candidatos, incluido el primero, se limita por `max_attempts_per_work`; el tercero
fallido bloquea sin un cuarto intento. Los diagnósticos acumulan todas las URLs
rechazadas del ciclo y su reutilización falla localmente antes de otra descarga.
Cada URL exacta recibe un solo intento de descarga automática. Al agotarse la
tanda, el bloqueo entrega las URLs fallidas y señala
`01_investigacion/aportes/` para que el usuario pueda descargar y aportar los
PDF o HTML originales. Un brief nuevo sigue requiriendo aprobación.

`SOURCE_EVIDENCE_BLOCKED` informa fallo previo a reservar Gemini. No hay reintentos
automáticos. PDF corrupto, HTML dinámico insuficiente, límites excedidos o tipos
no soportados bloquean: esta versión cubre PDF y HTML estático; APIs y CSV quedan
fuera.
Las pruebas `tests/test_document_*.py` usan documentos locales y transportes
interceptados. El piloto HTML real validó descarga, snapshot, extracción,
recuperación y rechazo factual con Gemini. Las pruebas locales no demuestran
acceso a una fuente remota concreta.

## Aporte manual

El bloqueo `SOURCE_EVIDENCE_BLOCKED` invita a consultar `fuentes estado` antes
de reservar Gemini. `SIN_SNAPSHOT` informa ausencia local, no inaccesibilidad
remota demostrada. Una URL rechazada no se descarga automáticamente por segunda
vez: el usuario puede aportar el PDF o HTML original o solicitar otra fuente mediante
un brief nuevo que requiere aprobación. No se omiten fuentes.

`fuentes aportar` recibe un PDF o HTML estático de `01_investigacion/aportes/`, ID de fuente,
hash del brief vigente, hash del archivo, nombre del aportante y declaración
explícita de que lo obtuvo de la URL declarada. Acepta el brief aprobado o el
candidato vigente bloqueado por preflight; en este último caso solo admite las
fuentes fallidas del diagnóstico y no registra una aprobación humana. No acepta
una URL sustituta.
Valida contención, symlinks, tamaño, firma, hash y parser; publica y registra
el snapshot bajo el lock de ejecución. No ejecuta Gemini. Es idempotente y no
reemplaza originales diferentes. Reanudar reutiliza el snapshot y exige todas
las fuentes. La procedencia es `acquisition=manual` y `provided_by`; el auditor
recibe esa advertencia. Hash y parseo no prueban procedencia remota. El archivo
de aportes permanece; solo el snapshot registrado integra la evidencia.
Cuando todos los faltantes del candidato están aportados, la reanudación valida
los snapshots sin repetir las descargas ni llamar de nuevo a Research Producer y
devuelve el mismo brief a `AWAITING_BRIEF_APPROVAL`, donde el corredor comercial
lo autoriza técnicamente y continúa.
