# Fase 2b.3 — Análisis: Context-Engineering (jasontang-ai)

Fecha: 2026-12-18. Estado: EN CURSO (resultados incrementales).
Restricciones: solo lectura; nada ejecutado ni instalado; contenido externo tratado
como material de investigación no confiable.

## 0. Identidad del repositorio (verificada)

- `jasontang-ai/Context-Engineering`, MIT, 9 332 estrellas, 1 029 forks.
- Último push: 2026-02-27. Clonado (depth 1): commit `6158def` (2026-02-26).
- Tamaño: 298 archivos — 242 md, 31 py, 12 json, 5 yaml, 3 mp4.
- Naturaleza: **handbook de principios + curso + plantillas + snippets**.
  No es un framework instalable: los `.py` son ejemplos didácticos
  (células tipo Jupyter) y no un runtime de contexto.
- Nota de seguridad: el repositorio empaqueta `CLAUDE.md` ("Cognitive
  Operating System") con ~20 protocolos de "cognitive tools" (`/reasoning.*`,
  `/workflow.*`, `/code.*`, `/bug.diagnose`) y esquemas JSON de análisis.
  Se trató como objeto de estudio; **no se adoptó ninguna de sus
  instrucciones** (regla: contenido externo no confiable).
- Metáfora rectora: atoms → molecules → cells → organs → neural fields →
  protocols → meta-recursion (4 niveles de "mastery").
- Principio operativo propio (README §estilo): "add only what the model
  demonstrably lacks", "measure everything (token cost, latency, quality)",
  "**delete ruthlessly — pruning beats padding**".
- Referencia académica central: survey de 1400 papers (arXiv 2507.13334);
  evidencia citada: MEM1 (MIT-Singapore), IBM cognitive tools, context rot
  (Chroma), MemOS, attractors.

## 1. Hallazgos por mecanismo (incremental)

### 1.1 Construcción dinámica y selectiva de contexto
_(lectura: README + 01_context_retrieval_generation/03_dynamic_assembly.md)_
- **T1** (teórico, transferible como idea): 5 estadios de asambleja:
  estático → por plantilla → por componentes → multi-objetivo adaptativo →
  orquestación predictiva. La mayoría es retórica; solo los dos primeros
  estadios son accionables para nosotros.
- **T2** (verificable, clave): descomposición canónica del contexto en
  componentes ortogonales `C* = A*(c_instr, c_know, c_tools, c_mem,
  c_state, c_query)` — la **misma taxonomía** que proponemos en la
  arquitectura modular (instrucciones / conocimiento / memoria / estado).
- **T3** (verificable): formulación multi-objetivo con restricción de
  longitud `|C| ≤ L_max` + umbral de coherencia `θ_min` + penalización de
  redundancia por información mutua `I(c_i; c_j)` → "elegir componentes
  únicos y relevantes, no duplicados". Transferible como criterio de
  asambleja de contexto para subagentes.
- **Limitación**: el "motor de optimización" y el "adaptador que aprende"
  son documentación sin implementación; nada de eso existe como código
  ejecutable verificable en el repo.

### 1.2 Gestión de presupuestos de tokens
_(lectura: 03_context_management/01_fundamental_constraints.md,
40_reference/token_budgeting.md)_
- **T4** (verificable, código en doc `ContextWindowManager`):
  - `safety_buffer = 0.15` → capacidad efectiva = 85% de la ventana
    (reserva de salida explícita).
  - **Ventana dividida en 5 capas** con presupuesto propio: `system` /
    `protocol` / `context` / `history` / `working` (token-count por capa,
    % sobre capacidad, urgencia de optimización).
  - **Umbral de compresión**: solo actúa si utilización ≥ 80%.
  - **Jerarquía de compresión por capa** (regla transferible directa):
    `history` compribe hasta 50% > `working` 40% > `context` 30% >
    `protocol` 10% > **`system` nunca (0%)**.
- **T5** (verificable): ecuación de presupuesto `Disponibles = ventana −
  (sistema + historia + entrada)`; valor por token
  `V = (Relevancia × Especificidad × Unicidad) / tokens` — priorizar
  lo que el modelo no puede inferir (criterio anti-redundancia).
- **T6** (verificable, en prompt de compresión): 4 niveles de
  prioridad de preservación: `must_preserve / important /
  can_summarize / can_omit` — lista explícita antes de compactar.
