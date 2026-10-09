# Automatizar el motor comercial después del Research Brief

Estado: **COMPLETO — A–G implementados; piloto real en `READY_FOR_EDIT`**.

Este ExecPlan es un documento vivo y debe mantenerse conforme a
`.agent/PLANS.md`. Parte de la línea base `594ac24`, etiquetada
`hito-9-funcional`, y se trabaja en `feat/automatizacion-comercial`.

## Purpose / Big Picture

El motor actual termina un video de extremo a extremo, pero pide decisiones
humanas durante el guion, el consumo de proveedores y la revisión de varios
recursos. La versión comercial debe conservar toda validación útil y retirar al
usuario de las decisiones editoriales rutinarias. El usuario entregará la idea,
aprobará el Research Brief y después el sistema avanzará por sí solo hasta un
paquete `READY_FOR_EDIT`, salvo que exista un bloqueo real.

En el modo comercial, OpenAI investigará, escribirá, corregirá y generará los
recursos que le correspondan. Gemini actuará como contraparte independiente para
validar los textos y auditar las afirmaciones; el código comprobará contratos,
hashes, cifras, fuentes, cobertura y estado. Ningún modelo podrá modificar
`project.json`, aprobar su propia salida ni registrar una decisión directamente.

La primera entrega comercial será una aplicación local con credenciales del
cliente, también llamada BYOK (bring your own key). Los modelos exactos estarán
en `.env_modelos`; las claves estarán exclusivamente en `.env`. Una versión
alojada o SaaS queda fuera porque exige otro diseño de autenticación, aislamiento,
facturación y tratamiento de datos.

La demostración final será observable así: un proyecto nuevo en modo
`comercial_automatico` llegará a `AWAITING_BRIEF_APPROVAL`; el usuario aprobará
el brief una sola vez; una segunda ejecución recorrerá Writer, Validator, Claim
Auditor y producción, y terminará en `READY_FOR_EDIT` sin solicitar aprobación
del guion, audio, imágenes, miniatura o metadatos. La edición en iMovie y la
publicación en YouTube seguirán fuera del motor. Los videos de Gemini Flow no se
producirán ni serán requisito comercial.

## Progress

- [x] 2026-10-03 — Replantear el plan visual de `negocio_formula_magica`. La
  regla final exige evidencia real para todo dato material: se usa el original
  cuando contiene una gráfica, tabla o diagrama legible; una página de prosa no
  sirve como visual por ser auténtica y se transforma en una composición
  determinística con dato y fuente exactos. El plan v7 cubre 46/46 cortes con 10
  escenas narrativas y 36 explicativos, sin capturas documentales directas. Los
  46 PNG quedaron producidos, inspeccionados y verificados contra sus hashes; el
  proyecto regeneró empaque y metadatos, produjo `miniatura_v002.png`, aprobó
  Control sin bloqueos y alcanzó `READY_FOR_EDIT` en la revisión 246. Los
  recursos rechazados del plan v1 permanecen únicamente como historial.
- [x] 2026-10-03 — Generalizar la recuperación documental para cualquier video:
  descargar primero PDF o HTML de cada URL aprobada, detectar páginas anti-bot y
  aceptar el original aportado solo después del fallo. Los aportes manuales ahora
  pueden sustituir una captura defectuosa mediante una versión nueva, conservando
  originales, manifiestos y hashes anteriores. El límite individual continúa en
  10 MB y el conjunto documental subió de 12 a 14 MB: el piloto real necesitó
  13,280,683 bytes. F1 y F11 quedaron como aportes manuales; las otras 17 fuentes
  fueron descargadas. Claim Auditor aprobó 13 afirmaciones; el usuario aprobó el
  guion v1 y el proyecto llegó a `PRODUCTION`, revisión 26. Quedaron preparados
  46 cortes, plan visual de 37 recursos, segmentos del conductor, guía musical,
  empaque y metadatos. El usuario autorizó después el lote ElevenLabs de 12,212
  caracteres: los 46 MP3 quedaron completos y se unieron por stream copy en una
  narración de 783.996 segundos, revisión 120. La suite completa aprobó 478 pruebas
  y reveló una coordenada visual
  obsoleta; corregida ésta, la regresión de 55 pruebas afectadas pasó, junto con
  Ruff y `git diff --check`.
- [x] 2026-10-03 — Recuperar snapshots PDF extensos sin elevar el límite de 10 MB
  ni degradar originales. Las páginas con texto y trazos vectoriales ordinarios
  dejaron de generar PNG; imágenes, escaneos y tablas siguen seleccionándose. El
  renderer conserva escala 2 cuando cabe y reduce únicamente los derivados de
  auditoría a 1 o 0.75 cuando el total lo exige. F2, F4, F8 y F16 del proyecto
  `negocio_formula_magica` quedaron descargadas; F11 quedó entonces pendiente de
  aporte humano por HTTP 403, sin llamada a Gemini. Regresión dirigida: 44 pruebas
  y Ruff.
- [x] 2026-09-22 — Separar el linaje económico de correcciones visuales por
  recurso causal (`visual_producer:image:visual_NNN`) y reanudar el plan v5 sin
  ampliar ni reiniciar la política de consumo. La regresión dirigida cerró con
  37 pruebas y Ruff; el proyecto real resuelve `plan_visual_v005` como
  `visual_producer:image:visual_003`, conserva política v1 con límite 3 y verifica
  con cero errores. Con autorización posterior del usuario, una sola llamada de
  Gemini revisó y aprobó el plan v5; consumo Gemini quedó en 16/150 y la siguiente
  acción es `preparar:visuales`.
- [x] 2026-09-22 — Hacer que el corredor comercial regenere un plan visual cuando
  cambia el contrato de Visual Producer y prohibir evidencia `source_only` desde
  HTML. Enrutar además los rechazos de escenas y placas al Visual Producer con el
  diagnóstico, en vez de repetir un renderer que no puede cambiar la receta. La
  placa local dejó de imprimir `exact_fact` como tercera capa duplicada, da escala
  dominante a títulos numéricos y elevó la procedencia a 18 px. La regresión
  dirigida cerró con 19 pruebas, Ruff y diff correctos; el proyecto
  `finanzas_amor_hijos` conservó Investigación, Editorial y audio, generó el plan
  v5 y quedó íntegro ante el límite de revisiones de su política.
- [x] 2026-09-15 — Endurecer la producción visual a partir del piloto: placas
  explicativas con composición vertical adaptable, barras sin unidad duplicada,
  evidencia documental legible con procedencia visible y regresiones que midan
  la composición final en 1920×1080. La validación dirigida cerró con 40 pruebas;
  la suite completa con 462, Ruff y diff correctos. No se modificaron artefactos
  del piloto ni se consumieron proveedores externos.
- [x] 2026-09-13 — Reutilizar el original binario de una miniatura ya pagada
  cuando Gemini rechace únicamente su composición y producir una recomposición
  local con procedencia encadenada. La regresión focalizada cerró con 23 pruebas
  aprobadas y Ruff correcto. El piloto produjo `miniatura_youtube_v003` con hash
  `784623a3...` sin otra llamada externa; su revisión quedó bloqueada antes de
  reservar Gemini por la reserva incierta anterior. Control continúa exigiendo
  reconciliarla con evidencia explícita.
- [x] 2026-09-13 — Registrar para el piloto `prueba_proyecto_02` la política v5
  autorizada por el usuario, con `openai_calls=100`. Los demás techos permanecen
  sin cambios y la ampliación no resolvió ni repitió llamadas inciertas.
- [x] 2026-09-13 — Validar todas las `render_recipe` contra el brief antes de
  aceptar o enviar a revisión un plan visual y separar título y cuerpo en las
  placas determinísticas. El plan v006 produjo y verificó sus 34 recursos,
  incluido `visual_004` corregido, antes de la entrega real.
- [x] 2026-09-13 — Ligar `resource_key` de consumo al hash de instrucciones del
  especialista. Una revisión contractual explícita conserva recibos y gasto, pero
  no hereda el límite de versiones del contrato anterior. Regresión dirigida de
  consumo, producción, actos y revisiones: 32 pruebas aprobadas; Ruff correcto.
  El piloto quedó bloqueado antes de `visual_002` y espera reanudación tras la
  suite completa.
- [x] 2026-09-13 — Corregir la contradicción descubierta por el piloto entre
  cortes sin actos, Visual Producer obligado a no inventarlos y Production
  Reviewer obligado a exigirlos. Visual Producer ahora infiere actos como
  metadata narrativa del guion; el contrato local rechaza etiquetas desconocidas
  antes de Gemini. Los rechazos se cuentan por versión de instrucciones del autor
  cuando existe perfil fijado, conservando el historial y permitiendo recuperar
  el proyecto mediante revisión explícita del perfil. Validación dirigida: 38
  pruebas aprobadas y Ruff correcto. El piloto reanudó con plan v004, cobertura
  34/34, cinco actos y revisión Gemini aprobatoria; recursos pendientes. Suite
  completa final: 444 pruebas aprobadas en 184.29s; Doctor y diff correctos.
- [x] 2026-09-12 — Implementar preflight comercial de todas las fuentes antes
  del checkpoint del brief. Cada fallo queda versionado con source_id, URL y
  causa segura, regresa a Research Producer y consume como máximo el valor
  canónico `max_attempts_per_work`, incluido el primer candidato; el tercero
  bloquea sin cuarto intento. `PDF_PAGE_LIMIT` se elevó de 20 a 100 y se propaga
  desde el worker. Regresión dirigida: 14 pruebas aprobadas; suite completa: 438
  aprobadas en 187.48s. El piloto agotó correctamente tres candidatos y no creó
  un cuarto; quedó en `SOURCE_PREFLIGHT_EXHAUSTED`. Después se añadió acumulación
  de URLs rechazadas y bloqueo local de reutilización; 9 pruebas dirigidas pasan.
- [x] 2026-09-12 — Elevar el máximo documental a 100 páginas para PDFs descargados
  o aportados manualmente. Cada URL exacta conserva un solo intento automático;
  al agotarse Investigación, el diagnóstico y el bloqueo entregan las URLs y la
  carpeta canónica `01_investigacion/aportes/`. Se conservan los límites de 20 MB,
  texto, píxeles, PNG y derivados. Un aporte puede resolver el candidato de
  preflight antes de aprobarlo; la reanudación reutiliza sus snapshots y regresa
  el mismo brief al checkpoint sin otra llamada de Investigación. Las 28 pruebas
  dirigidas y Ruff pasan; la suite completa cerró con 442 pruebas aprobadas en
  185.02s, sin llamadas a proveedores.
- [x] 2026-09-12 — Corregir la interacción entre la segunda tanda explícita de
  Investigación y `max_resource_revisions`. La autorización amplía únicamente
  las versiones de Research Producer hasta completar los tres candidatos de la
  tanda; el valor canónico permanece en 3 para los demás roles y ciclos. Ruff y
  17 pruebas dirigidas pasan; la suite completa cerró con 442 pruebas aprobadas
  en 195.29s, sin proveedores.
- [x] 2026-09-12 — Alinear el inicializador con la estructura canónica: todo
  proyecto crea `idea/`, `01_investigacion/fuentes/` y
  `01_investigacion/aportes/`. La prueba general de creación verifica todas las
  rutas de `DIRECTORIES`; no se añade una ruta especial de reparación. Ruff y 54
  pruebas dirigidas pasan. El proyecto limpio `prueba_proyecto_02` confirmó la
  estructura completa sin proveedores.
- [x] 2026-09-12 — El piloto real llegó a Claim Auditor con guion v1 y Validator
  aprobatorio, pero la adquisición de S1 falló antes de reservar Gemini porque
  `http.client` no encontraba un emisor en el almacén CA de Python. Se incorporó
  `certifi` como dependencia directa manteniendo TLS/SNI e IP fijada; los errores
  ahora identifican source_id, URL y causa segura. Regresión documental: 38
  pruebas aprobadas. Reanudación del mismo proyecto pendiente.
- [x] 2026-09-12 — La política aprobada dejó de ser una decisión repetida por
  proyecto: `arquitectura/consumo_automatico.md` contiene el único bloque JSON
  canónico y el motor lo valida y registra automáticamente al crear o reanudar
  en real un proyecto comercial sin política. No se llamaron proveedores.
- [x] 2026-09-12 — El usuario aprobó para el piloto real la política completa:
  OpenAI 20 llamadas, Gemini 100 llamadas, ElevenLabs 20000 caracteres, 25
  imágenes, tres intentos por trabajo y tres revisiones adicionales por recurso;
  proveedores OpenAI/Gemini/ElevenLabs y sus condiciones aceptados. Son techos
  acumulados y no se amplían automáticamente. No se ejecutaron proveedores.
- [x] 2026-09-12 — El usuario fijó `elevenlabs_characters=20000` para el piloto
  real de nueve minutos. Esta decisión inicial quedó incorporada después en la
  política completa documentada arriba; no ejecutó llamadas externas.
- [x] 2026-09-11 — Implementar HTML estático y aporte manual de PDF autorizado.
  Snapshot original/Markdown con hashes, procedencia manual explícita, comandos
  `fuentes estado` y `fuentes aportar`, reanudación y pruebas locales sin APIs.
  Suite completa: 431 pruebas aprobadas en 182.90s; transporte/aporte dirigido:
  18 aprobadas tras endurecer la consulta de integridad. Ruff y diff correctos.
  No se modificó el piloto real ni se hicieron solicitudes de red. Smoke real
  HTML pendiente; la auditoría parcial con fuentes omitidas no está habilitada.
