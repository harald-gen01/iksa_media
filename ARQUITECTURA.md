# Arquitectura de una solución multiagente verificable

Este documento explica **qué decisiones de arquitectura sostienen el sistema y qué
se sacrificó con cada una**. Para instalarlo y operarlo, consulta el
[README](./README.md).

## 1. El problema

Generar texto, imagen, voz y música con IA ya es sencillo. Lo difícil es encadenar
decenas de llamadas a modelos, sin una persona revisando cada paso, y poder confiar
en el resultado.

El caso de uso es un documental de unos 12 minutos producido a partir de una idea.
Impone cuatro restricciones:

| Restricción | Pregunta que debe responder la arquitectura |
| :--- | :--- |
| Veracidad | ¿De dónde salió esta afirmación y quién la revisó? |
| Autonomía | ¿Quién decide el siguiente paso si nadie está mirando? |
| Durabilidad | ¿Qué pasa si un proveedor falla a la mitad? |
| Consumo | ¿Qué impide que un ciclo de agentes gaste sin límite? |

**Principio rector:** los modelos proponen; el sistema decide.

## 2. Vista general

Un orquestador, 9 departamentos y 25 roles. Solo 11 usan un LLM.

### Quién dirige a quién

```mermaid
flowchart LR
    O["<b>Orquestador general</b><br/>estado · presupuesto · reanudación"]

    O --> INV["<b>Investigación</b><br/>coordinador"]
    O --> EDI["<b>Editorial</b><br/>coordinador"]
    O --> AUD["<b>Audio</b><br/>coordinador"]
    O --> VIS["<b>Visual</b><br/>coordinador"]
    O --> HUM["<b>Contenido Humano</b>"]
    O --> MUS["<b>Musical</b><br/>coordinador"]
    O --> YT["<b>YouTube</b>"]
    O --> CTL["<b>Control y Entrega</b>"]
    O --> POS["<b>Postproducción</b><br/>coordinador"]

    INV --> I1["Idea Producer"]:::gen
    INV --> I2["Research Producer"]:::gen
    EDI --> E1["Writer"]:::gen
    EDI --> E2["Validator"]:::aud
    EDI --> E3["Claim Auditor"]:::aud
    AUD --> A1["Script Cutter"]:::det
    AUD --> A2["Audio Producer"]:::med
    VIS --> V1["Visual Producer"]:::gen
    VIS --> V2["Visual Asset Producer"]:::med
    HUM --> H1["Host Segments Writer"]:::gen
    MUS --> M1["Music Producer"]:::gen
    MUS --> M2["Music Track Producer"]:::med
    YT --> Y1["Packaging Producer"]:::gen
    YT --> Y2["Metadata Producer"]:::gen
    CTL --> C1["Production Reviewer"]:::aud
    CTL --> C2["Production Validator"]:::det
    CTL --> C3["Production Packager"]:::det
    POS --> P1["Video Assembler"]:::det

    class O,INV,EDI,AUD,VIS,HUM,MUS,YT,CTL,POS det
    classDef gen fill:#dbeafe,stroke:#2563eb,color:#0f172a
    classDef aud fill:#fef3c7,stroke:#d97706,color:#0f172a
    classDef det fill:#e5e7eb,stroke:#4b5563,color:#0f172a
    classDef med fill:#dcfce7,stroke:#16a34a,color:#0f172a
```

| Color | Qué ejecuta el rol | Roles |
| :--- | :--- | ---: |
| Azul | LLM que genera | 8 |
| Ámbar | LLM de otro proveedor que audita | 3 |
| Verde | Modelo de voz, imagen o música | 3 |
| Gris | Código determinista, incluidos el orquestador y los 6 coordinadores | 11 |

### Cómo avanza el trabajo