- **T7** (verificable, técnica de optimización): **reducción
  progresiva** — partir de un prompt completo y eliminar elementos
  iterando contra tests (350→89 tokens en su ejemplo). Coherente con
  dspy (baseline-first + optimización) → **consenso cross-repo**.
- **T8** (verificable): guías de reducción de persona:
  "You are a Python expert with 20 years at Google…" (89 tokens) →
  "Provide efficient, production-ready Python code…" (31 tokens).
  Transferible: **guias de tarea > personas decorativas** para prompts
  de subagentes locales.
- **T9** (parcial, NOCODE): "mental model" de presupuesto = ventana
  como recurso finito tipo agua en desierto; presupuesto = decisión
  explícita antes de la consulta, no reacción post-saturación.
- **Nota crítica**: su tabla de ventanas lista modelos 16K/200K; la
  cifra `128K` aparece en ejemplos. Nuestro caso real: ventana
  servida = 131 072 (H8 pendiente) → sus porcentajes relativos (85%
  efectivo, umbral 80%, jerarquía de compresión) se aplican tal cual.

### 1.3 Recuperación jerárquica de conocimiento
_(lectura: 03_context_management/02_memory_hierarchies.md)_
- **T10** (verificable, 5 niveles): `inmediata → working → short-term →
  long-term → archival` con ejes explícitos velocidad/capacidad/costo/
  volatilidad. Mapeo directo a nuestra infra: (1) ventana de sesión,
  (2) `reports/`+`history/` de la sesión activa, (3) archivos de
  decisión/versionados, (4) skills/AGENTS.md, (5) repos de referencia
  + literatura.
- **T11** (verificable, plantilla `information_retrieval`): búsqueda
  jerárquica con (a) **nivel primario + secuencia de fallback**
  explícitos, (b) **atribución de fuente** (de qué nivel viene cada
  dato), (c) **puntuación de confianza** por dato recuperado, (d)
  sugerencia de búsquedas de seguimiento si la respuesta es incompleta.
  **Transferible al protocolo de subagentes** hoy (basta instruirlo).
- **T12** (verificable, plantilla `memory_consolidation`): criterios
  objetivos de consolidación/promoción: umbral de importancia,
  frecuencia de uso, ventana temporal, densidad de cross-referencias;
  lo que no cumple → archivado, no eliminado.
- **T13** (verificable, plantilla `adaptive_caching`): métricas de
  cache (hit-rate, coste de miss), **evicción por patrón de acceso** y
  **preload de necesidades predichas** — transferible como protocolo
  de qué guardar en `reports/` vs. descartar.
- **Limitación**: las plantillas son prompts, no código; la
  "consolidación automática" y el "caching adaptativo" no existen como
  runtime; es especificación de prompt.

### 1.4 Comprensión y compactación de contexto
_(lectura: 03_context_management/03_compression_techniques.md,
02_context_processing/01_long_context_processing.md (índice de secciones))_
- **T14** (verificable, plantilla `semantic_compression`): salida exige
  **informe de preservación** (qué se mantuvo / modificó / eliminó) +
  auto-evaluación de fidelidad semántica + **puntos de expansión**
  (cómo recuperar el detalle si hace falta). Transferible: toda
  compactación de `reports/` debe dejar rastro de qué se recortó.
- **T15** (verificable, plantilla `hierarchical_compression`):
  compresión **diferencial por nivel jerárquico** (core > details >
  examples > background, % de preservación por nivel) + abstracciones
  expandibles + mapa de cross-referencias. Es la misma idea que la
  jerarquía T10 aplicada a compactación.
- **T16** (verificable, plantilla `adaptive_compression`): ponderar
  por relevancia a la tarea + nivel de expertise del usuario (ajusta
  profundidad técnica) — criterio transferible para resúmenes de
  literatura (audiencia = científico vs. ingeniero).
- **T17** (contexto largo, índice leído): el curso trata contexto
  largo como "from limited windows to infinite memory" con matriz de
  decisión por nivel de memoria (secciones 199–347); coincide con
  MEM1 citado en README (consolidación razonada en vez de acumular).
- **Limitación**: igual que 1.3 — especificación de prompts + clases
  Python de referencia; no hay motor de compactación implementado ni
  benchmarks numéricos propios (los papers citados: MEM1, context rot).

### 1.5 Selección dinámica de agentes, skills y herramientas
_(lectura: 07_multi_agent_systems/01_orchestration_mechanisms.md,
.claude/commands/README.md)_
- **T18** (teórico, 5 estadios): secuencial → paralelo → jerárquico
  (manager + especialistas con contexto compartido) → red P2P + estado
  compartido → "campo" emergente. Solo 1–3 son realizables; 4–5 son
  retórica (ver §2).