- [x] 2026-09-11 — Smoke real HTML con Apple completado en proyecto temporal:
  transporte `text/html`, snapshot `documents-v2`, original y Markdown con hash,
  una fuente `retrieved`, solicitud Gemini `gemini-3.8-flash` y JSON Claim Audit
  válido. La respuesta de Claim Audit usa `overall_verdict` (no `verdict` de
  Validator); no se volvió a imprimir el cuerpo remoto. El snapshot temporal se
  eliminó al terminar; el piloto canónico no fue tocado. La ruta HTML queda
  validada de extremo a extremo. Adobe PDF continúa inaccesible y el piloto G
  completo aún requiere un proyecto con brief/guion reales y sus fuentes.
- [x] 2026-09-11 — Verificación factual del smoke HTML: una llamada adicional a
  `gemini-3.8-flash` devolvió JSON válido, `overall_verdict=RECHAZADO`, un claim
  `SIN_RESPALDO`, cero claims sin mapear y una fuente `retrieved`. El rechazo es
  el resultado esperado para el guion simulado sin respaldo; demuestra que HTML
  llega al Claim Auditor y que no se aprueba solo por tener snapshot válido.
- [x] 2026-09-10 — Ajuste local autorizado para probar Adobe con timeout PDF
  de 90 segundos (socket y presupuesto de cuerpo comprobado tras cada lectura).
  Otros recursos conservan 30 segundos. TLS, URL/IP, MIME, firma y tamaño sin
  cambios. Pruebas de descarga/snapshot: 16 aprobadas; Ruff y diff correctos.
  Esta validación no descargó Adobe ni llamó a Gemini; smoke real pendiente.
  Un timeout observado previamente no demuestra bloqueo de Adobe ni identifica
  por sí solo la fase de lectura. El timeout de socket no es un deadline global.

- [x] 2026-09-10 — Implementar evidencia PDF local para Claim Auditor, autorizada
  por el usuario: descarga HTTPS acotada desde el brief aprobado, original
  inmutable, Markdown por página y PNG conservador para páginas visuales.
  Hashes conectados a entradas, recibo, tarea, promoción y entrega. El visual
  documental reutiliza el mismo original. Suite general: 404 pruebas en 190.75s;
  tras los últimos ajustes, grupo de snapshots/assets/producción: 10 aprobadas
  (incluye un caso nuevo no recolectado por la suite), y flujo documental: 2
  aprobadas. Ruff, Doctor y diff correctos. No hubo llamadas reales ni nuevas
  dependencias. El smoke Adobe y el piloto real siguen pendientes.
- [x] 2026-09-10 — Preparación de auditoría G: URLs exactas en una parte explícita
  de la solicitud y consulta previa en las instrucciones del especialista.
  Regresión: JSON aprobatorio sin metadatos continúa rechazado por el coordinador,
  con una sola solicitud y sin inventar recuperación. 23 pruebas dirigidas pasan;
  Ruff y diff correctos. No hubo llamadas reales en este ajuste.
- [x] 2026-09-13 — Sustituir el smoke específico de Adobe por el piloto real con
  fuentes coherentes aprobadas. Claim Auditor aprobó el guion v2 contra snapshots
  documentales; el recorrido completo llegó a entrega. Adobe no es dependencia
  de aceptación ni excepción por dominio.
- [x] 2026-09-08 — Se congeló la implementación existente en el commit
  `594ac24` y la etiqueta `hito-9-funcional`; 244 pruebas, Ruff y Doctor pasaron.
- [x] 2026-09-08 — Se creó la rama `feat/automatizacion-comercial` y este
  ExecPlan antes de modificar código de producto.
- [x] 2026-09-08 — Se revisaron los contratos actuales de flujo, estado,
  Editorial, Claim Auditor, producción y configuración de proveedores.
- [x] 2026-09-08 — El usuario aprobó el ExecPlan y confirmó el cambio de modelo
  para iniciar el Hito A. Alcance de esta entrega: modos y autorización; Gemini,
  consumo real y corredor integral permanecen en sus hitos posteriores.
- [x] 2026-09-08 — Hito A: modos inmutables, promoción editorial atómica,
  autorización compartida por consumidores y Control, inventario comercial y
  compatibilidad de manifiestos/journals heredados. 267 pruebas pasan, Ruff y Doctor
  correctos. El recorrido comercial simulado entrega desde procesos nuevos con
  solo aprobación humana del brief. La ejecución comercial real sigue bloqueada.
- [x] Hito B — Implementación terminada el 2026-09-08 tras autorización del
  usuario: configuración neutral, GeminiExecutor, router, perfil transaccional,
  revisión explícita e invalidación selectiva. Suite final: 305 pruebas aprobadas
  en 78.24 segundos; Ruff y Doctor correctos. Las 38 pruebas nuevas no consumen APIs.
- [x] Hito C — Automatizar Writer → Validator → Claim Auditor hasta promoción o
  replanteamiento, manteniendo un único checkpoint editorial humano.
  Iniciado el 2026-09-09 tras confirmación del usuario. Alcance: contratos de
  revisión independientes del proveedor, cobertura factual exacta, promoción
  multiproveedor ligada al perfil y regresión de ciclos/enmiendas. Consumo real
  permanece bloqueado hasta D; pruebas con transportes locales sin red.
  Cierre: 329 pruebas aprobadas en 87.40 segundos, Ruff y Doctor correctos.
- [x] Hito D — Registrar una política de consumo por proyecto y construir el
  corredor reanudable hasta producción.
  Iniciado el 2026-09-09 tras confirmación del usuario para implementar el hito.
  Implementados política versionada, reservas persistentes, recuperación de
  respuestas y estado operativo separado. El corredor prepara guion y cortes;
  informa `PRODUCTION_PENDING_E` para la producción automática posterior.
  Cierre: `350 passed in 107.77s`; Ruff, Doctor y `git diff --check` correctos.
  No hubo llamadas a APIs ni modificaciones de credenciales o proyectos históricos.
- [x] Hito E — Automatizar generación y revisión independiente de los entregables
  posteriores al guion.
  Iniciado tras confirmación del usuario para implementar E. Implementados:
  audio técnico, revisor de producción Gemini, adquisición/generación visual,
  miniatura y coordinación persistente. Recorridos simulado y multiproveedor con
  proveedores ficticios llegan a `PRODUCTION_PENDING_F`.
  Cierre 2026-09-10: suite general `370 passed in 137.74s`; después de incorporar
  la última recuperación de audio, pruebas dirigidas `8 passed in 14.14s`.
  Ese grupo incluye una prueba agregada tras recolectar la suite general:
  371 casos distintos validados en conjunto. Ruff, Doctor y `git diff --check`
  correctos; todos los archivos nuevos de código permanecen bajo 150 líneas.
- [x] Hito F — Endurecer Control, Delivery y manejo de bloqueos del modo comercial.
  Iniciado el 2026-09-10 tras autorización del usuario. Alcance: compuerta
  comercial estricta, evidencia activa, revisiones y audio vigentes, empaquetado
  reanudable y operación BYOK. Validación local sin llamadas externas.
  Implementación completa. Primera suite general: 378 pruebas aprobadas;
  grupo dirigido de Control, entrega, perfiles y CLI: 14 aprobadas.
  Cierre 2026-09-10: `378 passed in 192.34s`; Ruff, Doctor y `git diff --check`
  correctos. El recorrido multiproveedor ficticio y la CLI sin red entregan
  `READY_FOR_EDIT` con solo aprobación humana del brief. No se consumieron APIs
  ni se modificaron credenciales o proyectos históricos. Los archivos nuevos
  siguen dentro de 150 líneas. G conserva el piloto real pendiente.
- [x] Hito G — Piloto real `prueba_proyecto_02` completado en `READY_FOR_EDIT`
  con una sola aprobación humana del brief. Suite final: 461 pruebas aprobadas;
  Ruff, Doctor, diff e integridad correctos.
- [x] 2026-09-10 — Diagnóstico de preparación G: DNS falla dentro del sandbox;
  fuera de él resuelve y Google devuelve HTTP 404 a una consulta pública sin
  credenciales. El ejecutor ahora distingue `gemini_connection_error` de una
  respuesta inválida, sin divulgar mensajes remotos ni reintentar. Las 16 pruebas
  dirigidas de Gemini, fuentes y transportes pasan. Smoke real pendiente.

## Surprises & Discoveries

- 2026-10-03: El contrato verificaba procedencia y fidelidad de `source_only`,
  pero no impedía que Visual Producer usara documentos como cobertura ordinaria.
  Un recurso puede ser factual y técnicamente correcto y aun así resultar pobre
  para el espectador. La decisión de mostrar el original necesita una justificación
  narrativa anterior al renderer.
- 2026-10-03: Una respuesta HTTP válida puede contener únicamente una barrera
  anti-bot. F1 había quedado registrado como HTML recuperado aunque su texto era
  “Making sure you're not a bot”. El extractor ahora lo rechaza como
  `HTML_ACCESS_CHALLENGE`. Al aportar después el PDF original, el manifiesto v2
  sustituyó la fuente vigente sin alterar la captura histórica. Los derivados
  totales crecieron 1,280,683 bytes sobre el límite de 12 MB.
- 2026-10-03: Gemini respaldó todas las afirmaciones pero unió párrafos al copiar
  tres extractos y dejó sin mapa apariciones repetidas de `2024`, `2025` y `500`.
  La comparación literal ahora tolera únicamente diferencias de espacios y saltos
  de línea; la cobertura por aparición siguió bloqueando el primer resultado. El
  reintento produjo un mapa completo y aprobatorio.
- 2026-10-03: Cuatro PDFs legítimos excedían 10 MB porque cualquier trazo
  vectorial marcaba una página como visual. Tras corregirlo, tres documentos
  necesitaron todavía reducción adaptativa y F2 exigió escala 0.75: son derivados
  para auditoría; el original verificado continúa siendo la fuente de cualquier
  recurso visual final. La página HTML F11 de SEC responde 403 al transporte
  local y queda pendiente de aporte humano, sin sustituir su URL aprobada.
- 2026-09-22: Un plan comercial aceptó páginas HTML aprobadas como `Evidencia
  real`; la adquisición documental las recuperó correctamente, pero el renderer
  las rechazó porque solo PDF e imagen pueden convertirse en evidencia visual.
  El motor general detectaba instrucciones visuales obsoletas, pero el coordinador
  comercial de Producción no consultaba esa señal antes de seguir con recursos.
- 2026-09-22: Una placa determinística rechazada volvió al renderer con la misma
  receta y produjo bytes idénticos. El diagnóstico debe regresar al Visual
  Producer; después de hacerlo, el plan v5 agotó correctamente el límite económico
  de tres revisiones antes de otra llamada a Gemini.
- 2026-09-22: El plan v5 había corregido el contenido de `visual_003`, pero el
  renderer todavía imprimía el `exact_fact` completo como tercera capa. Además,
  un título numérico usaba la misma escala editorial de cualquier título y la URL
  permanecía en 16 px. La vista previa local permitió cerrar esos riesgos sin
  registrar el PNG ni consumir proveedores.
- 2026-09-22: `production_feedback_id` ya conservaba en el plan v5 la revisión
  causal de `visual_003`; faltaba usarla al construir las claves económicas del
  autor y del revisor. La procedencia existente permitió corregir la granularidad
  sin migrar manifiestos ni reinterpretar recibos históricos.
- 2026-09-15: La inspección humana del piloto encontró fallas que habían pasado
  contrato y revisión: el recortador de PDF solo conocía una banda vertical de
  cifras, las placas usaban coordenadas superiores fijas y las barras reutilizaban
  `unit` como kicker y como insignia. Las pruebas comprobaban dimensiones y
  presencia de píxeles, pero no balance, ocupación ni procedencia visible.
- 2026-09-13: La reserva incierta de OpenAI Images bloquea correctamente cualquier
  reserva posterior, incluida una llamada distinta a Gemini. La recomposición
  local puede avanzar y publicar bytes con procedencia encadenada, pero la revisión
  y Control no pueden continuar hasta resolver el intento `5718ec9f...`.
- 2026-09-13: El plan visual v005 pasó contrato y revisión, pero cuatro recetas
  contenían paráfrasis o unidades no literales y solo fallaron al producir
  `visual_005`. La misma corrida mostró que `visual_004` era un PNG íntegro y
  legible, aunque el renderer había colapsado `title` y `body` en un único bloque;
  la revisión multimodal no detectó esa pérdida de jerarquía.
- 2026-09-13: La evidencia `visual_005` del plan v006 tenía PDF íntegro, pero el
  localizador exigía la prosa completa del brief dentro de una sola página. El
  original contiene las mismas cifras en una gráfica y texto con otra redacción;
  una comparación literal de la frase no puede ubicar esa evidencia.
- 2026-09-13: El piloto real produjo 34 audios válidos, pero agotó tres revisiones
  del plan visual porque los cortes no incluían actos. Las instrucciones ordenaban
  declarar el acto como no identificado y el revisor exigía asignarlo; ambos
  agentes obedecieron contratos incompatibles. Además, el conteo histórico no
  distinguía una versión corregida de las instrucciones del autor.
