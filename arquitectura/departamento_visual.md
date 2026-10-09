# Departamento Visual — Hito 6 y producción comercial

El motor diseña planes con cobertura completa y tres vías excluyentes de producción.
Dispone de render local determinístico con Matplotlib y Pillow, render de páginas
PDF con `pypdfium2`, adquisición de evidencia exacta y generación narrativa mediante
la API externa autorizada. En modo `supervisado`, estos trabajos se activan con
comandos explícitos y también pueden registrar aportes. En `comercial_automatico`,
el corredor produce el lote, solicita las revisiones Gemini y continúa sin añadir
un checkpoint humano. Configurar `OPENAI_MODEL_IMAGE_GENERATOR` por sí solo no
inicia producción fuera de ese corredor.

## Responsabilidades

WorkflowEngine delega la planificación al Visual Producer mediante el ejecutor
simulado o el adaptador OpenAI existente. `OPENAI_MODEL_VISUAL_PRODUCER` se resuelve
en `.env_modelos`; las credenciales siguen en `.env`. Las entradas incluyen brief
y guion aprobados, y el mismo manifiesto de cortes que consume Audio. No necesita
esperar la síntesis de todos los MP3 ni vuelve a dividir el texto.

VisualCoordinator comprueba cobertura, IDs consecutivos, nombres seguros y fuentes
del brief. Una fuente declarada no implica que el documento haya sido descargado
ni demuestra automáticamente la afirmación. El plan se acepta por contrato; no
se registra una tercera aprobación humana ni se aprueban recursos inexistentes.

Visual Asset Producer es un especialista local: prepara instrucciones 16:9 desde
la descripción del plan y solicitudes documentales para evidencia. En supervisado
registra los archivos proporcionados con su procedencia; en comercial, el
Production Coordinator le encarga cada recurso y utiliza el adaptador o renderer
correspondiente. No altera la narrativa ni verifica su propio trabajo. El registro
es una herramienta de apoyo, no un agente adicional.
Cada recurso declara una vía exclusiva: `Escena realista` usa
`narrative_generation`, `Visual explicativo` usa `deterministic_render` y
`Evidencia real` usa `source_only`. Evidencia carece de prompt y no puede aceptar
un recibo generado. Explicación carece de prompt y exige identificar el renderer.
Narrativa exige prompt y modelo, pero prohíbe texto, datos, gráficas, interfaces,
documentos, logotipos o pantallas generados; evita además hologramas, metáforas
monumentales y clichés financieros.
La descripción de evidencia debe poder ejecutarse únicamente con su fuente exacta;
no puede solicitar escenas, fondos o componentes secundarios ajenos. Solo admite
recorte, resaltado, encuadre y rotulación determinísticos.
Su dato exacto debe ser demostrable íntegramente por la única fuente declarada; no
puede fusionar hechos procedentes de URLs distintas.

La evidencia real es obligatoria como sustento de todo dato material. `source_only`
se usa cuando el original contiene una gráfica, tabla, diagrama u otra pieza visual
que puede renderizarse y recortarse con calidad. Cuando el dato solo aparece en
prosa, un resumen o una lista, o cuando la captura queda ilegible, mal encuadrada o
visualmente pobre, el plan usa una explicación visual determinística construida
con los datos verificados y muestra la fuente de origen. No se encadenan capturas
cuando la visualización explicativa conserva mejor los datos y su procedencia.
Portadas, autores, encabezados institucionales e identificación de expedientes no
convierten la prosa en una pieza visual; el gráfico, tabla o diagrama debe contener
por sí mismo el dato exacto que se pretende mostrar.

El renderer automático centra como conjunto las capas de una placa explicativa;
en barras integra la unidad en cada valor y no añade una insignia de unidad. La evidencia PDF localiza la
banda de cifras y, cuando el plan pide gráfica, tabla, serie, renglón o recorte,
prefiere la aparición documental inferior de un valor repetido antes que la prosa
introductoria. El cuadro 16:9 conserva proporción, reserva un pie oscuro y escribe
`Fuente:` con la URL exacta; una página completa diminuta no satisface legibilidad.

`visual renderizar-pagina-pdf` convierte una página real, numerada desde uno, en
PNG sin transcribirla ni recrearla. `visual componer-evidencia` conserva la página
completa y admite `crop_box` o hasta tres `crop_boxes` del mismo origen para hacer
legibles filas separadas. El recibo registra URL, hash del origen, especificación
y hash final. Una captura bloqueada, negra o que no muestre el dato se rechaza.
Una captura auténtica también se rechaza si queda ilegible, mal encuadrada o pobre
como imagen final. El diagnóstico vuelve a Visual Producer, que puede reemplazar
el recurso por un `Visual explicativo` determinístico construido con los datos
literales verificados y un pie de fuente visible. Ese recurso nuevo no se registra
como evidencia real ni imita la página original.

## Artefactos y estado