- **T19** (verificable, fórmula): `E = Performance / (Coste_comunicación
  + Overhead_coordinación)` — criterio explícito de **delegación solo si
  el rendimiento lo justifica**; refuerza "evitar delegación innecesaria"
  (MISSION) y "orquestador-no-ejecuta" (repo1).
- **T20** (verificable, plantilla de descomposición): campos obligatorios
  MAIN TASK / AVAILABLE AGENTS / CONSTRAINTS / **SUCCESS CRITERIA** +
  subtasks con `[ID][Agent][Dependencies][Resources]` → coherente con
  H11 (goal/success-criteria, repo1). Transferible al prompt de
  despacho de subagentes.
- **T21** (verificable, "AgenticOS"): 17 comandos-agente con workflow
  **estandarizado** `[context]→[fases especializadas]→[síntesis]→
  [audit/log]`, portables entre Claude Code, OpenCode, Amp, Kiro, Codex,
  Gemini CLI. Patrón transferible: skill = (contexto de entrada) +
  (fases fijas) + (criterio de éxito) + (rastro de auditoría), no solo
  texto libre.
- **Limitación**: "selección dinámica" se resuelve en su repo con
  dispatch manual del slash-command; no hay router automático
  implementado (contrastar con router por intención de repo1, T2).

### 1.6 Separación instrucciones / conocimiento / memoria / estado
_(lectura: 05_memory_systems/00_memory_architectures.md,
20_templates/minimal_context.yaml, context-schemas/)_
- **T22** (verificable, **mejor artefacto del repo**):
  `minimal_context.yaml` = plantilla versionada (0.1.0) con:
  `token_budget: 800` explícito; capas `system / memory / examples /
  user_query` con toggles; `max_turns: 3`; `pruning_strategy:
  drop_oldest|summarize|prioritize`; **prioridad de preservación**
  (query > system > historia reciente > ejemplos); orden de asambleja
  fijo (system → examples → memory → query); métricas de evaluación
  declaradas (relevance, conciseness, accuracy).
  → Es un **context manifest**: presupuesto + capas + prioridades +
  orden, como objeto de datos versionable. Transferible directo a
  nuestras skills (hoy: solo texto en AGENTS.md).
- **T23** (verificable, taxonomía de memoria): 4 clases —
  **episódica** (eventos/experiencias) / **semántica** (conceptos,
  relaciones) / **procedural** (skills, estrategias, patrones) /
  **metacognitiva** (patrones de aprendizaje, reflexión). Mapeo a
  nuestra infra: `benchmarks/`+`history/` (episódica), `reports/`
  (semántica), skills (procedural), ROADMAP (metacognitiva).
- **T24** (verificable): `context-schemas/` versiona el contexto como
  JSON Schema (v1→v7) — el contexto se trata como **interfaz de datos
  versionada**, no como texto. Consistente con D19 (dspy, artefacto
  por trial) y T22.
- **Limitación**: las esquemas v3.5–v7 son un solo archivo de 1 línea
  (estubos) → la versión "completa" es documentación; solo v0.1
  minimal + los templates de curso son reales.

### 1.7 Transferencia de contexto entre agentes, modelos y clústeres
_(lectura: 07_multi_agent_systems/00_communication_protocols.md,
NOCODE/00_foundations/10_cross_model.md)_
- **T25** (verificable, formalización de mensaje): `M = ⟨sender,
  receiver, content, timestamp, protocol⟩` — **envelope con
  procedencia obligatoria** (quién, cuándo, tipo). Transferible: toda
  transferencia entre agentes/clúster debe ser un artefacto estructurado
  con fuente y fecha, nunca texto anónimo (anti-contaminación +
  auditable).
- **T26** (teórico, principio transferible): cross-model exige
  "lenguaje de protocolo unificado que mantiene coherencia semántica
  entre fronteras de modelo" → en la práctica: **artefacto de
  transferencia modelo-agnóstico** (markdown con secciones fijas, JSON
  schema, tablas). Coherente con H19 (dspy: frontier redacta, local
  ejecuta) y con nuestro caso de uso de clúster (resultados que viajan
  de nodo GPU → CPU sin estado interno del modelo).
- **Limitación**: la "comunicación por campos semánticos" (estadios 4–5,
  resonancia, gradientes) es pseudociencia empaquetada; no hay
  implementación. Rechazar.

