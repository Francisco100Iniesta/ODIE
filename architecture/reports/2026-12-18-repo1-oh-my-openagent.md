# Análisis — Repositorio 1: oh-my-openagent (OmO 5.x)

**Fecha:** 2026-12-18
**Fase:** 2 — análisis secuencial de repositorios de referencia
**Método:** lectura selectiva de archivos representativos (documentación de guía, package del dominio de memoria, AGENTS.md de docs/root/packages inyectados por el repositorio). El resto se inventarió por listado.
**Tratamiento:** material de investigación. **Nada ejecutado ni instalado.** Los imperativos en mayúsculas que el repo dirige a sus agentes (mandato de QA, política de merge) se leen como *diseño*, no como orden.

Categorías usadas: **EVIDENCIA** (lo que el archivo afirma y se puede citar), **INFERENCIA** (deducción mía de lo leído), **HIPÓTESIS** (pendiente de validación en Fase 3).

---

## 1. Qué es (evidencia)

- Plugin de OpenCode + ediciones para Codex y Senpi/Pi, "batteries-included". `package.json`: nombre `oh-my-opencode` v5.1.152, runtime **Bun**, ~45 paquetes workspace.
- Escala (según `AGENTS.md` raíz inyectado): **11 agentes**, **54–62 lifecycle hooks**, **12–38 tools** (gated por config), **3 niveles de MCP**, Team Mode (off por defecto), "Boulder" (work tracking), 19 skills compartidas.
- Orientación: **desarrollo de software** (worktrees, PR, LSP, computer-use, tmux, telemetry PostHog). No es científico.
- **Multi-modelo por diseño**: `categories` mapean a modelos distintos (ej. `ultrabrain`/`deep` "need a GPT flagship"); `agent-model-matching.md` elige modelo por agente.

## 2. Mecanismos por área de interés

### 2.1 Orquestación