```mermaid
flowchart TB
    U(["Idea o documento"]) --> R["<b>Investigación</b><br/>brief con fuentes"]
    R --> F{"¿Las fuentes se<br/>pueden descargar?"}
    F -.->|"no"| R
    F -->|"sí"| W["<b>Writer</b><br/>guion"]
    W --> V{"<b>Validator</b><br/>¿narrativa y rigor?"}
    V -.->|"reescribir"| W
    V -.->|"replantear"| R
    V -->|"aprobado"| C{"<b>Claim Auditor</b><br/>¿todo tiene respaldo?"}
    C -.->|"no"| W
    C -->|"sí"| P["<b>Producción</b><br/>audio · visuales · textos · guía musical · empaque"]
    P --> Q{"<b>Production Reviewer</b><br/>¿cada recurso cumple?"}
    Q -.->|"corregir"| P
    Q -->|"sí"| K["<b>Control y Entrega</b><br/>integridad, hashes y paquete"]
    K --> A["<b>Postproducción</b><br/>video armado"]
    A --> H(["Edición final y publicación:<br/>una persona"])

    class V,C,Q aud
    class R,W,P gen
    class F,K,A det
    classDef gen fill:#dbeafe,stroke:#2563eb,color:#0f172a
    classDef aud fill:#fef3c7,stroke:#d97706,color:#0f172a
    classDef det fill:#e5e7eb,stroke:#4b5563,color:#0f172a
```

Las flechas punteadas son regresos con diagnóstico, siempre acotados. Cuando se
agotan, el sistema cambia de enfoque o se detiene; no sigue intentando. Las pistas
de música se generan después de la entrega, para que una falla musical nunca
invalide un paquete ya verificado. El flujo completo, con sus excepciones, está en
[flujo de producción](./arquitectura/flujo_produccion.md).

### Tres niveles de responsabilidad

- **Orquestador general.** Conoce el estado y decide qué departamento sigue. No
  investiga, escribe ni revisa.
- **Coordinadores.** Seis de los nueve departamentos tienen uno. Arman la entrada,
  encargan el trabajo y verifican la entrega. Son código, no LLM.
- **Especialistas.** Cada uno tiene una responsabilidad, un contrato de entrada y
  uno de salida. No cambian el estado ni llaman a otros agentes.

## 3. Patrones aplicados

| Patrón | Dónde se aplica | Riesgo que controla |
| :--- | :--- | :--- |
| Orquestación jerárquica | Orquestador → coordinadores → especialistas | Un agente con demasiado contexto y autoridad |
| Control determinista | Máquina de estados con transiciones permitidas | Que un modelo se salte una etapa o se apruebe solo |
| Evaluator-optimizer acotado | Writer ↔ Validator, máximo 3 rondas | Ciclos sin fin y mejoras que no convergen |
| Evaluación entre proveedores | OpenAI genera, Gemini audita | Que autor y revisor compartan los mismos errores |
| Revisión ciega | El auditor editorial no recibe qué modelo escribió el texto | Sesgo por autoría |
| Grounding con snapshots | Auditoría contra una copia local de la fuente con hash | Que la página cambie o que la cita no exista |
| Contratos tipados | Entrada y salida de cada rol validadas por esquema | Errores silenciosos entre agentes |
| Reintento con diagnóstico | La nueva solicitud lleva el motivo del rechazo | Repetir la misma falla |
| Ejecución durable | Journal, control optimista de concurrencia y bitácora | Estados a medias tras una interrupción |
| Idempotencia | Cada trabajo tiene una clave y cada llamada, un recibo | Pagar dos veces por lo mismo |
| Presupuesto previo | La cuota se reserva antes de llamar | Consumo sin límite |
| Fallo cerrado | Sin evidencia, cuota o archivo, el flujo se detiene | Entregar algo incompleto como si estuviera bien |

## 4. Qué pasa en cada llamada a un modelo

```mermaid
flowchart LR
    A["Coordinador<br/>arma la entrada vigente"] --> B["Reserva<br/>de cuota"]
    B --> C["Enrutador<br/>proveedor y modelo por rol"]
    C --> D["Modelo<br/>salida estructurada"]
    D --> E{"¿Cumple contrato,<br/>cobertura y fuentes?"}
    E -->|"sí"| F["Recibo<br/>y avance de estado"]
    E -.->|"no: motivo del rechazo"| B
    D -.->|"sin respuesta clara"| G["Resultado incierto:<br/>se detiene y se concilia"]
```

El resultado **incierto** es deliberado. Si se corta la conexión, el sistema no
puede saber si el proveedor ejecutó y cobró la llamada. En vez de repetirla a
ciegas, bloquea y pide conciliarla.

## 5. Un modelo por responsabilidad