- 2026-09-13: Al filtrar rechazos por versión contractual, el conteo debe descartar
  primero revisiones de otros `resource_key`; de lo contrario una revisión textual
  posterior puede intentar interpretar los bytes de una imagen previa como JSON.
  La regresión multiproveedor de extremo a extremo detectó este borde.
- 2026-09-13: El límite económico de versiones usaba un `resource_key` estable por
  rol y ciclo, pero omitía la versión de instrucciones. Por eso el perfil v2 dejó
  de contar los rechazos semánticos viejos y aun así el presupuesto técnico seguía
  viendo cuatro planes en una sola línea.
- 2026-09-12: Los diagnósticos de preflight contenían solo el intento inmediato;
  brief v3 reutilizó las URLs BLS/LinkedIn rechazadas en brief v1. El límite evitó
  una cuarta llamada, pero la convergencia necesita memoria acumulada del ciclo.
  Los diagnósticos ahora incluyen `rejected_urls` y bloquean su repetición antes
  de red. El piloto consumió 11 unidades OpenAI y 1 Gemini; Claim Auditor no fue
  llamado después del bloqueo documental.
- 2026-09-12: La URL S1 de Stanford respondió HTTP/2 200 y `text/html` con `curl`,
  pero Python falló durante el handshake con `CERTIFICATE_VERIFY_FAILED` antes de
  enviar HTTP. El problema era el almacén CA del runtime, no evidencia de bloqueo
  del dominio ni motivo para añadir una excepción por fuente.
- 2026-09-11: No hay evidencia de que Adobe exija HTTP/2: las pruebas aportadas
  muestran error de stream HTTP/2 y timeouts HTTP/1.1. La ausencia de snapshot
  publicado no localiza por sí sola la fase de fallo. El piloto fue inicializado
  anteriormente con artefactos simulados; no se utilizó ni modificó para esta
  ampliación y no debe presentarse como un piloto comercial real aprobado.
- 2026-09-11: La procedencia manual necesita distinguirse de la descarga remota;
  el hash garantiza identidad/integridad local, no autenticidad del origen.
  HTML estático tampoco garantiza contenido dinámico ni visibilidad CSS.
- 2026-09-10: PDFium instalado no implementa context manager en documentos/páginas;
  se usa `contextlib.closing`. macOS rechaza el límite RLIMIT_AS utilizado; el
  worker aplica límites de tiempo/CPU/archivos y Linux aplica además memoria
  virtual. El aislamiento de seguridad multiusuario queda fuera de este motor
  local. Se comprobó extracción textual, escaneos, vectores y heurística numérica.
- 2026-09-10: Tras activar crédito, Validator y Claim Auditor devolvieron JSON
  válido; el reporte anterior no imprimió el veredicto del Validator, por lo que
  no demuestra aprobación editorial. Claim Auditor mostró cero fuentes exitosas;
  no se registraron los demás estados y no se puede concluir que omitió la
  herramienta. El smoke mezcló hechos simulados con una URL Adobe y debe
  reemplazarse por entradas coherentes antes de evaluar calidad factual.
- 2026-09-10: Los dos intentos previos solo devolvieron
  `gemini_invalid_result`; no prueban recepción ni consumo por Google. Se reprodujo
  `gaierror`/`httpx.ConnectError` dentro del sandbox y conectividad correcta fuera.
  La documentación oficial de Generate Content muestra `gemini-3.8-flash` con
  `client.models.generate_content`; no hay evidencia que justifique migrar a
  Interactions para corregir este fallo.

- F: el Control anterior trataba cualquier recurso pendiente como humano, incluso
  audios o miniaturas comerciales. Ahora la compuerta comercial exige producción
  completa y limita el pendiente no bloqueante a MP4 del conductor y pistas.
- F: el corredor devolvía complete al ver READY_FOR_EDIT sin comprobar la copia
  publicada. Ahora repite Control y verifica el inventario/carpeta antes de declarar
  cierre. Un paquete alterado se conserva y bloquea sin llamadas nuevas.
- F: la revisión explícita de un perfil podía terminar con una entrega anterior
  todavía en READY_FOR_EDIT. Se conserva solo si coincide con un manifiesto
  histórico registrado; después se publica la nueva versión por renombrado.

- E: mutar un diccionario opcional no marca el campo como explícito para el
  serializador heredado. Las revisiones parecían guardarse, pero no sobrevivían al
  reinicio; asignar el diccionario completo preserva compatibilidad y persistencia.
- E: la publicación de MP3 podía preceder al guardado de su manifiesto. La
  recuperación acepta únicamente el hash antiguo registrado o el hash exacto de
  la respuesta pendiente; conserva ambos originales y nunca repite síntesis.
- E: el SDK Gemini serializa bytes con base64 URL-safe. La prueba de transporte
  decodifica ese formato y verifica igualdad binaria, no solo presencia de adjunto.
- E: una descripción visual libre no es una receta gráfica ejecutable. Se añadió
  `render_recipe` opcional, compatible con artefactos históricos, para placas y
  comparaciones de dos valores literales. Otros renderers quedan bloqueados.
- E: cambiar únicamente Gemini de producción invalidaba la promoción por ID de
  perfil, aunque Editorial no cambiara. Se conserva el perfil histórico de la
  promoción solo cuando es ancestro del vigente y todos los perfiles intermedios
  mantienen íntegros los cinco roles de Investigación/Editorial y transporte.
  Nunca se reescribe la promoción ni se crean aprobaciones humanas.

- D: los IDs de solicitud contienen la revisión administrativa. Registrar un
  bloqueo o cambiar presupuesto podía crear un ID nuevo para las mismas entradas.
  Las reservas usan una clave estable sin esa revisión; los recibos conservan el
  sobre original y la salida aplicada enlaza al recibo y al intento de consumo.
- D: Research OpenAI permite tres turnos, mientras otros roles permiten uno.
  Se reserva el máximo configurado para que la cuota no subestime llamadas; el
  cargo conservador se mantiene al cerrar el recibo. No equivale a dinero o tokens.
- D: una respuesta de audio podía quedar publicada antes de cerrar la reserva.
  AudioBudget reconcilia los cortes completos o recuperables usando el registro de
  síntesis y su hash antes de intentar cualquier corte nuevo.
- D: guardar un bloqueo con el guardado ordinario fallaba cuando un artefacto
  estaba dañado. `ProjectStore.record_automation` permite registrar únicamente
  estado operativo y bitácora, conservando sin cambios los artefactos y permisos.

- C: `AutomaticPromotion` limitaba ejecución a simulación y OpenAI no compartía
  la vista ciega de Gemini. Se incorporaron promoción multiproveedor y una vista
  tipada común. La cobertura numérica por cadenas permitía cubrir 12 con 312;
  ahora comprueba posiciones y tokens exactos, incluidas apariciones repetidas.
- C: la enmienda humana existente solo admite VALIDATING/AWAITING_SCRIPT_APPROVAL;
  un TXT comercial promovido modificado bloquea integridad y no puede reautorizarse.
  Ahora se admite incorporar una única edición del TXT, restaurar el original,
  invalidar derivados y repetir auditoría con trazabilidad hasta el Writer.
- C: la décima acción podía producir un brief nuevo correctamente y aun así
  terminar con error de límite. El corredor comprueba checkpoints tras cada
  acción. Además verifica integridad al entrar, incluso si ya existen cortes.

- Preparación B: la documentación distingue Interactions y generateContent;
  el requisito SDK >2.0 corresponde al ejemplo Interactions, no demuestra un
  mínimo universal. Se verificará el SDK instalado y el transporte exacto antes
  de fijar esa decisión. Referencias oficiales consultadas:
  https://ai.google.dev/gemini-api/docs/generate-content/url-context y
  https://googleapis.github.io/python-genai/.
- Preparación B: `.env_modelos.example` omite Claim Auditor aunque Settings lo
  exige. La migración debe cubrir los diez roles LLM, y Doctor debe comprobar
  solo las credenciales de los proveedores seleccionados.

- Hito A: agregar campos predeterminados a Pydantic altera la serialización de un
  journal o inventario antiguo. ProjectState conserva la ausencia de sus campos
  nuevos al serializar un documento heredado; DeliveryManifest conserva el formato
  supervisado anterior. Hay pruebas de lectura y recuperación byte-estables.
- Hito A: el piloto histórico tiene una edición externa en
  `piloto_real_hito9/video/08_conductor/segmentos_v001.md`: agrega «Jhon Ternus» y
  «Continuamos». Su hash actual es `b3c0799e7261657c9db6f96497da51773a0ae430da4ae59c9aff76b0090161ac`;
  la copia entregada conserva `7d884648c4fd2a405e7d4310f82ab434295290d0eba0435ac9aa60402cdf32f8`.
  `proyecto verificar` informa exactamente esa diferencia y 11 pendientes históricos.
  No se restauró ni incorporó esa edición. No corresponde a código del Hito A.

- El motor actual impide mezclar ejecutores reales distintos, salvo una excepción
  puntual entre OpenAI y ElevenLabs. La versión comercial necesita OpenAI,
  Gemini, ElevenLabs y especialistas locales en un mismo proyecto; la protección
  correcta es impedir mezcla entre simulación y ejecución real y fijar un perfil
  multiproveedor, no exigir un solo ejecutor.
- `AWAITING_SCRIPT_APPROVAL` y la comprobación `approved=True` están incorporados
  en transiciones, lectura de entradas, CLI y pruebas. Quitar solamente la
  pregunta de la CLI produciría un estado semánticamente falso; hace falta una
  autorización automática distinta de una aprobación humana.
- El ejecutor actual avanza como máximo diez acciones y la producción real tiene
  decenas de recursos. El corredor comercial debe persistir después de cada
  acción y poder continuar por lotes sin asumir que todo cabe en una llamada.
- Una salida JSON conforme al esquema no garantiza corrección semántica. El
  ejecutor Gemini debe seguir usando los contratos Pydantic y además pasar las
  invariantes locales existentes.
- El acceso de Gemini a una URL puede fallar por paywall, seguridad, tipo de
  contenido o disponibilidad. Una fuente no recuperada no puede contarse como
  evidencia verificada; debe quedar como rechazo o bloqueo explícito.
- Las llamadas de Gemini con grounding pueden estar sujetas a conservación de
  datos y condiciones adicionales del proveedor. La distribución comercial debe
  explicarlo al cliente y exigir aceptación de la política de proveedores; BYOK
  no elimina esa obligación.

## Decision Log

- 2026-10-03: La evidencia real es obligatoria como base de todo dato material.
  Primero se intenta mostrar el original como `source_only`, bien renderizado y
  recortado. Si no produce una imagen clara, los mismos datos verificados pasan a
  un visual explicativo determinístico con la fuente de origen visible; la
  evidencia no se sustituye ni se aproxima.
- 2026-10-03: Una captura documental debe superar fidelidad y calidad visual. Si
  el recorte contextual no logra una composición 16:9 clara, Visual Asset Producer
  bloquea y devuelve el diagnóstico; Visual Producer lo reclasifica como explicación
  determinística con datos literales y fuente visible. La reconstrucción no se
  registra como evidencia real ni pretende imitar el documento.
- 2026-10-03: Una revisión de perfil describió por error `Evidencia real` como una
  opción no predeterminada. Esa interpretación quedó revocada antes de producir
  recursos: la obligatoriedad factual anterior gobierna las revisiones siguientes.
- 2026-10-03: La inspección de los recursos históricos confirmó que ampliar prosa,
  resúmenes o listas de un PDF produce las capturas rechazadas. La evidencia real
  continúa siendo obligatoria, pero `source_only` se limita a gráficas, tablas,
  diagramas u otras piezas visuales originales que admiten un encuadre terminado;
  los datos alojados en prosa pasan a composición determinística con fuente visible.
- 2026-10-03: El plan v006 todavía trató encabezados de expediente, portada/autores
  y un pasaje editorial como evidencia visual directa. Se cerró la ambigüedad:
  `source_only` exige que una gráfica, tabla o diagrama original contenga por sí
  mismo el dato exacto; la identidad documental no vuelve visual a la prosa.
- 2026-10-03: Corregir instrucciones con un manifiesto visual cuyos recursos siguen
  pendientes no debe invalidar guion, cortes ni audio. El motor confundía el
  manifiesto producido con archivos visuales producidos, regresó el piloto a
  `RESEARCH` y se reparó con una transición auditada. La condición ahora exige al
  menos un `visual_asset` físico no pendiente; la regresión tiene prueba dedicada.
- 2026-10-03: Aplicar la misma política documental a todos los proyectos y tipos
  admitidos: intentar descarga automática de PDF o HTML estático; ante fallo de
  transporte, tipo o barrera de acceso, solicitar exactamente la URL aprobada.
  El aporte manual conserva autor, hash y origen declarado y crea una versión
  vigente nueva si ya había snapshot o manifiesto, sin sobrescribir el historial.
  Elevar solo el límite agregado de derivados documentales a 14 MB; mantener 10 MB
  por PDF y 12 MB para otros adjuntos de Production Reviewer.
- 2026-10-03: Tratar un extracto del guion como literal cuando sus caracteres y
  puntuación coinciden y solo varía el espacio en blanco. La cobertura numérica
  calcula los intervalos sobre el guion original y sigue exigiendo cada aparición.
