# Mapa de mando y anatomía de una llamada

Este documento muestra quién manda a quién y qué ocurre cada vez que un agente con
modelo trabaja. El orden de las etapas y sus ciclos viven en
[`flujo_produccion.md`](./flujo_produccion.md); aquí no se repiten.

## Quién manda a quién

```mermaid
flowchart LR
    O["Orquestador general<br/>producir · flujo automático"]

    O --> INV["Investigación<br/>coordinador"]
    O --> ED["Editorial<br/>coordinador"]
    O --> AU["Audio<br/>coordinador"]
    O --> VI["Visual<br/>coordinador"]
    O --> CH["Contenido humano<br/>sin jefe propio"]
    O --> MU["Musical<br/>coordinador"]
    O --> YT["YouTube<br/>sin jefe propio"]
    O --> CE["Control y entrega<br/>sin jefe propio"]
    O --> PP["Postproducción<br/>coordinador"]

    INV --> IP["Idea Producer · OpenAI"]
    INV --> RP["Research Producer · OpenAI + web"]
    ED --> WR["Writer · OpenAI"]
    ED --> VA["Validator · Gemini"]
    ED --> CA["Claim Auditor · Gemini"]
    AU --> SC["Script Cutter · local"]
    AU --> AP["Audio Producer · ElevenLabs"]
    VI --> VP["Visual Producer · OpenAI"]
    VI --> VAP["Visual Asset Producer<br/>OpenAI Images + local"]
    CH --> HS["Host Segments Writer · OpenAI"]
    MU --> MP["Music Producer · OpenAI · guía"]
    MU --> MT["Music Track Producer<br/>Lyria · tras la entrega"]
    YT --> PK["Packaging Producer · OpenAI"]
    YT --> MD["Metadata Producer · OpenAI"]
    CE --> PV["Production Validator · local"]
    CE --> PR["Production Reviewer · Gemini"]
    CE --> PG["Production Packager · local<br/>READY_FOR_EDIT"]
    PP --> VAS["Video Assembler<br/>local · tras la entrega"]
```

- **Orquestador general.** Es el comando `producir` o el flujo automático. Mueve el
  estado y entrega el trabajo a cada departamento, pero no hace el trabajo de
  ningún agente.
- **Departamentos con jefe propio.** Investigación, Editorial, Audio, Visual,
  Musical y Postproducción tienen su `coordinador_*` registrado en
  `src/produccion/agents/registry.py`. Cada jefe encarga el trabajo a sus agentes
  y verifica cada entrega.
- **Departamentos sin jefe propio.** Contenido humano, YouTube y Control y entrega
  no tienen coordinador registrado; el orquestador dirige directamente a sus
  agentes.
- **Después de `READY_FOR_EDIT`.** Music Track Producer y Video Assembler trabajan
  cuando el paquete ya se entregó. Si fallan, la entrega no se invalida.
- **Proveedor de cada rol.** Viene de `.env_modelos`. La configuración comercial
  exige Gemini para Validator, Claim Auditor y Production Reviewer, y OpenAI para
  los demás autores con modelo. Ver
  [`enrutamiento_proveedores.md`](./enrutamiento_proveedores.md).

## Una llamada con modelo

```mermaid
flowchart TD
    J["Jefe de departamento<br/>arma la entrada vigente"] --> M["Medidor de consumo<br/>reserva cuota antes de llamar"]
    M --> R["Router<br/>OpenAI o Gemini según el rol"]
    R --> A["Agente con modelo<br/>responde con su esquema"]
    A --> V["Validación del motor<br/>contrato, cobertura, fuentes"]
    V --> OK["Recibo + jefe verifica<br/>registra y avanza la etapa"]
    V -. "rechazo reintentable" .-> X["Cobra el intento<br/>repite con nota (máx. 3)"]
    X -.-> M
```

- **Medidor de consumo** (`orchestration/metered_execution.py`). Reserva cuota antes
  de cada llamada y deja un recibo al terminar. Un 429 del proveedor se cobra y
  detiene el flujo con `PROVIDER_LIMIT`. Ver
  [`consumo_automatico.md`](./consumo_automatico.md).
- **Router** (`agents/router.py`). Solo elige entre OpenAI y Gemini. ElevenLabs y
  Lyria tienen su propio adaptador y no pasan por el router, pero sí por la
  reserva de cuota y el recibo.
- **Reintento con nota.** Cuando el motor rechaza la salida por esquema o por
  cobertura incompleta, cobra el intento y vuelve a pedir el mismo trabajo. Esa
  nueva solicitud lleva `retry_note`, con el código del rechazo, y el ejecutor la
  envía al modelo como `previous_rejection`.
  - La nota no forma parte de la huella del trabajo, así que el reintento cuenta
    dentro de `max_attempts_per_work`.
  - Una caída del servidor (5xx) se reintenta sin nota.
  - Los siguientes pasos están en
    [`reintento_con_diagnostico.md`](../.agent/execplans/reintento_con_diagnostico.md).