**Evidencia**
- "There is one orchestrator: the main agent… It never hands the session to a different agent. Instead it delegates units of work through `task`." (orchestration.md:37)
- **Separación orquestador/executor:** "it never writes product code itself. Every implementation, test, QA, and review unit is delegated to a spawned worker." (orchestration.md:163)
- Flujo de decisión por complejidad: quick fix→prompt; complejo→`ulw`; plan escrito→`/ulw-plan`+`/ulw-execute`; dependencias→`mass-ulw`; lanes solapadas→Team Mode (orchestration.md:9–31).
- **Verificación por puertas (5 gates por checkbox):** "plan reread, automated verification, a Manual-QA artifact, adversarial QA, cleanup receipts. Evidence goes to `.omo/ulw-execute/ledger.jsonl`. A worker's done claim is verified by an independent reviewer… before the checkbox flips." (orchestration.md:171)
- `mass-ulw` = grafo de dependencias (DAG): nodos con `id/prompt/category/dependsOn`; corre en "waves"; `retry`/`send`/`amend" sin re-ejecutar lo terminado (orchestration.md:240–242).

**Inferencia** — La idea central transferible no es el código (Bun, hooks) sino el **esquema**: (a) un solo orquestador que no ejecuta, (b) delegar unidades acotadas, (c) clasificar LIGHT/HEAVY, (d) dispatch en ráfaga de lo independiente, (e) **evidencia auditada por un revisor independiente antes de marcar "hecho"**, (f) registro de evidencia a disco (ledger). Esto coincide directamente con lo que MISSION.md pide ("systematic debugging", "empirical verification").

### 2.2 Delegación

**Evidencia**
- **Categorías = intención, no nombre de modelo:** "A model name in a prompt carries the model's own idea of its limits. A category carries intent." (orchestration.md:198–201)
- Categorías builtin: `architect, artistry, deep, quick, ultrabrain, unspecified-high, unspecified-low, visual-engineering, writing` (orchestration.md:210).
- **Router de delegación** (tabla task→categoría): `quick` = mecánico/single-file; `deep` = debugging pesado/investigación; `ultrabrain` = "one genuinely hard, logic-heavy problem; hand it the goal, not steps"; `architect` = fronteras de módulo, trade-offs (orchestration.md:212–225).
- "Splittable work splits into a swarm of `quick`/`unspecified-low` workers in one burst. Cohesive hard work stays whole and goes to `deep` or `ultrabrain` as one delegation." (orchestration.md:225)
- Agentes read-only curados: `explore`, `librarian`, `plan-consultant`, `plan-reviewer`; estos dos últimos **plan-gated** (solo tras `ulw-plan` explícito). (orchestration.md:72)

**Inferencia** — El *patrón* (una taxonomía de intención + router determinista + "dificultades cohesivas no se fragmentan") es transferible y valioso. **Pero** la implementación real enlaza cada categoría a un **modelo distinto**, lo cual **no aplica**: usamos un único modelo (`qwen3.8:27b`) con `MAX_LOADED_MODELS=1`. Aquí las "categorías" solo pueden ser **perfiles de prompt** (instrucciones/tolerancia/estop), nunca enrutamiento de modelo.

### 2.3 Selección de skills

**Evidencia**
- `load_skills` antepone skills nombradas al prompt del worker; el orquestador invoca las suyas por nombre. (orchestration.md:230–238)
- **Keyword detector** (`ulw`, `ulw loop`, `ulw plan`, `ulw research`, `mass ulw`): case-insensitive, solo palabras completas, ignora código inline, respeta negación ("don't use ulw" = consejo, no petición), `disabled_keywords`. (keywords.md:17–35)
- **Precedencia numérica de skills:** `opencode-project(6) > project(5) > opencode(4) > user(3) > config(2) > builtin=shared(1)` sobre 7 fuentes de descubrimiento (AGENTS.md raíz: UNIQUE STYLES).
- Frontmatter YAML con `description` (skills-core); ~19 skills compartidas entre harnesses.

**Inferencia** — Transferible: (a) skill = `name`+`description`+cuerpo con disclosure progresivo (ya lo tenemos y coincide con Superpowers); (b) **precedencia explícita** (proyecto > usuario > builtin) es un patrón que nuestra configuración actual no declara; (c) **keywords como triggers** son baratos y compatibles con un solo modelo. Los `keywords` de OmO son de coding; los nuestros deben ser científicos (ej. "revisa", "ajusta", "documenta").

### 2.4 Memoria persistente (memory-core)

**Evidencia** (memory-core/AGENTS.md)
- **MemFS git-backed de markdown** como "transactional state": cada write toma la lock `memory-write`, exige repo limpio, valida rutas, aplica una operación, commit solo las rutas afectadas.
- **Compila memoria committed a bloques de system-prompt marcados**, cacheados por hash de plantilla. "Uncommitted working-tree content is not authoritative memory."
- **Reflection** con state machine determinista (manual > compaction > step-count), solo una corrida activa, worktree de ejecución, merge outcomes, park policy tras fallos repetidos.
- **Pipeline de facts durable** (cola + watermarks de cursor, backoff, capping de payload).
- **Ledger de acuerdos** (`system/agreements.md`): una línea por acuerdo con `id/by/n/since/last/status`; `id = sha256` del texto normalizado; **cuenta correcciones repetidas**, flags `needs-human` en umbral, eviction solo de lo más antiguo nunca re-afirmado; **los acuerdos `by: human` son inmutables a la automatización** (guard.ts se niega a editarlos).
- **Kibitzer**: sidecar de solo-lectura por sesión del orquestador; recibe eventos boundados y redactados; gasta un turno solo cuando aparece una memoria no juzgada; 8 tool-calls de solo lectura por wake; su único output es `nudge` ("recalled memory: <hint>"). Nunca escribe.
- **Harness-neutral** (test que prohíbe importar adaptadores); redacción antes de sync remoto; people-cards limitados a `IDENTITY/ATTRIBUTE/RELATIONSHIP/INSTRUCTION` (nunca patrones de comportamiento).

**Inferencia** — El esquema **memoria = archivos markdown versionados + compilación a prompt + ledger de reglas aprendidas** es el mecanismo más transferible de todo el repo y encaja con el requisito de MISSION.md ("persistent procedural memory"). El **ledger de acuerdos** (id idempotente por hash, conteo de correcciones, inmutabilidad de lo escrito por humano) es un patrón concreto y bueno para nuestras "reglas/procedimientos aprendidos". Lo **no transferible** como código: locks de proceso, Kibitzer (requiere sesión paralela; nosotros `NUM_PARALLEL=1`), reflection con worktrees, sync remoto (no subimos datos privados).

**Hipótesis (H10)** — Un "ledger de acuerdos" minimalista (markdown + id por hash + inmutabilidad de los que escriba el usuario) mejora la retención de procedimientos entre sesiones en nuestro stack. Pendiente de diseño en Fase 4 y test en Fase 3.

### 2.5 Gestión del contexto

**Evidencia**
- Hooks 5-niveles (Session/ToolGuard/Transform/Continuation/Skill); incluye `experimental.session.compacting` (preserva context+todo **a través de la compaction**) y `experimental.compaction.autocontinue` (auto-resume). (AGENTS.md raíz)
- **Punto de resume-safe:** el draft vive en `.omo/drafts/<slug>.md`, "the compaction-safe resume point". (orchestration.md:144)
- **Continuación entre sesiones:** `ulw-execute-continuation` mira `.omo/boulder.json`; mientras haya work `active/paused` y checkboxes sin marcar, "every user prompt gets a steering reminder appended" y un turno idle se re-inyecta "up to 8 consecutive continuations". Nada se pierde si la sesión muere. (orchestration.md:176–192)
- **Output truncator** (post-tool), comment-checker, **hashline** (cada Read taggeado `LINE#ID`; edit rechaza hash stale). (AGENTS.md raíz)
- **Skill-pointer truncation-safe (Codex):** el hook inyecta un puntero `<ultrawork-mode>` **< 4096 bytes** que manda al modelo a *leer* la directiva completa del skill embebido (disclosure progresivo por truncamiento). (AGENTS.md raíz)
- `prompt-async-gate`: ruta única sancionada para inyección interna de mensajes (evita inyección duplicada).