- 2026-10-03: Mantener el presupuesto documental en 10 MB por PDF. Seleccionar
  PNG solo para imagen, texto insuficiente o posible tabla y aplicar escalas
  determinísticas 2, 1 y 0.75 hasta cumplir el límite. Nunca recomprimir ni
  modificar el PDF original; los visuales finales vuelven a renderizarlo. Un 403
  documental se comunica para aporte humano en vez de disfrazar el transporte o
  cambiar la URL aprobada.
- 2026-09-22: Una nueva versión del plan causada por el rechazo de un PNG o prompt
  hereda el `resource_key` de ese diagnóstico. Su autor y su revisión independiente
  comparten un linaje compuesto por rol y recurso causal. Las correcciones generales
  del plan permanecen en `visual_producer`; ningún recibo histórico se reclasifica.
- 2026-09-22: Tratar HTML como soporte factual para visuales explicativos y nunca
  como captura documental. Un cambio de instrucciones de Visual Producer debe
  abrir una versión nueva del plan también dentro del corredor comercial; las
  versiones y recursos históricos permanecen para auditoría.
- 2026-09-22: Enrutar al Visual Producer las correcciones de escenas narrativas y
  visuales explicativos. Conservar la regeneración local para evidencia PDF, cuyo
  recortador sí interpreta el número de ronda. No ampliar límites de consumo sin
  una autorización explícita del usuario.
- 2026-09-22: Tratar `exact_fact` como prueba de procedencia de una tarjeta, no
  como contenido adicional que deba imprimirse. Los títulos puramente numéricos
  reciben 112 px y la procedencia 18 px; ambas reglas se validan antes de consumo.
- 2026-09-15: Corregir la causa en renderers determinísticos y sus compuertas, no
  mediante instrucciones estéticas adicionales al modelo. La placa calculará el
  bloque completo antes de ubicarlo; una unidad de barras aparecerá una sola vez;
  la evidencia reservará un pie de procedencia y rechazará composiciones cuya
  región documental quede por debajo del umbral de legibilidad. Las pruebas
  observarán los bytes finales y no solo la validez del contrato.
- 2026-09-13: Una corrección de layout de miniatura puede reutilizar el original
  inmutable de una respuesta anterior si conserva su hash y enlaza el recibo
  padre. La recomposición es local, no reserva otra imagen y debe ser revisada de
  nuevo por Gemini. Una reserva externa incierta continúa bloqueando Control
  hasta resolverse con evidencia; no se infiere `not_sent` ni `consumed`.
- 2026-09-13: Ejecutar la validación determinística de recetas como parte de la
  aceptación local de `VisualPlan`, antes de guardar el plan o consumir Gemini.
  Las placas renderizarán `title` y `body` como capas visuales separadas; el
  revisor externo conserva su función independiente, pero no reemplaza estas
  invariantes comprobables por código.
- 2026-09-13: Al reutilizar un nombre de archivo de un plan histórico, permitir
  reemplazo solo si los bytes existentes coinciden con una respuesta de imagen
  inmutable y registrada. Archivar primero esos bytes; una colisión desconocida
  o modificada continúa bloqueando y nunca se sobrescribe.
- 2026-09-13: Para evidencia PDF, conservar primero la coincidencia literal y
  admitir como respaldo determinístico una página única que contenga todos los
  tokens numéricos del reclamo. Cero o varias coincidencias continúan bloqueando;
  el mecanismo no interpreta prosa ni recrea el documento.
- 2026-09-13: Si varias páginas contienen todos los números, desempatar solo por
  coincidencia léxica de palabras materiales y exigir un máximo único. Un empate
  léxico se resuelve solo si una página concentra todos los números en un tramo de
  texto estrictamente menor. Si persiste, bloquea. El resultado conserva página
  completa y original con hash.
- 2026-09-13: La revisión previa de instrucciones visuales se reserva para escenas
  generativas, donde evita consumir una imagen con un prompt defectuoso. Recetas
  determinísticas y evidencia pasan sus compuertas locales y Gemini revisa sus
  bytes finales; exigir bytes en la etapa previa creó una corrección imposible.
- 2026-09-13: La evidencia PDF con varias cifras se recorta verticalmente usando
  coordenadas del texto embebido y la banda numérica inequívoca más compacta. Se
  conserva el ancho completo, margen contextual, original y hash; no usa OCR ni
  recrea el documento. Una banda ambigua no se recorta.
- 2026-09-13: Un rechazo de bytes producidos localmente vuelve al productor local,
  no al autor del plan en OpenAI. El diagnóstico forma parte del nuevo trabajo y
  `RESOURCE_UNCHANGED` bloquea si el renderer no obtiene bytes distintos.
- 2026-09-13: La identidad versionada del renderer local forma parte de cada
  especificación binaria. Un cambio técnico invalida su caché sin eliminar ni
  sobrescribir respuestas históricas; rutas generativas conservan su identidad.
- 2026-09-13: Tras el primer rechazo de un recorte PDF, el renderer amplía una vez
  el contexto superior de la misma página. La ronda forma parte de la especificación;
  no interpreta el diagnóstico ni permite ampliaciones indefinidas.
- 2026-09-13: En la segunda corrección PDF, componer dos franjas exactas de la
  misma página —contexto superior y detalle numérico— con separador visible. No se
  transcribe ni recrea contenido; si no existe espacio suficiente usa recorte continuo.
- 2026-09-13: Tres rechazos de miniatura cierran esa versión y regresan su diagnóstico
  a Packaging Producer. La nueva versión usa un linaje `thumbnail:<artifact_id>`.
  El generador recibe solo elementos visuales y prohibición de texto; Pillow añade
  el copy una vez. No se filtra `thumbnail_spec` como prompt contradictorio.
- 2026-09-13: Tratar los actos como metadata narrativa que Visual Producer puede
  inferir del guion aprobado, no como evidencia factual. Rechazar localmente los
  sentinelas de acto desconocido antes de una revisión externa. Cuando un perfil
  explícitamente revisado cambia las instrucciones de un autor, contar rechazos
  únicamente dentro de esa versión contractual, sin borrar artefactos históricos.
- 2026-09-13: Incluir `instruction_sha256` en la identidad acumulativa del recurso.
  El `work_key` ya lo contenía para recuperación exacta; incorporarlo también a
  `resource_key` separa contratos revisados sin ampliar cuotas ni borrar consumo.
- 2026-09-12: Preflight de todas las fuentes antes del checkpoint humano en modo
  comercial real. Reutiliza snapshots por brief, entrega fallos estructurados a
  Research Producer y usa `max_attempts_per_work` como límite total de candidatos.
  No omite fuentes, no amplía límites y no crea un cuarto intento. Cambiar una
  fuente de un brief ya aprobado produce un brief nuevo y otra aprobación humana.
- 2026-09-12: Usar el bundle CA de `certifi` para todas las descargas HTTPS, sin
  desactivar verificación ni crear listas por dominio. Un fallo conserva
  source_id, URL exacta y código seguro; continúa bloqueando antes de reservar
  Claim Auditor y no autoriza redirecciones ni fuentes sustitutas.
- 2026-09-11: Extender solo a HTML público estático y PDF. Sin APIs/CSV,
  navegación, descubrimiento de enlaces ni sustitución de URL aprobada. HTML
  conserva original y texto Markdown sin ejecutar scripts ni cargar subrecursos.
  Tablas conservan filas/celdas; imágenes y tablas complejas se señalan como
  limitaciones, nunca se reconstruyen. Un aporte PDF queda ligado al brief,
  source_id, URL, hash y persona que declara su origen; no prueba origen remoto.
  La falta de evidencia sigue bloqueando antes de Gemini y ofrece recuperación
  opcional. Omitir fuentes y continuar con auditoría parcial queda fuera de este
  cambio: requiere un contrato factual específico para no aprobar sin respaldo.
- 2026-09-10: Snapshot por proyecto y brief, sin caché global ni embeddings.
  Reutilizar PDFium instalado para extracción y render; procesar en subproceso
  con límites de tiempo/CPU/archivo y límites explícitos de páginas, texto y
  píxeles. La heurística visual conserva imágenes, vectores y páginas con
  posibles tablas numéricas; no garantiza comprensión de estructura tabular.
  Los originales y derivados se registran con SHA-256; Claim Auditor recibe
  Markdown y PNG, con herramientas de búsqueda/URL Context desactivadas en esta
  ruta. Los modos anteriores conservan lectura compatible de sus manifiestos.
- 2026-09-10: Hacer explícitas las URLs en el contenido enviado, manteniendo los
  metadatos del proveedor como única evidencia técnica y las compuertas existentes.
  La instrucción puede favorecer la consulta pero no garantiza su ejecución.
  No cambiar coincidencia exacta de URLs ni interpretar una cita textual como
  recuperación. Referencia: https://ai.google.dev/gemini-api/docs/generate-content/url-context.
- 2026-09-10: Mantener Generate Content y corregir únicamente la clasificación
  segura de conexión y timeout. Verificar con transporte interceptado que un
  error de conexión se identifica sin filtrar secretos ni repetir solicitudes.
  Las llamadas reales requieren ejecución con acceso a red y su consumo acotado.

- Decisión F: aplicar la compuerta completa a todo proyecto comercial, sin usar
  `production_e_started` como opción para evadir validaciones. El modo supervisado
  conserva sus pendientes y contratos históricos. Los escenarios comerciales de
  A se amplían para recorrer E antes del handoff.
- Decisión F: solo MP4 del conductor y pistas musicales son pendientes humanos
  comerciales no bloqueantes. Audio, visuales, miniatura o revisiones faltantes
  bloquean. Un paquete publicado se vuelve a comprobar al reanudar, sin reemplazar
  contenido divergente ni consumir proveedores.
- Decisión F: al revisar una producción ya entregada, se conserva su carpeta
  anterior en `10_manifiestos/entregas_anteriores/<id>` únicamente si coincide
  byte a byte con una entrega registrada. Un paquete alterado o ajeno bloquea,
  nunca se archiva ni sustituye automáticamente.

- Decisión E (2026-09-10): fuente documental automática limitada a imagen directa
  o PDF público sin redirección, original adjunto al revisor y límite total 12 MB.
  HTML/paywall/ubicación ambigua bloquean; no se reemplazan por contenido sintético.
  Comparaciones usan Matplotlib existente; placas y copy usan Pillow existente.
- Decisión E (2026-09-10): tres rechazos se cuentan por recurso y guion, a través
  de revisiones de plan y reinicios. El revisor nunca corrige ni registra aprobación
  humana. El control de audio es técnico/heurístico, no reconocimiento del habla.

- Decisión E: agregar un especialista `production_reviewer`, con contrato propio
  para revisión textual y multimodal. Usa Gemini; por defecto hereda el modelo
  configurado de Validator, con instrucciones y perfil propios. Los coordinadores
  conservan la validación determinística y el enrutamiento de las correcciones.
- Decisión E: conservar las respuestas binarias originales e intentos por hash
  antes de publicar sus archivos. Una regeneración solo sustituye la copia de
  trabajo rechazada; conserva el original recuperable y sus diagnósticos.
- Decisión E: el alcance termina en entregables producidos y revisados; el
  endurecimiento final de Control comercial y el piloto real permanecen en F–G.

- Decisión D (2026-09-09): reservar por una clave de trabajo independiente de la
  revisión del manifiesto. Las respuestas recibidas se conservan con la solicitud
  original y se reutilizan únicamente si todas las entradas siguen coincidiendo.
  Registrar estado operativo o ampliar presupuesto no habilita duplicar llamadas.
- Decisión D (2026-09-09): contar límites discretos acumulados durante toda la
  vida del proyecto. Research OpenAI reserva tres llamadas, su máximo configurado;
  otros roles reservan una. El cargo es conservador y no representa dinero ni
  tokens. Los límites de imágenes y revisiones quedan disponibles para E.
- Decisión D (2026-09-09): un resultado incierto bloquea nuevas reservas incluso
  tras cambiar presupuesto o solicitar reintento. `consumo resolver` exige autor
  y evidencia; `not_sent` libera cuota, `consumed` la conserva y requiere reintento
  explícito. Un recibo válido siempre se aplica antes de considerar otra llamada.
- Decisión D (2026-09-09): el corredor llega hasta guion promovido y cortes y deja
  un bloqueo operativo `PRODUCTION_PENDING_E`. No adelanta las revisiones de
  entregables de E ni declara `READY_FOR_EDIT` para una producción incompleta.
  ElevenLabs manual queda sujeto a la política común y conserva por ahora la
  autorización de lote existente; E automatizará esa coordinación.

- Decisión C (2026-09-09): separar autorización editorial de consumo. La política
  editorial v2 admite evidencia multiproveedor y enmiendas; verifica perfiles,
  modelos, hashes, ciclo, ronda y recuperación. La compuerta comercial real sigue
  cerrada hasta D. Las fixtures la sustituyen solo con proveedores locales.
- Decisión C (2026-09-09): preservar serialización v1 para promociones simuladas
  históricas. Las enmiendas usan v2 y registran el Writer original; el usuario no
  suplanta su tarea ni genera una aprobación editorial. Se conserva el diagnóstico
  de la versión ancestral y se exige auditoría nueva de la versión humana.
- Decisión C (2026-09-09): los veredictos por ronda se restringen en JSON Schema y
  Pydantic para ambos proveedores. La cobertura factual determinista comprueba
  extractos, números y procedencia; no pretende sustituir el juicio del auditor
  sobre afirmaciones no numéricas.

