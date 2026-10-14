# Adquirir fuentes de forma escalonada y sin intervención manual rutinaria

Estado: **PLANIFICADO** — separado de `auditoria_escalabilidad_cero_toques.md`.

Este ExecPlan se mantiene conforme a [`.agent/PLANS.md`](../PLANS.md).

## Purpose / Big Picture

Hoy una fuente pública que no se descarga por HTTP directo termina pidiendo al
usuario que la baje a mano. El resultado buscado es que el motor escale por sí
mismo de descarga directa a navegador y a snapshot verificable, y que solo pida
ayuda cuando hay login, CAPTCHA, suscripción o permisos. Nunca se eluden esos
controles.

Demostración: una URL pública que hoy falla con `SOURCE_*` queda adquirida como
derivado, con método, hash e `is_original_asset=false`, sin que el usuario
aporte ningún archivo.

## Progress

- [x] 2026-10-08 — Un PDF que excede páginas, texto, píxeles o medios se reduce
  de forma declarada en vez de rechazarse; el límite total de 14 MB retira
  imágenes y conserva texto y fuentes (`orchestration/evidence_budget.py`).
- [x] 2026-10-09 — Un PDF largo conserva las páginas donde aparecen los hechos
  del brief y sus vecinas (`integrations/pdf_pages.py`), no las primeras 100.
- [x] 2026-10-08 — Un PDF que excede páginas, texto, píxeles o medios se reduce
  de forma declarada en vez de rechazarse; el límite total de 14 MB retira
  imágenes y conserva texto y fuentes (`orchestration/evidence_budget.py`).
- [x] 2026-10-09 — Un PDF largo conserva las páginas donde aparecen los hechos
  del brief y sus vecinas (`integrations/pdf_pages.py`), no las primeras 100.
- [ ] Definir `AcquisitionRequest`, `AcquisitionResult` y `SourceAcquisitionResolver`.
- [x] 2026-10-09 — Segundo intento con Chromium aislado para HTML cuyo texto
  depende de JavaScript (`integrations/browser_fetch.py`, `browser_worker.py`);
  snapshot `acquisition: browser`. Prueba real: 3 de 3 páginas de INEGI se
  recuperan; 4 de 4 de gob.mx responden con un desafío anti-robot y no se evaden.
- [ ] Unificar descarga directa y navegador detrás de `SourceAcquisitionResolver`.
- [ ] Capturar PDF o recursos que solo se obtienen navegando.
- [ ] Separar la vista de evidencia factual de la vista de evidencia visual.
- [x] 2026-10-14 — Research Producer recibe un diagnóstico acumulado: los informes de
  preflight y de URL no consultada comparten lo rechazado con su motivo, los sitios
  a evitar, las URLs consultadas que sí puede usar y el candidato devuelto
  (`orchestration/research_report.py`). Un candidato devuelto ya no agota las
  revisiones antes de abrir la segunda tanda.
- [x] 2026-10-14 — Un HTML largo se reduce de forma declarada en vez de rechazarse
  (`integrations/html_reduce.py`); el tope de peso sube de 2 a 12 MB.
- [ ] Registrar tasa de adquisición automática y `manual_intervention_rate`.

## Surprises & Discoveries

- La adquisición vigente presupone HTTP directo: exige respuesta 200 sin
  redirecciones, no ejecuta JavaScript y trata HTML dinámico como fallo. Una
  página puede ser pública y visible en un navegador sin cumplir eso.
- El contrato actual mezcla dos necesidades. Claim Auditor necesita evidencia
  factual procesable; producción visual necesita una representación legítima y
  trazable. Un snapshot puede servir como visual sin ser el original, y una
  referencia sin copia no basta para aprobar una afirmación material.

## Decision Log

- El objetivo es obtener evidencia utilizable y trazable, no forzar la descarga
  del original. La procedencia declara si el archivo es original o derivado.
- Una fuente alternativa nunca reemplaza en silencio la de un brief. Research
  Producer crea un brief nuevo y la autorización técnica se recalcula.
- Login, CAPTCHA, paywall, suscripción o permiso insuficiente no habilitan
  evasión. Primero se intenta una sustitución aceptable; al agotarla se produce
  un incidente de acción humana opcional.

## Outcomes & Retrospective

Sin resultados todavía.

## Context and Orientation