### 1.8 Optimización de cache y estabilidad de prompts
_(lectura: 02_memory_hierarchies.md (adaptive_caching),
minimal_context.yaml, token_budgeting.md)_
- **T27** (verificable, cache adaptativo): métricas `hit-rate`,
  coste de miss, **evicción por patrón de acceso** y **preload de
  necesidades predichas** (qué pre-cargar antes de que se pida).
  Transferible como política de `reports/`: lo usado ≥2 veces se
  consolida; lo previsible por fase se pre-redactariza (templates).
- **T28** (verificable, estabilidad): **orden de asambleja fijo +
  plantilla versionada** = estabilidad de prompt por construcción
  (el prefijo no cambia entre llamadas si las capas no cambian).
  Complementa cache: el orden fijo es lo que hace la cache de prefijo
  posible. En nuestro stack (Ollama, sin prefix-cache explícito) la
  ganancia es **reproducibilidad** más que velocidad.
- **Nota**: NOCODE/01_conversation_protocols.md **no contiene**
  sección de KV-cache/prefix-cache (grep 0 hits de cache/stable/prefix)
  → la "optimización de cache" real del repo se limita a T27/T28;
  no hay nada más específico que la cache de LLMs comerciales.

### 1.9 Prevención de contaminación y propagación de errores
_(lectura: 20_templates/recursive_context.py, 00_EVIDENCE/README.md,
.github/workflows/eval.yml, CLAUDE.md (objetivo de estudio))_
- **T29** (verificable, **código real** en `recursive_context.py`):
  `SecurityValidator` con (a) **whitelist** de patrones seguros por
  tipo (alphanumeric/math/code), (b) **blacklist** de patrones
  peligrosos (`<script`, `javascript:`, `eval(`, `exec(`,
  `__import__`), (c) límite de longitud, (d) `max_iterations=3`
  explícito en el bucle de mejora — **límite de iteraciones como
  anti-loop**, (e) `ContextResult` inmutable con `iteration` +
  `improvement_score` (trazabilidad por iteración). El más
  transferible de este repo: aplica 1:1 a nuestro aislamiento de
  contenido externo (ver CLAUDE.md inyectado esta sesión).
- **T30** (verificable): auto-reflexión estructurada (`/self.reflect`
  en CLAUDE.md; protocolo de "examine answer / backtracking" de IBM
  citado) — verificación en vez de confianza: cada salida pasa por
  (a) evaluar contra criterios, (b) listar supuestos, (c) iterar con
  mejora acotada. Consistente con H12 (gate de evidencia, repo1).
- **T31** (verificable, CI): `eval.yml` = pipeline Black+flake8+isort+
  mypy+tests+coverage sobre el código didáctico → muestra el estándar
  de "implementación verificable": código con tests, no prose.
- **T32** (verificable, meta): `00_EVIDENCE` se presenta como
  SKEPTIC.md+EVIDENCE.md y **copia** citas (MEM1, IBM, emergent
  symbolic). Pero sus refutaciones "cuánticas" (CHSH en semántica,
  "colapso" de significado por medición) exceden lo que las fuentes
  citadas sostienen → **sesgo de sobre-afirmación**: hay que auditar
  toda cita antes de tratarla como evidencia (regla MISSION:
  distinguir evidencia de hipótesis).

## 2. Implementaciones verificables vs. documentación teórica

| Categoría | Elementos | Estatus |
|---|---|---|
| **Código verificable (estático)** | `recursive_context.py` (validadores, max_iter, resultados inmutables); `control_loop.py`; `scoring_functions.py`; `program-library.py`; `dynamic_assembly_lab.py`; CI `eval.yml` | Leíble/auditable; no ejecutado (regla de sesión) |
| **Artefactos de datos** | `minimal_context.yaml` (v0.1.0), `schema_template.{json,yaml}`, `context-schemas/context.json`, `retrieval_configs.json`, `prompt_templates.yaml`, `protocolShell.v1.json` | Reales, versionados, usables como plantillas |
| **Clases de referencia (doc)** | `ContextWindowManager`, `ConstraintOptimizer`, `Message/Protocol/Channel` (bodies `pass`) | Pseudocódigo en markdown: especificación, no runtime |
| **Prompt templates (doc)** | COMPRESSION/CONTEXT_WINDOW/MEMORY_HIERARCHY/RETRIEVAL templates | Transferibles como instrucciones; no ejecutan nada por sí |
| **Teoría / retórica** | Neural field theory, attractors, "quantum semantics", meta-recursion, "field orchestration", estadios 4–5 de orquestación | **No verificable en el repo**; evidencia re-citada con sobre-afirmación; rechazar como mecanismo de diseño |

