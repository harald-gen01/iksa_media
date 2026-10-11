# Flujo de producción

Este diagrama muestra la coordinación completa de agentes, checkpoints humanos y entrega final.

```mermaid
flowchart TD
    O["Orchestrator general<br/>Estado, departamentos y checkpoints"]

    subgraph INVESTIGACION["Departamento de Investigación"]
        CI["Coordinador de Investigación"]
        I["Idea Producer"]
        R["Research Producer"]
        PF{"Preflight determinístico<br/>de todas las fuentes"}
        CI --> I --> R
    end

    H1{"Autorización del brief<br/>comercial: técnica, automática<br/>supervisado: aprobación humana"}

    subgraph EDITORIAL["Departamento Editorial"]
        CE["Coordinador Editorial"]
        W["Writer"]
        V["Validator"]
        CE --> W --> V
    end

    H2{"Checkpoint humano 2<br/>¿Autorizar producción?"}
    MODE{"Modo del proyecto"}
    AUTO["Promoción técnica del guion<br/>Perfil y evidencia verificados"]
    AC["Claim Auditor<br/>Mapa de afirmaciones y fuentes"]

    subgraph AUDIO["Departamento de Audio"]
        CA["Coordinador de Audio"]
        SC["Script Cutter"]
        AP["Audio Producer"]
        CA --> SC --> AP
    end

    subgraph VISUAL["Departamento Visual"]
        CV["Coordinador Visual"]
        VP["Visual Producer"]
        VA["Visual Asset Producer"]
        CV --> VP --> VA
    end

    subgraph HUMANO["Departamento de Contenido Humano"]
        HS["Host Segments Writer<br/>Intro, cámara y salida"]
    end

    subgraph MUSICAL["Departamento Musical"]
        MP["Music Producer<br/>Mapa y guía musical por escenas"]
        CM["Coordinador Musical"]
        MT["Music Track Producer<br/>Pista instrumental por escena"]
        CM --> MT
    end

    subgraph POST["Departamento de Postproducción"]
        CP["Coordinador de Postproducción"]
        VAS["Video Assembler<br/>Video base y mezcla"]
        CP --> VAS
    end

    subgraph YOUTUBE["Departamento de YouTube"]
        PP["Packaging Producer<br/>Título + miniatura"]
        TH["Producción de miniatura<br/>Fondo + copy local"]
        MD["Metadata Producer<br/>Descripción + etiquetas"]
        PP --> MD
        PP --> TH
    end

    subgraph CONTROL["Departamento de Control y Entrega"]
        PR["Production Reviewer (Gemini)<br/>Textos e imágenes comerciales"]
        PV["Production Validator"]
        FIX["Agente responsable<br/>Corrige su artefacto"]
        PK["Production Packager<br/>Paquete READY_FOR_EDIT"]
        PV -->|"INCOMPLETE"| FIX
        FIX --> PV
        PV -->|"READY_FOR_EDIT"| PK
    end

    O --> CI
    R --> PF
    PF -->|"Fuentes válidas"| H1
    PF -->|"Falla; quedan intentos"| R
    PF -->|"Tercer fallo"| PB["SOURCE_PREFLIGHT_EXHAUSTED"]
    H1 -->|"Cambios"| CI
    H1 -->|"Aprobado"| CE
    V -->|"REESCRIBIR<br/>máximo 3 pasadas"| CE
    V -->|"REPLANTEAR"| CI
    V -->|"APROBADO"| AC
    H2 -->|"Ajustes"| CE
    AC -->|"RECHAZADO; quedan rondas"| CE
    AC -->|"RECHAZADO; tercera ronda"| CI
    AC -->|"APROBADO"| MODE
    MODE -->|"supervisado"| H2
    MODE -->|"comercial_automatico"| AUTO
    AUTO --> CA
    AUTO --> CV
    H2 -->|"Aprobado"| CA
    H2 -->|"Aprobado"| CV
    H2 -->|"Aprobado"| HS
    H2 -->|"Aprobado"| MP
    H2 -->|"Aprobado"| PP
    AUTO --> HS
    AUTO --> MP
    AUTO --> PP
    AC -->|"RECHAZADO"| CE
    AC --> PV
    AP -->|"supervisado"| PV
    VA -->|"supervisado"| PV
    HS -->|"supervisado"| PV
    MP -->|"supervisado"| PV
    PP -->|"supervisado"| PV
    MD -->|"supervisado"| PV
    AP -->|"comercial"| AT["Calidad técnica y unión de audio"]
    AT --> PV
    VP -->|"comercial: plan/prompts"| PR
    VA -->|"comercial: bytes"| PR
    HS -->|"comercial"| PR
    MP -->|"comercial"| PR
    PP -->|"comercial: propuesta"| PR
    TH -->|"comercial: PNG"| PR
    MD -->|"comercial"| PR
    PR -->|"CORREGIR; máximo 3 rechazos"| AFIX["Autor original corrige; conserva versiones"]
    AFIX --> PR
    PR -->|"entregas revisadas"| PV
    PK -->|"video base, siempre"| CP
    PK -->|"solo con --musica lyria"| CM
    MT -->|"pistas"| CP
    CP --> IM["Tú: edición en iMovie"]
    IM --> YT["Tú: publicación en YouTube"]
```

Desde D, `flujo automatico` coordina Investigación, Editorial y cortes. Cada
llamada comercial real exige una reserva bajo la política del proyecto. La
producción automática de E recorre los departamentos, revisa textos y recursos
con `production_reviewer` (Gemini). Desde F, Control comprueba esa evidencia y el
paquete se publica como `READY_FOR_EDIT`, o se registra un bloqueo recuperable.
Los comandos departamentales se conservan. La
política de consumo y los bloqueos operativos no son checkpoints editoriales.

En `comercial_automatico` no hay checkpoints humanos: el brief recibe una
autorización técnica de política y la ruta que sale de `MODE` evita `H2`. La
promoción técnica
autoriza el guion y el corredor produce cortes, audio, visuales, textos, empaque,
miniatura y metadatos. El fondo de miniatura usa el generador configurado; el copy
se compone localmente y Gemini revisa el PNG. Tres rechazos de una versión vuelven
a Packaging Producer para una propuesta nueva, no a una cuarta revisión de los
mismos bytes.

Después de `READY_FOR_EDIT` el orquestador es el comando `producir` o
`video ensamblar`: pide el video base a Postproducción, las pistas al Coordinador
Musical solo con `--musica lyria`, y la mezcla de nuevo a Postproducción. Los
coordinadores no se llaman entre sí y la música nunca modifica el paquete
entregado. Véase [video base](video_base.md).

El Orchestrator general controla el estado durante todo el recorrido. Los coordinadores administran únicamente su departamento y los especialistas ejecutan una sola función. La edición en iMovie y la publicación en YouTube permanecen bajo control del usuario.

Hito A comercial: la promoción valida y fija el brief aprobado, guion, diagnóstico
y mapa factual vigentes. Abre `PRODUCTION` sin registrar aprobación humana del
guion. El replanteamiento vuelve a un brief nuevo con su propia autorización técnica.
Hitos B–F habilitan enrutamiento, autonomía editorial, cuotas, producción y entrega.
G confirmó el recorrido mediante un piloto comercial real que terminó en
`READY_FOR_EDIT` con una sola aprobación humana. Los checkpoints conservan su
semántica y los bloqueos recuperables no crean aprobaciones nuevas.