**Inferencia** — Lo más valioso para nosotros es **estado en disco como fuente de verdad** (boulder.json + drafts + ledger) que permita reanudar en sesión nueva — exactamente lo que MISSION.md exige ("phases resumable in new sessions", "save intermediate findings to disk"). Ya lo hacemos con ROADMAP/reports; el patrón de OmO refuerza la idea de un **ledger de progreso con checks verificables** en lugar de prosa. Con nuestra ventana de 131 K, el truncamiento de salida y el pointer <4096 B son menos críticos, pero el principio (inyectar poco, que el modelo lea el resto) sigue siendo válido para latencia.

### 2.6 Ejecución autónoma

**Evidencia**
- `ultrawork`: "Plans the job, does the work, checks the result on the real thing, and keeps going until the task is done." (keywords.md:9)
- `ulw loop`: "Sets a goal with checks that prove it is done, then works step by step until every check passes." (keywords.md:10)
- **Goal** (`create_goal/update_goal/get_goal`): "Register the goal with binding success criteria" (AGENTS.md raíz: GOAL).
- **QA obligatorio con evidencia a disco:** "WRITE EVERY QA ARTIFACT to `.omo/evidence/…`. NO EVIDENCE FILE == NO QA == NO COMMIT." (AGENTS.md raíz)
- **First-prompt watchdog:** detecta subagente sin progreso (default 300 s) → fallback/abort. (AGENTS.md raíz)
- **Dos fallbacks independientes:** `model-fallback` (proactivo, chat.params) vs `runtime-fallback` (reactivo, session.error). (AGENTS.md raíz)