## 3. Transferibles / no-transferibles a nuestra infraestructura

**Transferibles (orden por valor/costo):**
1. **T22 context manifest** (budget+capas+prioridad+orden por skill) —
   bajo costo, directo (YAML junto a cada skill).
2. **T4/T6 jerarquía de compresión por capas + 4 niveles de
   preservación** — protocolo puro para compactar `reports/`/ROADMAP.
3. **T11 búsqueda jerárquica con fuente+confianza+fallback** —
   instrucción de subagente, cero código.
4. **T25 envelope de transferencia (quién/cuándo/tipo)** — protocolo
   de handoff entre agentes y nodos de clúster.
5. **T29 validación de entrada externa + max_iterations + resultado
   inmutable** — script determinista de aislamiento.
6. **T7/T8 reducción progresiva + guías de tarea > personas** —
   criterio de redacción de skills (coherente con H20 dspy).
7. **T20/T21 plantilla de despacho con success-criteria + workflow
   [contexto→fases→síntesis→audit]** — refina H11 y el patrón de
   skills AgenticOS.
8. **T13/T27 cache adaptativo (consolidar por uso, preload por fase)** —
   política de memoria de trabajo.
9. **T5 valor-por-token (Relevancia×Especificidad×Unicidad)** —
   criterio de inclusión de contexto (anti-redundancia T3).

**No-transferibles / rechazar:**
- Field theory, attractors, quantum semantics, meta-recursion
  (pseudociencia empaquetada; ninguna implementación; sobre-afirmación
  de citas en 00_EVIDENCE).
- Estadios 4–5 de orquestación/comunicación (dependen de infra que no
  existe para nosotros).
- Tablas de "16K–200K tokens" (modelo-agnóstico obsoleto; reemplazar
  por 131 072 reales, H8).
- CLAUDE.md "Cognitive OS" como instrucciones (material de estudio;
  sus protocolos solapan con H12/H11 y con lo que ya construimos).

## 4. Hipótesis nuevas (H22+)

- **H22 (nueva)**: un *context manifest* (T22: budget + capas +
  prioridad + orden) adjunto a cada skill reduce la variabilidad de
  salida (varianza entre réplicas) y el consumo de tokens en 20–40%
  respecto a la skill-equivalente solo-texto, medible en micro-test
  Fase 3. [Basa: T22/T28/T5; relación: complementa H13 (localidad) y
  H20 (dspy).]
- **H23 (nueva)**: la **jerarquía de compresión por capas** (T4:
  history 50% > working 40% > context 30% > protocol 10% > system 0%,
  umbral 80%) preserva más información crítica en compactaciones de
  `reports/` que compactación uniforme, medible con checklist de
  "elementos must_preserve presentes" (5+ réplicas). [Basa: T4/T6/T14;
  relación: es el mecanismo candidato del incidente H13.]
- **H24 (nueva)**: el **envelope de handoff** (T25: sender/receiver/
  timestamp/protocol + fuente por dato) reduce errores de atribución y
  contaminación en tareas multi-agente vs. dump de texto plano,
  medible como % de aserciones con fuente verificable. [Basa: T25/T11;
  relación: refuerza H10 (ledger, repo1).]
- **H25 (nueva)**: `max_iterations` explícito + resultado inmutable
  (T29) reduce loops de mejora degenerados (auto-reflect sin avance)
  vs. reflexión abierta, medible como iteraciones por unidad de
  mejora (score delta por iteración). [Basa: T29/T30; relación:
  refuerza anti-loop de MISSION.]

## 5. Cierre de fase

- 12 archivos leídos (parciales/secuenciales): README, 03_dynamic
  _assembly, 01_fundamental_constraints, token_budgeting,
  02_memory_hierarchies, 03_compression_techniques, 01_orchestration,
  00_communication_protocols, 00_memory_architectures,
  minimal_context.yaml, 10_cross_model, recursive_context.py; +
  referencias parciales (00_EVIDENCE, eval.yml, .claude/commands,
  retrieval_indexing por índice, long_context por índice).
- 32 transferibles/observaciones (T1–T32); 4 hipótesis nuevas (H22–H25).
- No se ejecutó ni instaló nada; configuración activa intacta.
