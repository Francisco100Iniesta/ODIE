# Síntesis integradora — 6 repositorios de referencia

**Fecha:** 2026-12-18 · **Fase:** 2b (cierre) · **Método:** integración de los 5
informes de análisis + síntesis comparativa previa. No se ejecutó código de
ningún repo; todo es lectura estática (reglas de MISSION.md).

**Corpus:**
1. `obra/superpowers` (Apache-2.0) — skills, evals TDD, "Match the Form to the Failure"
2. `code-yeongyu/oh-my-openagent` (MIT) — orquestador no-ejecutor, ledger, gates
3. `alvinunreal/oh-my-opencode-slim` (MIT) — localidad de contexto, cache-safe, loop-guards
4. `letta-ai/letta-code` (Apache-2.0) — memoria persistente, blocks, MemFS, sleep-time
5. `stanfordnlp/dspy` (Apache-2.0) — optimización automática de prompts, evaluación
6. `jasontang-ai/Context-Engineering` (MIT) — handbook: presupuestos, compresión,
   memoria jerárquica, protocolos (el núcleo verificable; el borde es pseudociencia)

**Pila de destino:** OpenCode + Ollama + `qwen3.8:27b` local (ventana servida
131 072, `NUM_PARALLEL=1`, `MAX_LOADED_MODELS=1`), sin plugins ni código externo.

---

## 1. Consensos (≥ 2 repos → alta confianza)

| # | Mecanismo | Respaldo |
|---|---|---|
| **C1** | Orquestador no ejecuta trabajo pesado; delega unidades acotadas; excepción: trabajo pequeño que ya tiene el contexto | openagent, slim, CE (T19: `E = Performance/(comms+overhead)`) |
| **C2** | Evidencia a disco como gate de "hecho" (comando + estado + artefacto + revalidación) | openagent, slim, superpowers, CE (T30 self-reflect) |
| **C3** | Disclosure progresivo: inyectar poco, leer el resto bajo demanda | slim, superpowers, letta (L6/L15 índice-disclosure), CE (T11 fallback, T22 toggles) |
| **C4** | Prompts frozen + inyección solo de cola (byte-estable); orden de asambleja fijo | slim, superpowers, CE (T28: orden fijo = estabilidad) |
| **C5** | Verificación de claims, no confianza en resúmenes de agentes | slim, openagent, superpowers, CE (T30) |
| **C6** | Anti-bucle: no repetir fallo sin hipótesis nueva; umbrales de detención | slim, openagent, CE (T29 `max_iterations`), MISSION |
| **C7** | **Estado en disco como fuente de verdad** (nuevo, 4 repos) | openagent (state-on-disk), letta (MemFS, L1/L8), dspy (D14 artefacto por trial), CE (T22/T24 contexto versionado); nuestra práctica ROADMAP/reports |
| **C8** | **Baseline-first: medir el default antes de optimizar; aceptar solo si se supera** (nuevo, 3 repos) | dspy (D11/D12), superpowers (RED-GREEN-REFACTOR con control), CE (T7 reducción progresiva 350→89) |
| **C9** | **Ejemplos/traumas exitosas > reglas decorativas > personas** (nuevo, 3 repos) | dspy (D6 demos = trazas reales), letta (L12 ejemplos contrastivos), CE (T8: 89→31 tokens, guía de tarea) |
| **C10** | **Separación de capas: instrucciones / conocimiento / memoria / estado** (nuevo, 3 repos) | CE (T2 `C* = A*(c_instr, c_know, c_tools, c_mem, c_state, c_query)`, T22 manifest), openagent (estado en disco), letta (blocks tipo), dspy (programa ≠ prompt ≠ ejemplo) |

## 2. Mecanismos complementarios (cubren áreas distintas, se combinan)