- Decisión B (2026-09-08): usar `generateContent` v1beta del SDK oficial
  `google-genai 2.22.0`, fijado en uv.lock y con mínimo probado `>=2.22,<3`.
  Interactions no es requisito de esta integración. Se verificaron el esquema
  enviado, herramientas y metadatos mediante transporte httpx interceptado.
  El timeout del SDK está en milisegundos y `attempts=1` desactiva sus reintentos.
- Decisión B (2026-09-08): `--ejecutor configurado` fija el perfil antes de la
  primera llamada; mantiene al proveedor efectivo en cada solicitud/tarea.
  Los comandos OpenAI heredados conservan su compatibilidad sin migrar archivos.
  Gemini exige un perfil fijado. El perfil comercial exige autor OpenAI y jueces
  Gemini, pero la ejecución comercial real permanece cerrada hasta C–D.
- Decisión B (2026-09-08): los cambios de perfil requieren una revisión versionada
  explícita con autor/motivo. Se conserva historia y contador de rondas. Una
  revisión editorial agotada, una promoción comercial vigente o cambios de
  configuración de recursos físicos ya producidos vuelven a Research para crear
  una versión de guion nueva sin sobrescribir archivos. Los roles futuros no
  invalidan salidas; cambios de empaque conservan audio y abren metadatos.
- Decisión B (2026-09-08): las URLs de procedencia provienen de metadatos del
  candidato aceptado y se limitan al brief. Una cita requiere grounding support;
  falla de recuperación prevalece sobre cita. Más de 20 URLs bloquean sin
  consumir. No se guardan cuerpos de error ni respuestas remotas completas.

- Decisión: Hito A habilita el modo comercial en simulación; la ejecución comercial
  real se rechaza antes de llamar a proveedores hasta integrar independencia y
  consumo en B–D. La promoción usa la política editorial versionada
  `editorial-commercial-v1`, distinta del permiso económico futuro. Fecha: 2026-09-08.

- Decisión: conservar dos modos, `supervisado` y `comercial_automatico`.
  Razón: el Hito 9 ya funciona y debe seguir disponible; los proyectos antiguos
  que no tengan el campo se interpretarán como `supervisado` sin reescribirlos.
  Fecha: 2026-09-08.
- Decisión: el modo comercial tendrá un solo checkpoint editorial humano, el
  Research Brief. Si `REPLANTEAR` produce un brief nuevo, ese nuevo brief también
  requiere aprobación porque cambia la historia autorizada. Fecha: 2026-09-08.
- Decisión: no fabricar una aprobación humana del guion. Se introducirá un
  registro de promoción automática ligado a los hashes del brief, guion,
  diagnóstico aprobatorio, mapa de afirmaciones e instrucciones. Fecha:
  2026-09-08.
- Decisión: OpenAI será autor y Gemini será juez de texto en la configuración
  comercial inicial. Validator no conocerá la identidad ni el modelo del Writer,
  diagnosticará sin reescribir y entregará como máximo cinco fallas. Fecha:
  2026-09-08.
- Decisión: Claim Auditor también usará Gemini, con las URLs exactas del brief,
  contexto de URL y búsqueda cuando estén disponibles. El código validará que las
  URLs, extractos, cifras y cobertura coincidan; grounding no sustituye estas
  barreras. Fecha: 2026-09-08.
- Decisión: modelos y proveedores se seleccionarán en `.env_modelos`; ninguna
  cadena de modelo quedará fijada en Python. `.env` contendrá `GEMINI_API_KEY` y
  las demás credenciales sin registrarlas ni mostrarlas. Fecha: 2026-09-08.
- Decisión: usar el SDK oficial `google-genai`, salida estructurada y contratos
  Pydantic. Se conservará solo diagnóstico seguro, metadatos de procedencia y uso
  necesarios; nunca cuerpos de error, prompts o claves. Fecha: 2026-09-08.
- Decisión: no habrá reintento ciego cuando el resultado externo sea incierto.
  El proyecto se bloqueará con una razón recuperable para evitar gasto o archivos
  duplicados. Los rechazos editoriales sí se enrutan automáticamente. Fecha:
  2026-09-08.
- Decisión: la autorización de consumo será una política operativa única por
  proyecto, no un checkpoint editorial repetido. Al excederla, el corredor se
  detendrá antes de consumir. Fecha: 2026-09-08.
- Decisión: Gemini Flow, los videos del conductor, las pistas musicales, iMovie y
  YouTube quedan fuera de la automatización comercial. Los textos del conductor
  y la guía musical sí pueden producirse; la ausencia de MP4 o pistas se declara
  como trabajo humano no bloqueante. Fecha: 2026-09-08.

## Outcomes & Retrospective

Corrección operativa 2026-09-22: el corredor comercial ahora comparte la misma
compuerta de obsolescencia de instrucciones que el motor general. Esto permite
replantear automáticamente recursos que una fuente HTML no puede materializar como
evidencia visual, conservando la fuente para sustentar una placa determinística.
Los rechazos visuales que requieren cambiar la receta vuelven a su autor. La
producción real quedó pausada de forma íntegra antes de otra llamada. El linaje
causal nuevo elimina el `REVISION_LIMIT` compartido sin ampliar la política:
`plan_visual_v005` se revisó y aprobó bajo `visual_producer:image:visual_003`.
La placa causante se renderizó en `/tmp` con el plan v5: cifra dominante, una sola
capa explicativa y URL legible, sin llamadas externas.

Cierre Hito H 2026-09-15: las correcciones manuales del piloto quedaron
convertidas en comportamiento de origen. Las placas miden y centran el bloque
completo; las barras reservan la unidad para una sola insignia; la evidencia
selecciona contexto alrededor de las cifras, conserva proporción y añade la URL
exacta en un pie legible. Production Reviewer ahora entrega controles separados
de contexto, procedencia y balance, y el coordinador no acepta una aprobación que
omita esas señales. Se inspeccionaron renders temporales contra los PDF reales de
ENIF y OCDE sin cambiar el proyecto. Resultado final: 462 pruebas en 182.64 s,
Ruff y `git diff --check` correctos.

Cierre 2026-09-13: el proyecto real `prueba_proyecto_02` recorrió Investigación,
Editorial, Claim Auditor, 34 cortes, 34 audios, narración unida, 34 visuales,
contenidos humanos, guía musical, empaque, metadatos, miniatura, Control y
Production Packager. Terminó en `READY_FOR_EDIT`, revisión 1019, con una sola
aprobación humana correspondiente al Research Brief. `proyecto verificar` reportó
cero errores; los once artefactos pendientes corresponden exclusivamente a MP4
del conductor y pistas musicales humanas permitidas.

El consumo acumulado final fue: 38/100 unidades OpenAI, 101/150 Gemini,
8566/20000 caracteres ElevenLabs y 25/25 imágenes. Las unidades `consumed` sin
salida permanecen contabilizadas conservadoramente. Una miniatura rechazada por
layout se recompuso localmente desde su original inmutable y conservó el recibo
padre; no se repitió OpenAI Images. La suite final cerró con 461 pruebas en
193.53 segundos; Ruff, Doctor y `git diff --check` correctos. El objetivo A–G se
considera cumplido; edición en iMovie, selección musical, grabación del conductor
y publicación siguen bajo control humano por contrato.

Revisión 2026-09-11: soporte PDF/HTML estático y aporte manual terminado.
El HTML se conserva byte a byte y se deriva a texto sin navegador ni modelos;
los límites visuales/dinámicos quedan explícitos. El comando de aporte requiere
brief aprobado, ID, hash, autor y declaración de origen; reanudación reutiliza
el snapshot. Ninguna aprobación nueva se infiere. La invitación permite resolver
la dependencia, pero no omitir evidencia para aprobar. Se validaron 431 pruebas
en la suite y el grupo de 18 transporte/aporte; Ruff y diff correctos. El smoke
remoto sigue pendiente y los resultados locales no garantizan acceso a Adobe/SEC.

Revisión documental 2026-09-10: ruta local implementada y validada sin red:
HTTPS/PDF acotado, publicación atómica por proyecto, Markdown y PNG, reutilización
de originales en visuales y evidencia ligada al consumo/promoción/entrega. Los
manifiestos históricos conservan compatibilidad. La selección de páginas visuales
es conservadora; no constituye OCR ni detección semántica perfecta de tablas.
El resultado real con Adobe permanece por comprobar con una llamada autorizada.

Revisión 2026-09-10 (preparación G): ajuste local de consulta explícita terminado
y validado con 23 pruebas. Recuperación real del PDF y piloto completo pendientes;
no hay evidencia suficiente para declarar resuelta la auditoría real.

F implementa compuertas comerciales de autoría/perfil, revisiones, consumo,
audio técnico/unión y originales visuales. Las CLI manuales y el corredor comparten
Control; no hay una ruta comercial que entregue recursos todavía pendientes.
El inventario incluye solo fuentes y diagnósticos enlazados a la producción actual.
La compatibilidad supervisada se conserva. Guía BYOK y privacidad:
`arquitectura/entrega_comercial.md`. Cierre final: 378 pruebas aprobadas en 192.34
segundos, Ruff/Doctor correctos y diff sin errores. Siete pruebas nuevas de F
comprueban recursos/revisiones retirados, veredictos obsoletos, paquete alterado e
inventario actual. Los escenarios existentes ahora cubren entrega íntegra y
archivo de una versión previa tras revisar el perfil. No se consumieron APIs ni
se modificaron credenciales o proyectos históricos; el piloto comercial real
permanece pendiente de G.

E implementa producción y revisiones sin ampliar checkpoints: el único control
editorial humano comercial continúa siendo cada Research Brief. Pruebas nuevas
cubren corrección al autor, límite de rechazos, presupuesto binario, recuperación
sin llamada repetida, audio técnico, originales, fuentes y HTTP multimodal.
La suite general cerró con 370 pruebas; la última regresión de audio, incorporada
después de su recolección, pasó en un grupo dirigido de ocho pruebas. También
pasaron 25 pruebas dirigidas de perfiles, promoción, procedencia y audio después
de corregir la compatibilidad de perfiles descendientes. No se consumieron APIs
reales; F–G siguen pendientes. Guía: `arquitectura/produccion_automatica.md`.

Hito A entregado: `proyecto crear --modo comercial_automatico` crea un proyecto
que, en simulación, pasa de brief aprobado a producción tras Validator y Claim
Auditor aprobatorios. Registra una promoción con autoridad `commercial_policy`,
política editorial `editorial-commercial-v1`, evidencia inmutable y TXT final,
sin fabricar una aprobación humana del guion. Audio, Visual, contenidos y Control
consumen esta autorización. El inventario comercial incluye el registro.

23 pruebas nuevas cubren modo, CLI, manipulación de evidencia, tres rondas,
replanteamiento, rechazo factual, invalidación, recuperación, entrega repetible y
compatibilidad heredada. Suite completa: 267 aprobadas. No se añadieron
dependencias ni se modificaron `.env`, `.env_modelos`, `uv.lock` o `requirements.txt`.
Todos los archivos nuevos de código y pruebas tienen como máximo 126 líneas.

El piloto real histórico se leyó sin reescribir manifiesto ni inventario. Conserva
una diferencia externa en un TXT documentada arriba; no se declara su integridad
total aprobada. El Hito A sí pasa los escenarios de regresión supervisados.

Hito B incorpora Gemini y enrutamiento multiproveedor. La política de
consumo y el corredor comercial integral todavía no están implementados. El plan
completo solo termina cuando un piloto real llegue a `READY_FOR_EDIT`; demostrar
un bloqueo recuperable es una prueba necesaria, pero no sustituye ese resultado.

Implementación B: `provider_config.py`, `agents/factory.py`, `agents/router.py`,
`agents/gemini_executor.py`, `agents/gemini_sources.py`, `agents/reviewer_input.py`,
`domain/source_retrieval.py`, `domain/execution_profile.py`,
`storage/execution_profiles.py`, `orchestration/profile_revision.py` y
`execution_profile_cli.py`. Doctor comprueba configuración sin revelar valores.
Control incluye el perfil en los archivos comprobados. Los nuevos archivos de
código y pruebas tienen como máximo 131 líneas físicas. Se actualizaron ejemplos
y documentación; `.env` y `.env_modelos` locales no se editaron. No hubo llamadas
reales de generación ni cambios en proyectos de video históricos.

Cierre B: `uv run pytest -q` entrega `305 passed in 78.24s`; `uv run ruff check .`
entrega `All checks passed!`; Doctor verifica Python 3.11, .venv, FFmpeg,
repositorio y presencia de la configuración local OpenAI/ElevenLabs. La presencia
Gemini se prueba con configuración aislada; no se cambió el archivo local para
aparentar una conexión. `uv sync --locked --offline` pasó y `requirements.txt`
se regeneró desde uv.lock. El siguiente trabajo tras B fue la autonomía editorial;
el piloto real y la habilitación comercial siguen pendientes de los hitos fijados.

Hito C entregado (2026-09-09): contratos ciegos compartidos y veredictos por ronda,
cobertura numérica por ocurrencias, rechazo explícito por fuente inaccesible,
promoción v2 ligada al perfil real y cadena de enmiendas con reauditoría. Los
rechazos recorren Writer o Research sin cuarta pasada ni aprobación humana falsa.
El avance detecta modificaciones incluso en producción y devuelve correctamente
el checkpoint si un replanteamiento ocupa la décima acción.