`active_visual_plan_id` referencia `05_plan_visual/plan_visual_vNNN.json`. El JSON
incluye respuesta tipada, ejecutor, modelo, solicitud y hash de instrucciones.
La tarea enlaza los IDs y el hash de las entradas. Su CSV de lectura tiene todas
las columnas y separa los cortes agrupados con `;`. Las fórmulas se neutralizan.

JSON y CSV registrados son inmutables. Una nueva versión conserva las anteriores
y sustituye únicamente la referencia activa antes de preparar recursos. Se puede
editar una copia del CSV para proponer cambios, pero el motor no la importa.
Editar directamente un artefacto registrado causa error de integridad.

`visual_coverage` relaciona cada corte con exactamente un ID visual. Un recurso
puede cubrir de uno a cuatro cortes consecutivos si representa la misma idea;
la agrupación es opcional. Durante un corte no existe cambio de recurso.
Solo se acepta cobertura completa, sin cortes ajenos. Todos los recursos del plan original son
`Pendiente`: el estado actual de archivos vive en el manifiesto de recursos.

`active_visual_assets_id` señala `10_manifiestos/visuales_vNNNNNN.json`. Cada nueva
recepción produce una versión, conservando las anteriores. Incluye hash del plan,
hash de instrucciones, modo real/simulado, nombres bajo `06_visuales/`, prompts o
especificaciones de render, fuentes, bloqueos y recibos. Los pendientes no tienen hash ni se presentan como
archivos creados. Los archivos encontrados por casualidad no se adoptan solos.

Un recibo declara ID visual, SHA-256 revisado, origen, tipo de origen, persona
que registra y modo. Material generado exige prompt y modelo; una composición
determinística exige renderer; material real exige URL. Cada recibo debe coincidir
con la vía del plan. Evidencia real requiere la URL exacta; esta relación también
se valida dentro del esquema persistido, no solo en el comando de recepción.

Registrar solo comprueba existencia, tamaño, ruta, hash y procedencia. El artefacto
permanece `pending` para Control y Entrega mientras el recurso está `produced` en
el manifiesto. En comercial, Production Reviewer usa Gemini para comprobar
alineación con el plan, legibilidad, balance, fidelidad a fuente, contexto, fuente
visible y ausencia de
evidencia sintética sobre ese mismo hash; el Coordinador Visual registra el
veredicto sin tomarlo por cuenta propia. Narrativa exige comprobar ausencia de
texto/datos/documentos falsos y estilo sobrio; explicación exige confirmar su
composición determinística. Cuando hay dato exacto, registra también la URL,
página o sección y el dato confirmado literalmente. En supervisado, el comando
de verificación conserva la ruta explícita equivalente.

Una revisión aprobada cambia el recurso a `verified` y habilita el artefacto como
`produced`. Un rechazo lo cambia a `rejected`, mantiene el diagnóstico histórico
y permite recibir un archivo corregido; repetir el mismo archivo rechazado falla.
El comando es `visual verificar --revision REVISION.json`. El recibo estructurado
documenta la inspección: no sustituye el acto real de comparar imagen y fuente.

## Reanudación y pruebas

La planificación y producción reutilizan intentos, respuestas y recibos
persistentes: una respuesta guardada se aplica sin otra llamada; un resultado
externo incierto exige resolver su consumo antes de reintentar. Cambiar entradas,
instrucciones o modelo no sustituye un trabajo terminado. La preparación y
recepción usan `.execution.lock` y ProjectStore. Si queda journal, ejecutar
`proyecto recuperar`; no borrar el registro pendiente.

Repetir planificación, preparación o un recibo idéntico conserva bytes y revisión.
Archivos ausentes, modificados, vacíos, enlaces simbólicos, hashes incorrectos y
mezcla de simulación/real producen errores. Las pruebas incluyen procesos nuevos
con conexiones bloqueadas y el adaptador OpenAI con proveedor interceptado.
El piloto comercial real validó las tres vías con 34/34 recursos producidos y
verificados: 14 narrativos, 12 explicativos determinísticos y 8 evidencias reales.
El corredor ejecutó el lote y sus revisiones como parte automática del recorrido
hasta `READY_FOR_EDIT`.

Código: `domain/visual.py`, `domain/visual_assets.py`, `orchestration/visual.py`,
`orchestration/automatic_assets.py`, `orchestration/asset_jobs.py`,
`orchestration/asset_production.py`, `orchestration/production_visual_review.py`,
`storage/visual_store.py`, `agents/visual_asset_producer.py`,
`agents/visual_simulated.py`, `visual_render.py`, `visual_diagram.py`,
`pdf_render.py`, `evidence_render.py` y `visual_cli.py`.
Todos los archivos nuevos de código y pruebas respetan el máximo de 150 líneas.
Pillow, Matplotlib y pypdfium2 viven exclusivamente en `.venv`, declarados en
`pyproject.toml`, `uv.lock` y `requirements.txt`.
