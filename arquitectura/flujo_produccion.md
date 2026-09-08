# Flujo de producción — Canal de educacion financiera

Este diagrama muestra la coordinación completa de agentes, checkpoints humanos y entrega final.

```mermaid
flowchart TD
    O["Orchestrator general<br/>Estado, departamentos y checkpoints"]

    subgraph INVESTIGACION["Departamento de Investigación"]
        CI["Coordinador de Investigación"]
        I["Idea Producer"]
        R["Research Producer"]
        CI --> I --> R
    end

    H1{"Checkpoint humano 1<br/>¿Aprobar Research Brief?"}

    subgraph EDITORIAL["Departamento Editorial"]
        CE["Coordinador Editorial"]
        W["Writer"]
        V["Validator"]
        CE --> W --> V
    end

    H2{"Checkpoint humano 2<br/>¿Autorizar producción?"}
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
    end

    subgraph YOUTUBE["Departamento de YouTube"]
        PP["Packaging Producer<br/>Título + miniatura"]
        MD["Metadata Producer<br/>Descripción + etiquetas"]
        PP --> MD
    end

    subgraph CONTROL["Departamento de Control y Entrega"]
        PV["Production Validator"]
        FIX["Agente responsable<br/>Corrige su artefacto"]
        PK["Production Packager<br/>Paquete READY_FOR_EDIT"]
        PV -->|"INCOMPLETE"| FIX
        FIX --> PV
        PV -->|"READY_FOR_EDIT"| PK
    end

    O --> CI
    R --> H1
    H1 -->|"Cambios"| CI
    H1 -->|"Aprobado"| CE
    V -->|"REESCRIBIR<br/>máximo 3 pasadas"| CE
    V -->|"REPLANTEAR"| CI
    V -->|"APROBADO"| AC
    H2 -->|"Ajustes"| CE
    AC -->|"RECHAZADO; quedan rondas"| CE
    AC -->|"RECHAZADO; tercera ronda"| CI
    AC -->|"APROBADO"| H2
    H2 -->|"Aprobado"| CA
    H2 -->|"Aprobado"| CV
    AC -->|"APROBADO"| HS
    AC -->|"APROBADO"| MP
    AC -->|"APROBADO"| PP
    AC -->|"RECHAZADO"| CE
    AC --> PV
    AP --> PV
    VA --> PV
    HS --> PV
    MP --> PV
    PP --> PV
    MD --> PV
    PK --> IM["Tú: edición en iMovie"]
    IM --> YT["Tú: publicación en YouTube"]
```

El Orchestrator general controla el estado durante todo el recorrido. Los coordinadores administran únicamente su departamento y los especialistas ejecutan una sola función. La edición en iMovie y la publicación en YouTube permanecen bajo control del usuario.