24 pruebas nuevas cubren ciclos, rechazo factual, tercera ronda, enmiendas en
simulación y perfil real, alteraciones de procedencia, vista ciega de OpenAI y
esquema enviado a Gemini, además de números repetidos o parcialmente coincidentes.
`uv run pytest -q`: `329 passed in 87.40s`. `uv run ruff check .`: correcto.
`uv run produccion doctor`: comprobaciones locales correctas, conexiones remotas
no verificadas. Matplotlib creó su caché temporal por restricciones del entorno;
no fue necesario modificar configuración del usuario. `git diff --check`: limpio.
Los archivos nuevos de código y pruebas de A–C tienen como máximo 137 líneas.

No se consumieron APIs ni se modificaron proyectos históricos o credenciales.
Al cierre de C, la autorización económica permanecía bloqueada; solo fixtures con
proveedores locales sustituyen esa compuerta para comprobar promociones de perfil
real. El siguiente hito es D, política de consumo y corredor reanudable; C no
demuestra compatibilidad remota ni sustituye el piloto real de G.

Hito D entregado (2026-09-09): políticas versionadas con autor y aceptación de
condiciones, límites acumulados, reservas previas a OpenAI/Gemini/ElevenLabs,
recibos recuperables, resolución de incertidumbre y corredor con estado operativo
persistente. `consumo registrar/estado/resolver` y `flujo automatico/estado` están
disponibles. La ejecución comercial real queda habilitada por proyecto únicamente
con perfil y política válidos; esta entrega no consumió APIs.

21 pruebas nuevas cubren límites por proveedor y caracteres, ampliación de cuota,
rechazo de rebobinado, respuestas recibidas antes de una caída, recuperación de
journal, reserva incierta, fuente inaccesible, falta de configuración, entrada
manual sin recibo, integridad alterada, modo de ejecución y CLI en procesos nuevos
con red prohibida. Las fixtures de C ahora registran política sin sustituir la
compuerta económica. Suite completa: `350 passed in 107.77s`; Ruff y Doctor
correctos, `git diff --check` limpio. Los archivos nuevos de A–D tienen como máximo
137 líneas físicas. No se añadieron dependencias en D.

Quedan E (producción y revisión automática), F (control comercial completo) y G
(piloto real). La documentación de instalación y operaciones precisa el alcance
de D y la distinción entre cuotas discretas y cobros externos. El estado
`PRODUCTION_PENDING_E` es el límite actual del corredor, no el cierre del plan.

## Context and Orientation

`AGENTS.md` es el contrato de roles y checkpoints. El orden canónico está en
`arquitectura/flujo_produccion.md`; la persistencia está en
`arquitectura/estructura_proyecto.md`. El plan anterior,
`.agent/execplans/motor_produccion.md`, documenta los Hitos 1–9 y no debe
reescribirse para aparentar que la automatización comercial ya existía.

`src/produccion/domain/models.py` define `ProjectState`. El proyecto guarda
versiones, hashes, tareas, aprobaciones y punteros activos en `project.json`.
`src/produccion/storage/project_store.py` comprueba las transiciones y realiza
escrituras atómicas. Una revisión representa una transición persistida, no una
llamada de modelo.

`src/produccion/orchestration/engine.py`, clase `WorkflowEngine`, prepara una
solicitud, ejecuta un especialista, valida su salida y registra el resultado.
`src/produccion/orchestration/departments.py`, clase `EditorialCoordinator`,
aplica las tres rondas Writer → Validator. `src/produccion/orchestration/claims.py`,
clase `ClaimAuditCoordinator`, comprueba el mapa factual. Actualmente el camino
aprobatorio termina en `AWAITING_SCRIPT_APPROVAL` y `record_approval()` mueve el
proyecto a `PRODUCTION`.

`src/produccion/agents/openai_executor.py` implementa el ejecutor OpenAI. Usa
salidas tipadas, desactiva reintentos y no entrega autoridad de estado al modelo.
`src/produccion/config.py` separa `.env` y `.env_modelos` y resuelve parejas
neutrales por rol con fallback a campos OpenAI heredados. `AgentRequest` y
`AgentResult` conservan proveedor y modelo; esas identidades forman parte de la
trazabilidad de cada tarea.

Un “checkpoint” es una decisión editorial humana sobre contenido. Una “política
de consumo” es el permiso y límite operativo para usar servicios pagados. Una
“promoción automática” es la autorización técnica para producir un guion que ya
superó revisiones independientes; no se registra como si el usuario lo hubiera
aprobado. Un “bloqueo real” es un estado recuperable causado por credenciales,
política, resultado externo incierto, fuente inaccesible, agotamiento de rondas o
violación contractual; no incluye una preferencia estética rutinaria.

## Plan of Work

### Hito H — Calidad visual de origen

Convertir las correcciones manuales observadas en invariantes del renderer local.
En `production_render.py`, medir título y cuerpo antes de dibujar y centrar el
bloque editorial dentro del área útil. En `recipe_render.py` y
`visual_render.py`, separar la unidad de cualquier kicker o destacado para que no
aparezca repetida. En la ruta documental, componer el recorte dentro de un lienzo
16:9 con una franja de procedencia legible y ampliar el contexto alrededor de la
banda localizada sin deformar ni recrear el documento.

Agregar pruebas de aceptación que midan caja ocupada, margen vertical, ausencia
de elementos en el kicker de barras y presencia del origen en el pie. Mantener
intactos los originales, hashes y restricciones `source_only`; ejecutar primero
las regresiones visuales dirigidas y después Ruff y la suite completa.

### Ampliación documental del 2026-09-11

Extender SourceFetcher con modo documental HTTPS que acepta únicamente PDF y
HTML, manteniendo IP fijada, TLS, límites y bloqueo de redirecciones. Añadir
extractor HTML determinista acotado de biblioteca estándar. Versionar metadatos
del procesador conservando snapshots PDF heredados. Reutilizar registro de
artefactos para un comando de aporte PDF que exige brief/hash vigentes, ruta
contenida en aportes y declaración explícita de origen. Serializarlo con el lock
de ejecución y no reemplazar snapshots existentes. Mostrar URLs y comando de
recuperación sin reservar Gemini. Comprobar texto/tablas/ausencia de JavaScript,
MIME, hashes, procedencia, rechazo sin aprobación, reanudación e integridad.
Validar desde el repositorio con `uv run pytest -q`, `uv run ruff check
src/produccion tests` y `git diff --check`. No usar el piloto real como fixture.
### Hito A — Modos y semántica de autorización

Agregar a `ProjectState` un modo inmutable de flujo. Los JSON heredados sin modo
cargarán como `supervisado`. La creación de proyectos aceptará el modo y lo
mostrará en estado e inventarios. Ningún comando existente cambiará de conducta
por omisión.

Crear un contrato de promoción automática separado de `ApprovalRecord`. Debe
identificar modo, política, brief, guion, diagnóstico, auditoría factual,
versiones, hashes, agentes y fecha. Una función neutral de autorización de entrada
aceptará aprobación humana del guion en modo supervisado o promoción válida en
modo comercial. El archivo final puede conservar la ruta histórica de guion
aprobado, pero su manifiesto debe declarar inequívocamente el tipo de autoridad.

Actualizar transiciones, invalidación y Control. En modo supervisado se conserva
`AWAITING_SCRIPT_APPROVAL`; en modo comercial, Claim Auditor aprobatorio produce
la promoción y avanza a `PRODUCTION`. `REESCRIBIR` vuelve al Writer y
`REPLANTEAR` vuelve a Research. Un brief nuevo siempre vuelve a
`AWAITING_BRIEF_APPROVAL`.

Pruebas del hito: carga de proyectos heredados, ambos modos, hashes incorrectos,
invalidez por cambio de guion, ausencia de aprobación humana falsa y regresión de
los comandos `aprobaciones brief` y `aprobaciones guion`.

### Hito B — Gemini y enrutamiento multiproveedor

Convertir la selección de LLM a una configuración neutral por rol. La forma
objetivo de `.env_modelos.example` será `PROVIDER_<AGENTE>` y `MODEL_<AGENTE>`;
la migración seguirá aceptando los nombres `OPENAI_MODEL_*` para proyectos y
operación supervisada existentes. Los roles comerciales mínimos fijarán por
configuración Writer a OpenAI y Validator/Claim Auditor a Gemini. Doctor debe
comprobar presencia sin imprimir valores.

Agregar `gemini_api_key` como secreto y un `GeminiExecutor` con la misma interfaz
`AgentExecutor`. Usará `google-genai`, instrucciones del registro, salida JSON
estructurada y el tipo Pydantic del contrato. Validator se ejecutará sin conocer
proveedor o modelo del Writer. Claim Auditor recibirá el brief, el guion y las
URLs exactas; habilitará contexto de URL y búsqueda y guardará una lista segura de
URLs realmente recuperadas o citadas. Si el proveedor devuelve estructura válida
pero las invariantes locales fallan, no se persistirá el resultado como aceptado.

Reemplazar la prohibición de ejecutores mezclados por un `execution_profile`
inmutable que contenga modo real/simulado, proveedor y modelo por rol, hashes de
instrucciones y configuración no secreta. Un proyecto real puede usar OpenAI,
Gemini, ElevenLabs y agentes locales; nunca puede incorporar después una salida
simulada. Cambiar el perfil requiere una revisión explícita y debe invalidar solo
los artefactos afectados.

Pruebas del hito: transporte interceptado, esquema inválido, timeout, diagnóstico
sin secretos, procedencia de URLs, modelo ausente, proveedor equivocado, perfil
alterado y ejecución real multiproveedor simulada sin red.

### Hito C — Autonomía editorial

Actualizar los contratos de Validator y Claim Auditor para la independencia de
proveedor. Validator recibe brief, guion, número de ronda y diagnóstico anterior,
pero no la identidad del Writer. Solo diagnostica. En rondas uno y dos puede
responder `APROBADO`, `REESCRIBIR` o `REPLANTEAR`; en la tercera,
`APROBADO`, `APROBADO CON OBSERVACIONES` o `REPLANTEAR`. Nunca existe una cuarta
ronda.

Después de un veredicto editorial aprobatorio, Gemini Claim Auditor hará un mapa
exhaustivo. Debe contrastar todas las afirmaciones materiales contra las fuentes
del brief, marcar fuente inaccesible y conservar evidencia de recuperación. El
código seguirá comprobando IDs consecutivos, extractos literales, URLs exactas y
cobertura de números. Si rechaza y quedan rondas, Writer recibe ambos diagnósticos;
en la tercera, el flujo vuelve a Research y un brief nuevo vuelve al usuario.

Si ambas revisiones aprueban, el motor crea atómicamente la promoción automática
y continúa sin `AWAITING_SCRIPT_APPROVAL`. Las pruebas deben demostrar que ni
Writer, Gemini ni el orquestador se autoatribuyen una aprobación humana y que una
edición posterior invalida promoción y derivados.

### Hito D — Política de consumo y corredor reanudable

Implementado. Contratos: `domain/consumption.py` y `domain/automation.py`.
Persistencia: `storage/consumption_documents.py`, `consumption_guards.py` y
`consumption_receipts.py`. Coordinación: `orchestration/consumption_policy.py`,
`consumption_budget.py`, `consumption_resolution.py`, `metered_execution.py`,
`audio_budget.py` y `automation.py`. Las dos CLI viven en `consumption_cli.py`
y `automation_cli.py`. Guía completa de comandos y JSON:
`arquitectura/consumo_automatico.md`.

Definir una política versionada por proyecto con proveedores permitidos y límites
de llamadas de OpenAI/Gemini, caracteres de ElevenLabs, imágenes y revisiones por
recurso. La política se registra una vez, con autor, fecha y hash. No contendrá
precios hardcodeados. Cada adaptador reservará consumo antes de llamar y cerrará
la reserva al recibir una respuesta cierta; una reserva incierta impedirá repetir
la llamada hasta resolverla.

Agregar un estado operativo separado de la etapa narrativa, con al menos
`idle`, `running`, `blocked` y `complete`, más código de bloqueo, acción, intento y
mensaje seguro. Credenciales ausentes, presupuesto agotado, fuente inaccesible y
resultado externo incierto deben detener el corredor conservando el primer
pendiente. Corregir la condición permite reanudar sin rehacer entregas vigentes.

Crear `produccion flujo automatico --ruta RUTA --ejecucion simulada|real`. El
comando ejecutará una acción persistente a la vez hasta checkpoint, bloqueo,
límite operativo o `READY_FOR_EDIT`. Al reabrirse continuará desde el manifiesto,
no desde memoria. El límite de acciones evita un proceso infinito, pero repetir el
comando debe seguir avanzando sin duplicar consumo.

Aceptación D observada: en un proyecto real con proveedores ficticios, Idea y
Research consumen una cuota conservadora de cuatro llamadas OpenAI; con límite
cuatro, Writer queda pendiente sin llamada. Al ampliar a cinco, el corredor
escribe, valida con Gemini, audita y prepara cortes con dos llamadas Gemini. Solo
existe aprobación humana del brief. Una respuesta ya recibida se aplica tras
reiniciar el proceso sin alterar esos contadores. La producción posterior queda
como `PRODUCTION_PENDING_E` hasta implementar E.

### Hito E — Producción y revisiones independientes