| Área | Mecanismo | Origen | Rol en el sistema |
|---|---|---|---|
| Delegación | Brief self-contained (goal/constraints/paths/validation/evidence) + **envelope de handoff** (sender/receiver/timestamp/protocol + fuente por dato) | slim D3 + CE T25 | Formato único de despacho y transferencia |
| Contexto | **Context manifest** (budget + capas + prioridad + orden, YAML versionado) | CE T22/T24 (único) | Declaración por skill; habilita C4 y el presupuesto |
| Compresión | **Jerarquía de compresión por capas** (history 50 > working 40 > context 30 > protocol 10 > system 0; umbral 80%) + 4 niveles `must/important/summarize/omit` + informe de preservación | CE T4/T6/T14 (único) | Protocolo de compactación de reports/sesiones |
| Memoria | Jerarquía 5 niveles + consolidación por criterios (importancia/frecuencia/temporal/xref) + cache adaptativo (hit-rate, evicción, preload) | CE T10–T13 + letta L2/L3 | Política de `reports/` y consolidación |
| Recuperación | Búsqueda jerárquica: nivel primario + fallback + **fuente y confianza por dato** | CE T11 (único) | Protocolo de subagente investigador |
| Evaluación | baseline-first + minibatch→full + artefacto por trial + interfaz única | dspy D11–D14/D19 (único) | Método de Fase 3/4 |
| Anti-contaminación | Validadores whitelist/blacklist de entrada externa + resultado inmutable + `max_iterations` | CE T29 (único, código real) | Aislamiento de contenido externo (ya sufrido: CLAUDE.md inyectado) |
| Orquestación | Goal + success-criteria + ledger de acuerdos + watchdog | openagent (H10/H11) | Gobierno de fases |
| Optimización de prompts | teacher≠student (frontier redacta, local ejecuta) + minería de demos | dspy D5/D6 (único) | Producción de candidatos en Fase 4 |

## 3. Redundancias (decir una sola vez; no duplicar)

- **R-loop:** loop-guards (slim) ≈ watchdog (openagent) ≈ `max_iterations` (CE T29) ≈
  "no repetir fallos" (MISSION) → **una** regla de anti-bucle con umbrales, no cuatro.
- **R-ledger:** ledger de acuerdos (openagent) ≈ ROADMAP + `history/` (nuestro) ≈
  context-manifest versionado (CE T24) → ROADMAP ya es el ledger; el manifest
  **complementa** (por skill), no reemplaza.
- **R-disclosure:** codemap (slim) ≈ índice-disclosure (letta L6) ≈ pointers (superpowers)
  ≈ toggles/examples del manifest (CE) → una convención de "índice con cuándo abrirlo".
- **R-brief:** brief de delegación (slim D3) ≈ envelope (CE T25) ≈ handoff atómico
  (letta L20) → **un** formato de handoff que use todos los casos.
- **R-gate:** gates de evidencia (openagent) ≈ verification skill (slim) ≈
  self-reflect (CE) ≈ RED-GREEN (superpowers) → una skill `verification` con 4
  sub-casos (claim, bucle, compactación, handoff).
- **R-optimization:** "Match the Form to the Failure" (superpowers) ≈ teacher-
  student (dspy) ≈ reducción progresiva (CE T7) → un solo protocolo de
  producción de candidatos (Fase 4).

## 4. Prioridades de implementación (valor ÷ coste, bajo C4 y un solo modelo)

| Prioridad | Acción | Origen | Coste est. |
|---|---|---|---|
| **P0** | R1: regla de localidad de contexto + estado-a-disco antes de operar (mitiga incidente H13) | slim D1/D9 + CE T25 | ~400 tokens en AGENTS.md (candidato) |
| **P0** | R2: skill `verification` (evidencia a disco + revalidación + anti-bucle + handoff con fuente) | C2/C5/C6 | 1 skill |
| **P1** | R3: **context manifest** por skill (budget + capas + prioridad + orden) | CE T22 | 1 YAML/skill |
| **P1** | R4: **protocolo de compactación por capas** (jerarquía + umbral 80% + informe de preservación) — mecanismo concreto del incidente H13 | CE T4/T6/T14 | 1 skill (procedimiento) |
| **P1** | R5: formato unificado de **brief/handoff** (goal, success-criteria, paths, validador, evidencia, envelope) | slim D3 + CE T25 + H11 | 1 plantilla |
| **P2** | R6: skill `context-doctor` (auto-auditoría: presupuesto actual, capas, qué compactar) con salida "no edits" válida | letta L16 + CE T4 | 1 skill |
| **P2** | R7: protocolo de **recuperación jerárquica** (primario + fallback + fuente/confianza por dato) para subagentes de literatura | CE T11 | instrucción en skill |
| **P2** | R8: protocolo de **consolidación de memoria** (criterios + cache adaptativo: consolidar lo usado ≥2×, preload por fase) | CE T12/T13 + letta L2 | procedimiento mensual/fase |
| **P2** | R9: **validador de contenido externo** (whitelist/blacklist + `max_iterations` + resultado inmutable) como script determinista | CE T29 | 1 script (nuestro, no el suyo) |