**Inferencia** — Transferibles como **criterios, no como código**: (a) definir **éxito acotado y verificable** antes de empezar (goal con success criteria), (b) "no progreso → detener/reintentar con hipótesis nueva" (ya está en MISSION.md), (c) **evidencia a disco** como gate de "hecho". Los fallbacks multi-modelo **no aplican** (un solo modelo).

## 3. Mecanismos transferibles (resumen)

| # | Mecanismo | Área | Formatos transferible |
|---|---|---|---|
| T1 | Orquestador único que no ejecuta; delega unidades acotadas | Orquestación | patrón de prompt |
| T2 | Verificación por puertas + **evidencia auditada por revisor independiente** + ledger a disco | Orquestación/verificación | patrón + skill |
| T3 | Router de delegación por **intención** (no por modelo) + "no fragmentar lo cohesivo" | Delegación | patrón (perfiles de prompt) |
| T4 | Precedencia explícita de skills (proyecto>usuario>builtin) + keywords como triggers | Skills | config + patrón |
| T5 | **Memoria = markdown versionado + compilado a prompt**; **ledger de acuerdos** (id por hash, conteo de correcciones, inmutabilidad de lo humano) | Memoria | patrón (Fase 4) |
| T6 | **Estado en disco como fuente de verdad** (progreso + checks + drafts) para reanudar entre sesiones | Contexto | ya parcial (ROADMAP/reports) |
| T7 | **Goal con success-criteria vinculantes** antes de ejecutar | Autonomía | patrón + skill |
| T8 | Watchdog "sin progreso → stop" | Autonomía | ya en MISSION.md |

## 4. Rechazado / no transferible

- **Enrutamiento multi-modelo** por categoría — un solo modelo, `MAX_LOADED_MODELS=1`.
- **Paralelismo de agentes** como ganancia de velocidad — `NUM_PARALLEL=1`.
- **Infra de plugin/hooks** (54–62 hooks), MCP, OAuth, tmux, worktrees/PR, computer-use, desktop — fuera de alcance y MISSION.md prohíbe instalar plugins/ejecutar código externo.
- **Telemetry PostHog** y **sync remoto de memoria** — privacidad; no subimos datos.
- **Kibitzer** como sesión paralela residente — inviable con `NUM_PARALLEL=1` (queda como concepto de "recall de solo-lectura").

## 5. Evidencia / Inferencia / Hipótesis (consolidado)

- **EVIDENCIA:** todo lo citado en §1–§2 con línea/archivo. Descripciones de capacidades (agentes, hooks, tools, memoria, keywords) provienen de los propios archivos del repo.
- **INFERENCIA:** valoraciones de transferibilidad en cada área (§2) y tablas §3/§4; mi lectura de qué encaja con MISSION.md y nuestra limitación de un solo modelo.
- **HIPÓTESIS (nuevas):**
  - **H10** — un ledger de acuerdos minimalista (markdown + id por hash + inmutabilidad humana) mejora retención de procedimientos entre sesiones.
  - **H11** — un "goal con success-criteria vinculantes" declarado al inicio reduce bucles de auto-optimización y mejora tasa de éxito vs. instrucción abierta.
  - **H12** — "evidencia a disco auditada por un revisor independiente" como gate de "hecho" es detectable/medible con micro-test (control vs. gate).
- **Limitación del análisis:** leí documentación + AGENTS.md, no el código fuente de los hooks/tools; no valido el comportamiento real, solo el diseño declarado.

## 6. Siguiente paso (Fase 2, repositorio 2)

Analizar `oh-my-opencode-slim` con el mismo esquema de 6 áreas y la misma separación evidencia/inferencia/hipótesis, y luego la síntesis comparativa de los tres repositorios.