Implementado y validado localmente el 2026-09-10. Coordinación:
`orchestration/production_coordinator.py`, `production_audio.py`,
`automatic_assets.py` y `production_review.py`. Contratos y persistencia:
`domain/production_review.py`, `domain/render_recipe.py`,
`storage/production_reviews.py`, `storage/asset_responses.py`.
La documentación operativa describe límites y comandos en
`arquitectura/produccion_automatica.md`. La frontera comprobada es
`PRODUCTION_PENDING_F`, no `READY_FOR_EDIT`; los proveedores de pruebas no
constituyen evidencia del piloto real de G.

Automatizar Script Cutter, lote ElevenLabs y unión de audio bajo la política del
proyecto. Sustituir la escucha obligatoria por controles técnicos reproducibles:
existencia, decodificación, duración, correspondencia uno a uno, continuidad,
silencios anómalos y parámetros de audio. La voz y el modelo se eligen por
configuración. Un fallo técnico se regenera solo si el estado de la llamada es
cierto y la política permite otro intento.

Automatizar plan visual, prompts y recursos. Cada corte usará exactamente un
visual; cada visual podrá cubrir de uno a cuatro cortes consecutivos cuando la
idea continúe. Escenas narrativas se generan con el proveedor configurado;
visuales explicativos con datos se renderizan de forma determinística; evidencia
real se obtiene únicamente de su fuente y nunca se recrea con IA. URL, hash y
recorte quedan registrados. Gemini realizará una revisión multimodal independiente
de alineación, legibilidad y fidelidad. Después de tres rechazos materiales del
mismo recurso, el proyecto se bloqueará en lugar de aprobar por cansancio.

Todo texto publicable posterior al guion tendrá revisión Gemini separada de su
autor: plan/prompt visual, textos del conductor, guía musical, empaque y metadatos.
La revisión usará un contrato común de `APROBADO` o `CORREGIR`, máximo cinco
problemas, versión y hashes. El especialista original corrige; el revisor no
reescribe. Las invariantes determinísticas siguen decidiendo estructura,
longitud, cobertura, fuentes y nombres.

La miniatura física se generará y revisará automáticamente como pareja del título.
Gemini comprobará legibilidad móvil, cantidad de elementos, copy breve,
complementariedad y ausencia de afirmaciones engañosas. Los segmentos del
conductor se entregarán solamente como texto; no se llamará a Gemini Flow. La guía
musical se organizará por escenas, pero no generará ni descargará pistas. Los MP4
del conductor y la música seguirán como pendientes humanos no bloqueantes.

### Hito F — Control, entrega y operación comercial

Implementado: `orchestration/commercial_control.py`, `commercial_audio_checks.py`,
`commercial_asset_checks.py`, `commercial_review_checks.py` agregan comprobaciones
sin generar contenido. `automatic_delivery.py` conecta Control y Packager.
`storage/delivery_archive.py` conserva entregas previas íntegras;
`delivery_guide.py` distingue simulación y entregables humanos. El recorrido usa
la política existente y solo emite complete tras verificar el paquete físico.

Production Validator debe comprobar el perfil de ejecución, promoción del guion,
revisiones Gemini vigentes, mapa factual, procedencia de evidencia, audios,
visuales, miniatura y metadatos. Solo considerará artefactos enlazados por los
manifiestos activos. Production Packager seguirá sin corregir: publicará
`READY_FOR_EDIT` únicamente cuando no existan fallas bloqueantes.

La guía de entrega distinguirá entregables producidos, pendientes humanos no
bloqueantes y bloqueos. Documentar instalación con `uv sync --locked`, copia de
archivos `.example`, configuración BYOK, tratamiento de datos de proveedores,
política de consumo, reanudación y diagnóstico. No incluir `.env`, proyectos,
audios ni imágenes en el paquete del motor.

Actualizar `AGENTS.md`, `arquitectura/flujo_produccion.md`,
`arquitectura/estructura_proyecto.md`, `arquitectura/operacion.md`, `index.md` y
`README.md` únicamente cuando el comportamiento correspondiente exista y esté
probado. El diagrama deberá mostrar ambos modos sin presentar tareas humanas no
bloqueantes como checkpoints.

### Hito G — Piloto y compatibilidad final

Primero ejecutar un recorrido simulado totalmente aislado. Debe probar un rechazo
del Validator, corrección del Writer, aprobación, auditoría factual, producción y
entrega con una sola aprobación de brief. Reabrirlo en procesos distintos y
repetir Control/Delivery para demostrar estabilidad byte a byte.

Después ejecutar smoke tests reales mínimos de Gemini: Validator estructurado y
Claim Auditor con una URL pública controlada. No imprimir la clave ni cuerpos
remotos. Finalmente crear un proyecto piloto real en una ruta proporcionada por
el usuario, registrar una política de consumo acotada y detenerse en el brief. Una
vez aprobado, el corredor debe llegar a `READY_FOR_EDIT` o a un bloqueo real
explicable y reanudable. Ninguna salida de Gemini Flow será necesaria.

Repetir toda la suite y el recorrido supervisado. El proyecto histórico del Hito
9 no debe migrarse ni cambiar sus hashes. Comparar su estado antes y después con
la evidencia textual del cierre.

## Concrete Steps

Validación dirigida F desde la raíz del repositorio, sin consumo:

    uv run pytest -q tests/test_commercial_control.py tests/test_commercial_delivery.py tests/test_metered_production.py tests/test_automation_cli.py

Se esperan 14 pruebas: bloqueos por recursos/revisiones retirados, no eludir
Control con veredicto antiguo, paquete alterado conservado, versiones archivadas,
una sola aprobación del brief y reanudación desde procesos nuevos sin red.

Validación E, sin red ni consumo, desde la raíz del repositorio:

    uv run pytest -q tests/test_production_reviews.py tests/test_production_audio.py tests/test_production_transports.py tests/test_production_evidence.py tests/test_asset_budget.py tests/test_metered_production.py

Se esperan 21 pruebas nuevas de E. Incluyen recorrido en ambos modos de ejecución
con proveedores ficticios, versiones/rechazos, recuperación de audio/imágenes,
HTTP interceptado, fuente exacta, receta literal y revisión explícita del perfil.
El test CLI heredado de D ahora reabre procesos hasta `PRODUCTION_PENDING_F`.

Validación específica B, desde la raíz del repositorio y sin consumir APIs:

    uv run pytest -q tests/test_provider_config.py tests/test_gemini_executor.py tests/test_gemini_sources.py tests/test_execution_profiles.py tests/test_profile_revision.py tests/test_provider_router.py tests/test_profile_operations.py

Se esperan 38 pruebas. Incluyen SDK HTTP interceptado, timeout y errores sin
reintentos, fuentes recuperadas/citadas/fallidas, independencia de metadatos de
autoría, compatibilidad por rol, reanudación del flujo multiproveedor, revisión
explícita CLI, recuperación de journal e invalidación conservando archivos.
Operación y comandos de perfiles: `arquitectura/enrutamiento_proveedores.md`.

Todos los comandos se ejecutan desde `/ruta/local/produccion3` y dentro
de `.venv`, preferentemente con `uv run`.

Validación implementada del Hito A (sin red ni consumo):

    uv run pytest -q tests/test_commercial_mode.py tests/test_promotion_guards.py tests/test_commercial_delivery.py tests/test_workflow_mode_compatibility.py

Resultado esperado: 23 pruebas aprobadas. La prueba
`test_commercial_authority_survives_cli_handoff` crea un proyecto aislado, usa
`aprobar brief`, `ejecutar` y `entrega preparar` en procesos nuevos con red
deshabilitada y verifica la promoción y el inventario. Los permisos de consumo y
los otros departamentos continúan con sus comandos existentes.

Creación actual del Hito A, con rutas y perfil elegidos por el usuario:

    uv run produccion proyecto crear --ruta RUTA_ABSOLUTA --titulo TITULO --perfil PERFIL_JSON --modo comercial_automatico

El proyecto creado conserva ese modo aunque se repita el comando. Antes de
Research se ejecuta Idea Producer con `agente ejecutar --id idea_producer`, como
en el flujo existente. Aprobado el brief, `uv run produccion ejecutar --ruta RUTA`
usa simulación por defecto y termina en `PRODUCTION` con cortes preparados.
`--ejecutor openai` en un proyecto comercial falla antes de consumir servicios.

Preparación y validación general:

    uv sync --locked
    uv run ruff check .
    uv run pytest -q
    uv run produccion doctor

Durante cada hito se ejecutarán primero sus pruebas dirigidas, por ejemplo:

    uv run pytest -q tests/test_commercial_mode.py
    uv run pytest -q tests/test_gemini_executor.py
    uv run pytest -q tests/test_autonomous_editorial.py
    uv run pytest -q tests/test_consumption_policy.py
    uv run pytest -q tests/test_autonomous_runner.py

Los nombres anteriores son interfaces previstas; cada archivo nuevo debe quedar
por debajo de 150 líneas físicas. Si una prueba necesita más alcance, se separa
por responsabilidad y no por fragmentación artificial.

Demostración objetivo, después de implementar la CLI:

    uv run produccion proyecto crear --ruta /private/tmp/iksa-comercial-demo/video \
      --titulo "Demostración comercial" --perfil /private/tmp/iksa-comercial-demo/canal.json \
      --modo comercial_automatico
    uv run produccion flujo automatico \
      --ruta /private/tmp/iksa-comercial-demo/video --ejecucion simulada
    uv run produccion aprobar brief --ruta /private/tmp/iksa-comercial-demo/video \
      --version VERSION --sha256 SHA --por usuario --confirmar
    uv run produccion flujo automatico \
      --ruta /private/tmp/iksa-comercial-demo/video --ejecucion simulada
    uv run produccion proyecto verificar --ruta /private/tmp/iksa-comercial-demo/video

La primera ejecución debe detenerse en `AWAITING_BRIEF_APPROVAL`; la segunda debe
terminar en `READY_FOR_EDIT`. No debe existir una invocación de
`aprobaciones guion` en esta demostración.

## Validation and Acceptance

El plan se acepta cuando se observa todo lo siguiente:

1. Un proyecto heredado sin modo abre como `supervisado` y conserva exactamente
   el flujo del Hito 9, incluidos sus dos checkpoints.
2. Un proyecto comercial se detiene en cada versión nueva del Research Brief y
   no avanza sin su aprobación humana ligada a versión y hash.
3. OpenAI produce el guion y Gemini, sin identidad del autor, emite diagnósticos
   conformes. Un rechazo vuelve al especialista correcto y jamás hay cuarta ronda.
4. Gemini Claim Auditor recupera o cita fuentes; el código rechaza URLs ajenas,
   cifras sin mapa, extractos no literales y afirmaciones sin respaldo.
5. Validator y Claim Auditor aprobatorios crean una promoción técnica, no una
   aprobación humana, y avanzan directamente a producción en modo comercial.
6. Todos los modelos provienen de `.env_modelos`; un modelo ausente bloquea antes
   de llamar al proveedor. Ninguna clave aparece en salida, manifiestos o logs.
7. La política impide consumo no autorizado y duplicado. Una respuesta externa
   incierta bloquea; reanudar no repite una llamada ya recibida.
8. Cada texto publicado tiene revisión Gemini independiente y cada salida mantiene
   su contrato determinístico. Ningún agente aprueba su propia salida.
9. La evidencia real procede de la URL registrada y nunca del generador de
   imágenes. Una imagen falsa o un recorte infiel bloquean Control.
10. Todos los cortes tienen texto, audio y exactamente un visual; cada visual
    cubre como máximo cuatro cortes consecutivos. La narración unida corresponde
    únicamente al manifiesto de audio vigente.
11. Los MP4 del conductor y las pistas musicales pueden permanecer pendientes sin
    bloquear; Gemini Flow no aparece como dependencia del producto.
12. `READY_FOR_EDIT` contiene solo versiones vigentes y verificadas, inventario e
    instrucciones de iMovie. Repetir el empaquetado no cambia bytes ni consume.
13. Ruff, Doctor y la suite completa pasan. Las nuevas pruebas y archivos de
    código respetan el límite de 150 líneas.
14. Un piloto real completa el recorrido con una sola aprobación del brief. En
    pruebas aparte, un bloqueo genuino impide avanzar y su resolución permite
    reanudar; esas pruebas no sustituyen el piloto completo.

## Idempotence and Recovery

Cada acción calculará una clave de trabajo con proyecto, revisión de entrada,
rol, contrato, instrucciones, proveedor, modelo y hashes de artefactos. Si existe
un resultado válido para esa clave, se reutiliza. La escritura de resultado,
manifiesto y transición se publica atómicamente bajo el bloqueo del proyecto.

Las reservas de consumo se guardan antes de una llamada externa. `received`
permite publicar o recuperar; `failed_before_result` permite un nuevo intento
dentro de la política; `unknown_external_result` bloquea hasta una resolución
operativa explícita. Nunca se borra una versión anterior para reintentar.

Una revisión rechazada crea otra versión y conserva diagnóstico, recibo y
consumo. Cambiar brief o guion invalida únicamente derivados, punteros y
promociones dependientes; no elimina archivos históricos. Corregir `.env`, ampliar
una política o aportar una fuente accesible permite repetir `flujo automatico` y
reanudar desde el primer pendiente.

El corredor nunca usa memoria de proceso como fuente de verdad. Puede detenerse
después de cualquier acción y abrirse en otro proceso. Production Packager usa un
directorio temporal dentro del proyecto y renombre atómico; una interrupción no
deja un `READY_FOR_EDIT` parcialmente vigente.

## Artifacts and Notes