## 5. Hipótesis experimentales (Fase 3 = micro-test; Fase 4 = candidatos)

| H | Declaración | Origen | Fase |
|---|---|---|---|
| H7 | Estilo de presión de Superpowers no transfiere a qwen3.8:27b sin validación | superpowers | 3 |
| H10 | Ledger minimalista mejora retención de procedimientos | openagent | 3/4 |
| H11 | Goal + success-criteria vinculantes reduce bucles de auto-optimización | openagent | 3/4 |
| H12 | Evidencia a disco + gate de "hecho" es medible (control vs. gate) | openagent+slim | 3 |
| H13 | Localidad de contexto + estado-a-disco reduce recurrencia de saturación | slim + incidente | 3 |
| H18 | Few-shot minado de trazas reales supera a ejemplos manuales | dspy | 4 |
| H19 | Teacher frontier redacta + ejecución local supera default y redacción local | dspy | 4 |
| H20 | baseline-first + minibatch→full reduce llamadas desperdiciadas | dspy | 3/4 |
| H21 | Interfaz única + artefacto por trial hacen comparable ≥2 métodos | dspy | 4 |
| **H22** | Context manifest por skill reduce variabilidad y consumo 20–40% | CE T22 | 3/4 |
| **H23** | Compresión por capas preserva más elementos críticos que compactación uniforme | CE T4/T6 | 3 |
| **H24** | Envelope de handoff con fuente por dato reduce errores de atribución/contaminación | CE T25 | 4 |
| **H25** | `max_iterations` + resultado inmutable reduce loops degenerados vs. reflexión abierta | CE T29 | 4 |

**Nota de priorización:** H12, H13, H22, H23 son las 4 medibles más baratas
(mismo micro-test de la Fase 3, con control sin guía). H7/H10/H11 se plegan.
H18–H21, H24, H25 requieren candidatos → Fase 4.

## 6. Arquitectura modular propuesta

Tres principios que la sustentan: (C10) capas separadas y versionadas;
(C7) el disco es la fuente de verdad; (C4) lo que viaja en el prefijo es
byte-estable; lo dinámico va de cola o a disco.