La adquisición vive en `src/produccion/integrations/source_fetch.py` y
`src/produccion/orchestration/document_evidence.py`. `SourceFetcher` solo hace
HTTP(S) directo, rechaza redirecciones y exige PDF o HTML estático. El preflight
de `src/produccion/orchestration/research_preflight.py` rechaza al candidato
cuando una fuente falla y, tras agotar `max_attempts_per_work`, bloquea con
`SOURCE_PREFLIGHT_EXHAUSTED` y pide aportes en `01_investigacion/aportes/`
(`src/produccion/orchestration/manual_source_recovery.py`). El contrato vigente
está en `arquitectura/evidencia_documental.md`. Las defensas SSRF, TLS, tamaño,
hashes, aislamiento e inmutabilidad no se rebajan.

## Plan of Work

Reemplazar el downloader único por `SourceAcquisitionResolver`. Una misma URL
recorre estas estrategias, en orden:

1. `direct_download`: HTTP seguro del PDF, HTML o recurso original.
2. `browser_render`: abrir la URL en un navegador aislado con JavaScript y
   comprobar que el contenido público esperado es visible.
3. `browser_session_extract`: obtener de esa sesión pública el recurso que el
   navegador recibió, sin credenciales privadas.
4. `browser_snapshot`: conservar DOM o texto normalizado, PDF de impresión,
   página renderizada o recorte de la región relevante. Siempre es derivado.
5. `reference_only`: registrar existencia, URL y metadata. No satisface por sí
   solo una afirmación material ni un visual requerido.
6. `user_action_required`: solo tras fallar adquisición y sustitución.

Claim Auditor y Visual Asset Producer consumen vistas distintas del mismo
registro. Para auditoría factual se exige texto, página o imagen que permita
comprobar la afirmación exacta. Para visual documental se admite un snapshot o
recorte fiel con procedencia visible. Si una URL termina sin evidencia
suficiente, el resolver devuelve un diagnóstico a Research Producer; una fuente
equivalente crea un brief nuevo y repite preflight y autorización técnica.

El navegador se ejecuta fuera del proceso del motor, con aislamiento, timeouts,
límites de bytes y red pública validada, sin secretos del sistema. Los adapters
de navegador local, navegador cloud y transporte directo implementan la misma
interfaz y se prueban con transportes interceptados.

## Concrete Steps

Desde `/ruta/local/produccion3`:

    uv run python -m pytest -q tests/test_document_fetch.py tests/test_document_import.py
    uv run python -m pytest -q tests/test_research_preflight.py
    uv run ruff check .
    uv run python -m pytest -q

## Validation and Acceptance

1. Una fuente pública que falla por HTTP directo se resuelve mediante navegador
   o snapshot, conservando método, hash e `is_original_asset=false`.
2. `ACCESSIBLE_NOT_ACQUIRED` nunca se presenta como evidencia adquirida; dispara
   sustitución automática antes de cualquier acción humana.
3. Login, CAPTCHA, paywall o permisos no se evaden; tras agotar sustituciones se
   reporta un bloqueo seguro y trazable.
4. Una fuente sustituta genera un brief y una autorización nuevos; nunca muta la
   lista de fuentes del brief anterior.
5. Ninguna captura se registra como `original.pdf` ni como `original_asset`.
6. La tasa de intervención manual se informa por método y causa. La meta de 5 %
   solo se evalúa tras al menos 100 trabajos elegibles; un video no la demuestra.

## Idempotence and Recovery

Cada intento registra método, URL, instante, MIME y hashes. Repetir la
adquisición de una fuente ya registrada reutiliza el snapshot. Un fallo
transitorio no consume un intento del preflight determinístico.

## Artifacts and Notes

No se guarda en el repositorio ninguna fuente descargada. Los snapshots viven en
la carpeta de cada video bajo `/ruta/local/proyectos_videos`.

## Interfaces and Dependencies

    class AcquisitionResult:
        status: Literal[
            "ACQUIRED", "ACCESSIBLE_NOT_ACQUIRED", "INACCESSIBLE",
            "BLOCKED_BY_ACCESS_CONTROL", "FAILED_TRANSIENT",
        ]
        method: Literal[
            "direct_download", "browser_render", "browser_session_extract",
            "browser_snapshot", "reference_only",
        ]
        original_url: str
        local_files: list[EvidenceFile]
        is_original_asset: bool
        limitations: list[str]

    class SourceAcquisitionResolver:
        def acquire(self, request: AcquisitionRequest) -> AcquisitionResult: ...

`ACQUIRED` exige bytes y hashes locales. `ACCESSIBLE_NOT_ACQUIRED` exige
evidencia de accesibilidad y cero archivos presentados como adquiridos. La
dependencia de navegador se decide y registra aquí y en `uv.lock` antes de
añadirla.