Evidencia del Hito A:

    uv run pytest -q: 267 passed in 76.18s
    uv run ruff check .: All checks passed!
    uv run produccion doctor: comprobaciones locales correctas

Hashes del piloto antes y después de la inspección:

    project.json: 06ea24d48359805d7e6641d895d662534c356e8eade065095663272ff58b81a1
    READY_FOR_EDIT/inventario.json: 616cf2c1271258a4e051ea505863af9bcdaf9b48375d3c3d4ac5a0092d6b9f64

Implementación nueva: `domain/workflow_mode.py` y `domain/promotion.py` bajo
`src/produccion/`; `orchestration/promotion.py` prepara la transacción;
`storage/authorization.py` resuelve permisos; `storage/promotion_checks.py`
comprueba la evidencia; `storage/workflow_guards.py` protege persistencia.

Línea base verificada antes del plan:

    594ac24 (HEAD de main, tag hito-9-funcional)
    244 passed in 70.64s
    Ruff: All checks passed!
    Doctor: Python, .venv, FFmpeg, estructura, OpenAI y ElevenLabs presentes

El repositorio privado remoto es `origin` y la implementación vive en
`feat/automatizacion-comercial`. Los proyectos reales, `.venv`, `.env`,
`.env_modelos`, audios e imágenes están excluidos de Git.

## Interfaces and Dependencies

Al terminar deben existir interfaces equivalentes a las siguientes; los nombres
pueden ajustarse durante la implementación si el contrato observable se conserva.

`WorkflowMode` tendrá `supervisado` y `comercial_automatico`. `ProjectState`
guardará el modo, un `execution_profile_id`, una promoción activa, política de
consumo activa y estado de bloqueo. Los JSON heredados no requerirán migración
manual.

`AutomaticPromotion` implementada contiene `promotion_id`, `project_id`, modo,
autoridad, política editorial, ciclo, ronda, ejecución y fecha. Sus campos
`brief`, `script`, `diagnosis` y `claim_audit` son `PromotionInput` con ID,
versión, SHA-256, agente, hash de instrucciones, ejecutor y modelo. Conserva además
ID y hash del TXT de producción. `promote_script(state, files)` prepara todo en
la transacción de Claim Auditor; `validate_promotion(state, files=None)` comprueba
la cadena tanto antes de persistir como al consumirla. A admite únicamente
`execution="simulated"` en A. Desde C, v2 admite perfiles reales y enmiendas;
desde D, ejecutar proveedores comerciales exige política económica y recibo.

`ExecutionProfile` mapeará cada rol real a `provider`, `model` y hash de
instrucciones, sin secretos. `AgentExecutor` conservará `model_for()` y `run()`;
un router elegirá `OpenAIExecutor`, `GeminiExecutor` o especialista local por
rol. `AgentResult.executor` será el proveedor efectivo.

`GeminiExecutor` aceptará `AgentRequest` y devolverá `AgentResult`. Usará
`google-genai`, timeout explícito, cero reintentos ciegos, salida estructurada y
Pydantic. Para Claim Auditor devolverá además metadatos normalizados de URLs
consultadas/citadas y estado de recuperación, nunca texto remoto sin filtrar.

`ConsumptionPolicy` implementada contiene proyecto, versión, ID/hash anterior,
límites, autor, fecha y motivo. `ConsumptionLedger` conserva intentos con clave
de trabajo y recurso, proveedor, cantidad reservada, política por ID/hash,
estado y recibo o resolución. Sus instantáneas se publican con el journal del
proyecto. El cargo recibido conserva la cuota reservada y es conservador.
La política no contiene claves ni precios fijos.

`AutomationBlock` tendrá `code`, `agent_id`, `work_key`, `attempt_id`,
`safe_message`, `recoverable` y fecha. Resolverlo nunca implica aprobar contenido.

`TextReview` tendrá `verdict` (`APROBADO` o `CORREGIR`), máximo cinco problemas,
IDs y hashes de entradas. `VisualReview` añadirá alineación, legibilidad,
fidelidad y evidencia sintética. Ambos serán producidos por un rol distinto del
autor del recurso.

Dependencia nueva prevista:

    google-genai>=VERSIÓN_COMPATIBLE,<SIGUIENTE_MAYOR

La versión exacta se resolverá con `uv add` al iniciar el Hito B, se fijará en
`uv.lock` y se validará contra Python 3.11. `pyproject.toml` y `uv.lock` seguirán
siendo fuentes canónicas; `requirements.txt` se regenerará al final mediante
`uv export`, nunca se editará a mano.

## Revision Notes

- 2026-10-03 — `negocio_formula_magica` cerró Producción en modo supervisado con
  el plan visual v7: 46/46 cortes cubiertos, 10 escenas narrativas, 36
  explicativos determinísticos y ninguna captura de prosa usada como visual.
  Todos los PNG quedaron ligados a recibo, hash, fuente cuando corresponde y
  revisión explícita del Coordinador Visual. Se corrigió además la regresión que
  enviaba un proyecto a `RESEARCH` cuando el manifiesto visual solo contenía
  pendientes. Empaque y metadatos v2, miniatura v2 y Control quedaron vigentes;
  la entrega publicó 503 archivos en `READY_FOR_EDIT` con 12 pendientes humanos
  no bloqueantes. Verificación del proyecto: cero errores.

- 2026-10-03 — Se completó la recuperación documental genérica PDF/HTML con
  detección anti-bot, reemplazo manual versionado, selección del snapshot vigente,
  límite agregado de 14 MB y literalidad estable ante saltos de párrafo. El piloto
  real incorporó F1 y F11, aprobó Claim Auditor y recibió aprobación humana del
  guion. En Producción quedaron listos cortes y planes de Audio, Visual, Conductor,
  Música y YouTube. El lote ElevenLabs autorizado produjo 46 cortes y una unión
  de 13:03.996 sin recodificar; siguen pendientes los recursos visuales y aportes
  humanos admitidos por el modo supervisado.

- 2026-10-03 — Se documentó la recuperación de PDFs extensos observada en
  `negocio_formula_magica`: selección visual precisa, reducción adaptativa solo
  para snapshots, límite de 10 MB intacto y originales preservados. Cuatro fuentes
  reales quedaron resueltas; F11 espera aporte humano por 403.

- 2026-09-22 — El perfil `Canal principal` avanzó a v2 con una identidad de
  miniaturas tomada de tres referencias del usuario: composición cinematográfica,
  contraste oscuro, sujetos recortados, texto condensado dominante y acentos
  blancos/rojos o amarillos. Packaging debe trasladar esas reglas a su
  especificación y el prompt local de fondo recibe las reglas del perfil sin
  enviar el copy al generador. Se produjo una candidata v2 no destructiva para
  `finanzas_amor_hijos`; el paquete aprobado anterior conserva su integridad.

- 2026-09-22 — El proyecto `finanzas_amor_hijos` alcanzó `READY_FOR_EDIT` con
  38/38 visuales producidos y verificados. Se corrigió la unidad suelta del
  renderer de barras mediante `declarative-bars-v3`, invalidación selectiva y
  una prueba visual. Los HTTP 4xx de imágenes ahora se resuelven como solicitudes
  rechazadas sin consumir cuota interna. La miniatura dejó de enviar el copy al
  generador, eliminó una instrucción fija de cartera, distingue fallas de fondo
  de ajustes locales y compone el término destacado en amarillo. Validación
  dirigida: 45 pruebas para recuperación visual y 27 para miniatura/transporte.

- 2026-09-22 — La producción real del proyecto `finanzas_amor_hijos` avanzó con
  el plan visual v5 aprobado hasta 8 de 38 recursos verificados. La solicitud de
  `visual_009` quedó con resultado externo incierto y sin respuesta binaria;
  no se repitió. Se añadió al bloqueo el UUID del intento y una clasificación
  técnica segura del error para que las futuras reconciliaciones no pierdan esa
  evidencia. Validación dirigida: 42 pruebas; integridad del proyecto correcta.

- 2026-09-22 — Se documentó la recuperación de planes con evidencia HTML, la
  compuerta comercial para regenerarlos tras un cambio de instrucciones y el
  retorno de correcciones de escenas/placas a su autor. Se endureció además el
  renderer de tarjetas contra duplicación y jerarquía insuficiente. Validación
  dirigida: 19 pruebas; producción real pausada por el límite vigente.

- 2026-09-23 — El contrato v3 de Contenido Humano limita intro y outro a 11
  segundos por compatibilidad con Google Flow. Se actualizaron instrucciones,
  arquitectura, simulación y pruebas; las intervenciones intermedias conservan
  5–20 segundos.

- 2026-09-22 — Se separó la contabilidad de correcciones del plan por recurso
  causal usando la procedencia ya persistida. Validación dirigida: 37 pruebas y
  Ruff; el plan v5 dejó de requerir ampliar la política. Una llamada Gemini
  autorizada lo aprobó después; integridad del proyecto correcta.

- 2026-09-15 — Hito H cerrado: renderers visuales v2/v5, composición adaptable,
  fuente documental visible y contrato de revisión ampliado. Validación final:
  462 pruebas, Ruff y diff correctos; cero llamadas externas.

- 2026-09-15 — Se abrió Hito H para convertir los defectos visuales detectados en
  el piloto en invariantes reproducibles del renderer y de sus pruebas, sin
  modificar el proyecto real ni consumir servicios externos.

- 2026-09-13 — Cierre del Hito G: piloto comercial real entregado en
  `READY_FOR_EDIT` con una aprobación humana, 461 pruebas, Ruff, Doctor, diff e
  integridad correctos. Política canónica y v6 del piloto: OpenAI 100, Gemini 150,
  ElevenLabs 20000 e imágenes 25.

- 2026-09-13 — Miniaturas rechazadas por composición pueden reutilizar el original
  ya recibido y pagado: franja de copy y silueta institucional se componen
  localmente, el recibo padre permanece verificable y Gemini debe revisar el PNG
  nuevo. Validación dirigida: 23 pruebas; piloto recompuesto sin consumo externo.

- 2026-09-13 — Se separó el límite de versiones por hash de instrucciones para
  recuperar contratos corregidos sin mezclar su historial económico.

- 2026-09-13 — Se documentó y corrigió la incompatibilidad de actos observada en
  el piloto real. Plan v004 aprobado tras revisión de perfil; 444 pruebas, Ruff,
  Doctor, integridad del proyecto y diff aprobados. La producción de recursos
  visuales queda como siguiente acción real.

- 2026-09-12 — Política comercial predeterminada conectada a creación y corredor
  real, con validación de esquema, registro idempotente y regresión supervisada.

- 2026-09-12 — Política completa del piloto aprobada y documentada: 20 llamadas
  OpenAI, 100 Gemini, 20000 caracteres ElevenLabs, 25 imágenes, tres intentos y
  tres revisiones por recurso. La aceptación no inició consumo externo.

- 2026-09-12 — Se documentó el límite aprobado de 20000 caracteres de
  ElevenLabs para el piloto real; posteriormente quedó integrado en la política
  completa aprobada. No hubo consumo externo.

- 2026-09-11 — Ampliación HTML y aporte PDF: alcance, interfaces, límites,
  procedencia declarada y verificación local completos; piloto/red sin cambios.

- 2026-09-10 — F autorizado e implementado: compuerta comercial completa,
  entrega automática, conservación de versiones anteriores, documentación BYOK
  y pendientes humanos acotados. Validación final 378 pruebas en 192.34 segundos;
  14 dirigidas previas. Ruff, Doctor, CLI help y `git diff --check` correctos.
  Sin consumo externo ni cambios de credenciales o proyectos históricos.

- 2026-09-10 — E implementado y validado: producción, revisión Gemini,
  audio técnico, recetas determinísticas, originales recuperables y límites
  documentales explícitos. Frontera de entrega `PRODUCTION_PENDING_F`.
  Suite general 370/370; audio dirigido 8/8, incluida una nueva regresión posterior
  a la recolección general. Ruff, Doctor e integridad del diff correctos.

- 2026-09-09 — Hito D implementado y validado: política, reservas, recibos,
  reconciliación de ElevenLabs y corredor operativo. Se habilita ejecución
  comercial condicionada a política y perfil; el límite posterior a cortes queda
  explícito como trabajo de E. Cierre: 350 pruebas, Ruff y Doctor correctos,
  sin llamadas reales ni cambios de credenciales.

- 2026-09-09 — Hito C implementado y validado: independencia editorial, promoción
  v2, cobertura factual por ocurrencias y enmiendas reauditas. Se documentaron
  los hallazgos del límite de avance y del TXT modificado. Cierre: 329 pruebas,
  Ruff y Doctor correctos. D–G y las llamadas comerciales reales siguen pendientes.

- 2026-09-08 — Implementación B autorizada y realizada. Se precisó la interfaz
  generateContent, la versión probada del SDK, procedencia, perfiles y revisión;
  se conservó el bloqueo comercial real hasta C–D y la configuración local.
  Cierre: 305 pruebas, Ruff y Doctor correctos, sin llamadas reales de generación.

- 2026-09-08 — Hito A implementado y validado. Se registró aprobación del usuario,
  se corrigieron los comandos CLI del borrador, se precisó la promoción implementada
  y se documentó la diferencia externa del TXT histórico sin modificarlo.

- 2026-09-08 — Creación inicial. Define compatibilidad por modos, BYOK local,
  separación OpenAI/Gemini, promoción no humana, política de consumo,
  automatización posterior al brief y aceptación mediante piloto real.