| Responsabilidad | Modelo | Por qué va separado |
| :--- | :--- | :--- |
| Investigar, escribir y planear | GPT-5.6 Sol | Razonamiento, búsqueda web y salida estructurada |
| Auditar guion, afirmaciones e imágenes | Gemini 3.8 Flash | Proveedor distinto al autor y entrada multimodal |
| Generar escenas | GPT Image 2.5 Sunburst | Solo escenas; nunca cifras, gráficas ni documentos |
| Narrar | ElevenLabs Multilingual v2 y v4 | Voz en español, por cortes reanudables |
| Componer música | Lyria 3.5 | Pista instrumental por escena, opcional |
| Gráficas, cortes, empaque y video | Sin modelo | Tienen una respuesta correcta: se calculan |

Son los modelos en uso a diciembre de 2026. Los de texto se asignan por rol en la
configuración y quedan fijados en el perfil de cada proyecto, junto con el hash de
sus instrucciones.

## 6. Decisiones y qué se sacrificó

### 6.1 Orquestar con código, no con un LLM

- **Alternativa:** un agente supervisor que decida el siguiente paso.
- **Decisión:** una máquina de estados explícita.
- **Se gana:** flujo predecible, auditable y que se puede probar sin llamar modelos.
- **Se sacrifica:** flexibilidad. Un flujo nuevo requiere diseño, no solo un prompt.

### 6.2 Auditar con otro proveedor

- **Alternativa:** que el mismo modelo revise su trabajo.
- **Decisión:** el autor y el auditor son de proveedores distintos.
- **Se gana:** independencia entre quien produce y quien aprueba.
- **Se sacrifica:** latencia, llamadas y dos integraciones que mantener. En una
  ejecución real, 63 de 77 llamadas a LLM fueron de revisión.

### 6.3 Congelar la evidencia

- **Alternativa:** que el auditor consulte la web en el momento.
- **Decisión:** descargar cada fuente, guardar su hash y auditar contra esa copia.
- **Se gana:** el veredicto se puede reproducir aunque la página cambie.
- **Se sacrifica:** cobertura. Si una fuente no se puede descargar, no sirve como
  evidencia, aunque sea buena.

### 6.4 Dibujar los datos con código

- **Alternativa:** pedir la gráfica a un modelo de imagen.
- **Decisión:** las cifras se componen a partir de datos verificados. La evidencia
  documental se muestra tal como es; nunca se recrea.
- **Se gana:** el número en pantalla es el número de la fuente.
- **Se sacrifica:** variedad visual.

### 6.5 Detenerse antes que degradar

- **Alternativa:** continuar con lo que haya y avisar al final.
- **Decisión:** en modo automático, lo obligatorio bloquea si falta.
- **Se gana:** un paquete entregado siempre trae todo lo obligatorio.
- **Se sacrifica:** disponibilidad. Una cuenta sin saldo detiene la producción.

## 7. Una afirmación, de principio a fin

Ejemplo de una ejecución real:

| Paso | Registro |
| :--- | :--- |
| Guion | «Una sola actualización provocó unas siete mil cancelaciones de vuelos en cinco días.» |
| Fuente | [Formulario 8-K de Delta Air Lines ante la SEC](https://www.sec.gov/Archives/edgar/data/27904/000168316824005369/delta_8k.htm) |
| Copia congelada | HTML original, SHA-256 `3182492d3f9d0143…` |
| Extracto | «approximately 7,000 flight cancellations over five days» |
| Veredicto | `RESPALDADA`, emitido por Claim Auditor |

En esa ejecución se auditaron 18 afirmaciones. Antes, el sistema devolvió tres
versiones de la investigación porque algunas de sus fuentes no se pudieron
descargar; el guion se escribió con la cuarta.

## 8. Límites conocidos

- **Respaldada no significa verdadera.** El auditor comprueba que la fuente sostiene
  la afirmación, no que la fuente tenga razón.
- **El auditor también es un modelo.** La separación de proveedores reduce el riesgo,
  no lo elimina. Falta medir su precisión con un conjunto de casos etiquetados.
- **Fuentes dinámicas.** No se ejecuta JavaScript ni se aplica OCR a las fuentes.
- **Audio.** Se controla su calidad técnica, no la pronunciación.
- **Escala.** Corre en una máquina y ejecuta una acción a la vez por proyecto.

## 9. Para profundizar

- [Flujo de producción](./arquitectura/flujo_produccion.md)
- [Mapa de mando](./arquitectura/mapa_mando.md)
- [Enrutamiento de proveedores](./arquitectura/enrutamiento_proveedores.md)
- [Evidencia documental](./arquitectura/evidencia_documental.md)
- [Consumo y reanudación](./arquitectura/consumo_automatico.md)
- [Instrucciones de los agentes](./agentes/)