```
┌────────────────────────────────────────────────────────────────────┐
│  ORQUESTACIÓN  (quién decide; no ejecuta trabajo pesado — C1)      │
│  • Master Agent: triaje, delegación acotada, reconciliación, gates │
│  • goal + success-criteria por fase (H11) · ledger = ROADMAP (H10) │
│  • watchdog + anti-bucle único (C6/R-loop)                         │
│  • coste-delegación: E = Performance/(comms+overhead) (CE T19)     │
├────────────────────────────────────────────────────────────────────┤
│  AGENTES  (identidad + política, sin contenido de trabajo)         │
│  • master / architect / investigador / bioinformático / estadístico│
│  • cada agente = prompt corto (guías de tarea > personas, CE T8)   │
│  • + manifest de contexto (R3) + set de skills permitidas          │
├────────────────────────────────────────────────────────────────────┤
│  SKILLS  (procedimientos: cómo hacer, no qué datos)                │
│  • discovery por descripción ("Use when…") — OpenCode nativo      │
│  • workflow estandarizado: [contexto→fases→síntesis→audit] (CE T21)│
│  • redacción: Match-the-Form-to-the-Failure + ejemplos reales (C9) │
│  • meta-skills: verificar, compactar, context-doctor, mantener-mem │
├────────────────────────────────────────────────────────────────────┤
│  HERRAMIENTAS  (acción atómica sobre el mundo)                     │
│  • OpenCode nativo: read/edit/shell/glob/grep/webfetch/subagent    │
│  • reglas duras: payloads grandes por streams, no por mensajes (L19)│
│  • contenido externo → validador R9 antes de entrar al contexto    │
├────────────────────────────────────────────────────────────────────┤
│  RUTINAS DETERMINISTAS  (scripts propios, reproducibles)           │
│  • validador de contexto externo (R9)                              │
│  • compactador por capas con informe de preservación (R4)          │
│  • auditor de presupuesto (context-doctor, R6)                     │
│  • pipeline de evaluación: baseline→minibatch→full + artefactos    │
│  • (Fase 3/4: medir contra Ollama local; nada de repos ajeno)      │
├────────────────────────────────────────────────────────────────────┤
│  WORKFLOWS  (secuencias de agentes+skills+rutinas por tarea tipo)  │
│  • investigación: triaje → brief → subagente → handoff (R5) → gate │
│  • análisis de datos: brief → ejecución → verification (R2) → informe│
│  • evolución de arquitectura: fase acotada → síntesis → ROADMAP    │
├────────────────────────────────────────────────────────────────────┤
│  MEMORIA  (qué recordar, 4 clases × 5 niveles)                     │
│  • clases: episódica (benchmarks/) · semántica (reports/) ·        │
│    procedural (skills) · metacognitiva (ROADMAP/history)           │
│  • niveles: ventana → sesión → decisión versionada → skills → refs │
│  • consolidación por criterios (R8) · ledger = ROADMAP (C7)        │
├────────────────────────────────────────────────────────────────────┤
│  CONTEXTO  (lo que entra a la ventana, por llamada)                │
│  • manifest por skill: budget + capas + prioridad + orden (R3)     │
│  • capas: system (nunca compacta) > protocol > context > working   │
│    > history (primera en compactar)                                │
│  • presupuesto: 85% efectivo de la ventana servida; umbral 80%     │
│  • recuperación: primario + fallback + fuente/confianza (R7)       │
└────────────────────────────────────────────────────────────────────┘
```

**Transferencias entre agentes/modelos/clústeres** (transversal): el
transporte es siempre **artefacto modelo-agnóstico** (brief/handoff R5,
informe con secciones fijas, JSON cuando importe), nunca estado interno;
entre nodos se mueven `reports/`+estado (L18 checkpoint≠workspace), no el
entorno; un teacher frontier opcional puede **redactar** candidatos (D5),
nunca entrar en el bucle de ejecución local (H19).

## 7. Rechazos transversales (consenso de 3+ repos o sobrecosto)

- **Pseudociencia empaquetada:** neural field theory, attractors, quantum
  semantics, meta-recursion, "field orchestration" (CE estadios 4–5;
  sobre-afirmación de citas en `00_EVIDENCE`) → no son mecanismos.
- **Multi-modelo como infraestructura:** councils (slim D7), routers
  multi-provider, MemFS-cloud/teleport (letta) → un solo modelo local.
- **Mecanismos de host:** plugins/hooks ejecutables, telemetry, jobs
  paralelas, channels → fuera de alcance y fuera de restricción.
- **Tablas de ventanas 16K/128K/200K** (CE) → obsoletas para nosotros;
  reemplazar por 131 072 servidos (H8).
- **CLAUDE.md "Cognitive OS" de CE como instrucciones adoptables** →
  material de estudio; sus protocolos ya están cubiertos por C2/C6/H11.

## 8. Limitaciones de la síntesis

- Solo lectura estática: el "código verificable" (CE `recursive_context.py`,
  dspy, letta) se audita por inspección, no por ejecución.
- Letta (L1–L20) y dspy (D1–D19) son de sesiones 2b.1/2b.2; aquí se citan
  sus transferibles, no se releen.
- Ningún coste de tokens está medido: la Fase 3 lo hace (micro-test
  determinista, 5+ réplicas, varianza como métrica).
- H8 (131 K cabe en 24 GB) y H9 (calidad a escala larga) siguen pendientes:
  condicionan cualquier presupuesto absoluto (los relativos —85% efectivo,
  umbral 80%— no).
