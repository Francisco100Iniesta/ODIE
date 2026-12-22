# Análisis — oh-my-opencode-slim (Repositorio 2, Fase 2)

Fecha: 2026-12-18 · Método: lecturas secuenciales y parciales (un archivo a la vez),
hallazgos guardados incrementalmente. Sin ejecutar código del repositorio.
Licencia: (pendiente verificación).

## Identidad

Plugin de OpenCode (TypeScript/Bun) que implementa un "operating model" de agentes
especialistas sobre el runtime del host: orquestador + especialistas, hooks de
ejecución, tools, MCP, skills de instalación y paneles de multiplexer para
visualización de delegación en background.

## Hallazgos (incremental)

### 1. codemap.md (completo, 166 líneas)

Arquitectura en capas:
- `src/index.ts`: composition root — agents, tools, MCP, hooks, task controls, TUI.
- `src/agents/`: fábricas de orquestador y especialistas, incluidas "councillor-<name>"
  dinámicas desde presets de consejo; override de prompt/modelo; asignación de MCP;
  moldeado de permisos.
- `src/hooks/`: la capa más densa de mecanismos (ver §2 cuando se lea):
  - `phase-reminder`: recordatorio inyectado que fuerza las fases del flujo del orquestador.
  - `tool-loop-guard`: detecta llamadas de herramienta byte-idénticas repetidas por sesión;
    aviso correctivo a las 3, bloqueo duro a las 5; exenciones por ciclo de vida de tarea.
  - `absolute-path-rescue`: re-ancla paths absolutos mal adivinados (solo ENOENT,
    candidato único; nunca inventa paths).
  - `search-path-guard`: pre-check de args.path en grep/glob, fail-fast con error accionable.
  - `cache-monitor`: watchdog solo-observación sobre telemetría de caché del provider
    (aviso de prompt-cache busts); nunca muta mensajes.
  - `cache-safe-injection.ts`: inyección solo por cola (tail) de mensaje o mensaje volátil
    final, para mantener prefijo byte-estable de la caché.
  - `foreground-fallback`: fallback de sesión interactiva ante rate-limit/degradación.
- `src/config/`: schema Zod como source of truth, loaders por capas, resolver de presets
  depth-first, `RuntimeConfig` singleton con snapshot del config del host pre-mutación.
- `src/tools/`: task lifecycle (status/cancel/result/revive/wait-for-user), ast-grep,
  smartfetch (fetch/extract/cache pipeline).
- `src/multiplexer/`: SOLO cliente TUI (invariante I1: el server no toca el pane lifecycle);
  backend tmux/zellij/herdr/rex/kitty/wezterm/orca.
- Delegación: "On V2, OpenCode 2.3+ owns native background child execution... The plugin
  registers exact-ID task_status/task_cancel/task_reply and child task_report; it reads host
  sessions on demand, keeps no child-job ledger" → **principio de no-duplicación**: si el host
  ya posee un mecanismo, el plugin lo reusa/observa en vez de construir estado paralelo.
- Feature gates: `resolveFeatureGates` pura — un subsystem deshabilitado NO se construye
  (sin tools, listeners, timers, state files).
- Presets: `/preset` persistido en config; **agent definitions nunca se hot-swap mid-session**;
  en v2 solo campos de inferencia (model/variant/temperature) aplican a hijos NUEVOS; prompts/
  tools/permissions frozen por sesión.
- Skills: permisos proyectados a config de agente/sesión; el host descubre y filtra skills;
  "The plugin does not rewrite <available_skills> in conversation text".

### 2. src/agents/codemap.md (completo, 170 líneas)

Roster de agentes (fábrica por agente): orchestrator, explorer (solo-lectura,
búsqueda/docs), oracle (asesor técnico/review), designer, fixer, observer
(análisis visual, strict read-only), council (síntesis multi-modelo, read-only),
councillor-<name> (dinámicos por preset de consejo).

Hallazgos clave:
- **Prompts por rol, sin duplicar tools**: "Default prompts: Role/workflow guidance
  without duplicating tool catalogs or call syntax; tool descriptions own usage".
  Reforzado por AGENTS.md: "One source of truth for tool instructions — tool usage
  lives in tool descriptions; never restate it in agent prompts."
- **Task-rejection instruction**: a los especialistas se les adjunta la instrucción
  "outside your role" (task-rejection.ts) → mecanismo explícito de rechazo de
  tareas fuera de rol.
- **Delegación**: el orquestador delega por la tool `subagent` del host v2 (parámetro
  `agent`); las descripciones de rol las provee `role-descriptions.ts` y OpenCode las
  renderiza en el roster filtrado por permisos. El prompt del orquestador sostiene
  política de coordinación, NO un directorio de especialistas estándar.
- **Model fallback**: arrays de prioridad `_modelArray`, `inheritModelFrom:
  session|orchestrator`, ForegroundFallbackManager conmutable en runtime ante
  errores de API.
- **Permisos generados**: `allow` solo para tools registradas en esa generación;
  `question`/task tools scoped al primary por defecto ("a parked child question
  has no headless answerer").
- Council: las respuestas de asientos se ensamblan desde los session IDs de la línea
  `Seats:` del orquestador; el council puede inspeccionar evidencia (read/glob/grep)
  pero no escribir/delegar.

Añadidos a la lista de patrones:
- A7: instrucciones de rechazo de rol ("outside your role") inyectadas en especialistas.
- A8: prompts de agente = política de rol/coordinación; mecánica de tools → descripciones.
- A9: roster de delegación generado desde descripciones filtradas por permisos (no texto
  fijo en prompt).
- A10: cadenas de fallback de modelo por agente (arrays de prioridad + runtime fallback).

### 3. src/hooks/codemap.md (completo, 128 líneas)

- Hooks como factories puros compuestas en el call-site (sin registry central);
  stateful hooks registran cleanup en `session.deleted` vía SessionLifecycle.
- Inyección cache-safe confirmada como ÚNICO camino; volatile content se strippea
  y re-inyecta como mensaje de cola (el churn solo cuesta el tail).
- `deepwork/` y `reflect/`: comandos de runtime (`/deepwork`, `/reflect`) como hooks
  de `command.execute.before`; el goal pointer de Deepwork se inyecta como mensaje
  volátil de cola.
- `search-path-guard` (detalle): usa la semántica de resolución de path de cada tool
  del host para fallar rápido con error accionable en vez de ruido "ripgrep execution
  failed" o búsquedas silenciosas en directorio padre.
- Error handling: hooks best-effort (fallan logueando, continúan); cache monitor
  "fails open" ante shapes inesperados.
- **Bounded state**: "cache monitor and wake gate cap tracked sessions" → estados
  acotados como principio explícito (relevante para el incidente de saturación).
- Runtime status: reconciliación por timers, no por evento.

Añadidos:
- A11: estados acotados (cap de sesiones trazadas) y reconciliación por timer, no por evento.
- A12: hooks best-effort + fail-open del watchdog: un mecanismo de observación nunca
  debe tumbar la ejecución.

### 4. docs/council.md (parcial, 1–120 de 449)

Multi-modelo por consenso: asientos (councillor-<name>) en paralelo + sintetizador
read-only.
- **Aislamiento de asientos**: cada seat recibe SOLO el prompt con que es despachado;
  el primary embute un resumen breve del contexto necesario en cada seat prompt.
  Councillors NUNCA ven respuestas de otros asientos (independencia; ADR-002).
- **Verificación de procedencia**: el seat hook verifica cada referencia `ses_`
  exacta contra el parent antes de esperar; solo adjunta respuestas terminales de
  rondas anteriores a la síntesis. "Reply provenance is verified; the claims
  themselves are not."
- **Graciaful degradation**: funciona si solo algunos asientos regresan.
- **Límites declarados honestamente**: "Different models do not guarantee independent
  errors, and three seats are a configurable starting point, not a proven optimum";
  cita estudio arxiv contra rondas extra rutinarias.
- **Permiso por config, no por prompt**: "that boundary is enforced by permission
  config, never by prompt text" (reitera A8, elevándola a principio).
- Estructura de salida: Council Response / Per-Councillor Details / Council Summary.

Añadidos:
- A13: asientos de revisión independientes (sin cross-contaminación); el sintetizador
  reconcilia e inspecciona evidencia él mismo.
- A14: verificación de procedencia de respuestas (IDs de sesión exactos) — evidencia
  verificable, no confianza ciega en el contenido.
- A15: degradación grácil ante respuestas parciales; límites y evidencia citados
  explícitamente en la documentación (anti-overclaim).

### 5. docs/evals.md (completo, 96)

Harness de evaluación de **routing y fiabilidad** (no de correctness de
implementación):
- Casos con **aserciones declaradas** puntuadas deterministicamente; juicio
  (council/oracle) es **advisory** y nunca cambia el score ni exit status.
- 3 trials por caso en colección completa; exit 1 = fallo determinista, exit 2 =
  flaky observado → **la varianza se mide y se reporta como categoría aparte**.
- Score offline desde outputs guardados (`outputs.json` + transcripts opcionales);
  `--diff` contra baseline → comparaciones de regresión versionadas.
- Seguridad de shutdown: abort acknowledge recursivo sobre el árbol de hijos,
  doble scan idle antes de cleanup, y "deliberately prefers recoverable stashed
  work to restoring it underneath a possible active writer".
- Verificación de compatibilidad de runtime ANTES de gastar tokens (fallo
  inmediato si no se puede verificar) → acotar coste antes de ejecutar.

Añadidos (útiles para el caso de evaluación del incidente de saturación):
- A16: evals de fiabilidad con aserciones declaradas, réplicas por caso, y
  separación determinista vs. flaky en el exit code.
- A17: juicio advisory separado del score determinista; comparaciones por diff
  contra baseline guardado.

### 6. docs/background-orchestration.md (completo, 132)

Documento central de coordinación. **No-duplicación explícita**: "OpenCode owns
child execution, continuation, steering, durable Jobs, completion admission and
restart recovery. Slim supplies routing/coordination policy... not another job
ledger." y "These belong to the task brief and conversation, not a second
plugin-side state machine."

**Principio de localidad de contexto** (clave para el incidente de saturación):
"The Orchestrator plans, delegates, reconciles and verifies. It can do small,
clear work directly when it already has the context. Context-heavy documentation
and summaries stay with the owner holding that context instead of forcing a new
specialist to rediscover it."

Protocolo de delegación en 6 pasos:
1. Identificar dependencias y evidencia final necesaria; solo la planeación
   necesaria para evitar trabajo perdido.
2. Lanes paralelas independientes; cada writer con scope disjunto.
3. **Brief self-contained**: goal, constraints, paths/lines, allowed edits,
   validation owner, expected evidence. La petición del usuario se preserva
   verbatim, separada de la interpretación del caller.
4. Guardar session IDs; "Submission is not completion"; **no polling**, entrega
   nativa de completación.
5. Inspeccionar resultados contra la petición; "Missing scope and out-of-scope
   changes are defects"; **continuar el MISMO hijo para reparar en vez de crear
   un lane nuevo que recargue su contexto** (mitigación directa de saturación).
6. Reconciliar writers antes de chequeos finales; verificación única sobre estado
   asentado; "Require commands, exit statuses, evidence and explicit skips".

Otras reglas:
- Task-fit rejection: el especialista devuelve motivo breve; el orquestador
  re-routea y "does not resend the same unchanged work to that specialist".
- Incertidumbre: entrega **at-least-once, no exactly-once**; "retain that
  uncertainty instead of manufacturing a terminal state"; "Do not blindly
  repeat an uncertain continuation".
- "Treat specialist summaries as claims and verify the produced artifacts."
- "Tool submission, a status read and a host completion event each prove
  different things; none proves output quality by itself."
- Oracle/Council solo para riesgo material, "not an automatic extra lane on
  every task" (revisión no por defecto).

Añadidos:
- A18: **localidad de contexto**: el trabajo pesado en contexto se queda con el
  dueño del contexto; no se obliga a un especialista a redescubrirlo.
- A19: brief de delegación self-contained (goal/constraints/paths/allowed
  edits/validation owner/expected evidence) + petición de usuario verbatim.
- A20: reparación por continuación del mismo hijo (sessionID), nunca por lane
  nuevo que recargue contexto.
- A21: "submission is not completion"; summary del especialista = claim, se
  verifica el artefacto.
- A22: conservar incertidumbre sin fabricar estados terminales; no repetir
  continuaciones inciertas a ciegas.

### 7. docs/skills.md (parcial, 1–100 de 212)

- Skills = **workflows de prompt**, no MCP; el host lista metadatos y carga el
  body completo solo al invocar (progressive disclosure nativo). "Slim does not
  maintain a second skill catalog" → otra vez: no-duplicación de mecanismo del host.
- Skills bundle: simplify, codemap, clonedeps, deepwork, **verification-planning**
  ("design project-specific evidence before implementation"), **step-back**
  ("reassess snowballing patches"), **deanchor** ("derive requirements without
  copying incidental examples"), ai-estimates, **reflect** ("evidence-based
  recurring workflow improvements"), worktrees.
- Permisos de skill por agente: wildcard `*`/exclusiones (`!name`) con exclusion
  winner; `skills_add`/`skills_remove` para ajustar listas heredadas sin copiarlas.
- Descubrimiento local de proyecto: `.opencode/skills/**` y `.agents/skills/**`
  en ancestors; **symlinks que escapan el ancestro se omiten** (seguridad).
- **codemap skill**: "agents read the maps rather than repeatedly scanning
  unchanged source" → mapas jerárquicos del repo con state de hashes
  (`.slim/codemap.json`). **Directamente relevante para el incidente de
  saturación de contexto**: leer mapa > re-escanear fuente.

Añadidos:
- A23: skills como progressive disclosure nativo del host, sin catálogo paralelo.
- A24: codemap/mapeo jerárquico del repo como reemplazo de re-escaneo repetido.
- A25: skills de disciplina de proceso (verification-planning, step-back,
  deanchor, reflect) como artefactos reutilizables, no como prompt del orquestador.

### Licencia

**MIT** (LICENSE: "MIT License", package.json: `"license": "MIT"`) — copia de
textos/ideas permitida con atribución; no se ha copiado código, solo patrones
documentados en este informe.

## Estado de la lectura (cumplimiento de método)

- Archivos leídos (secuenciales, uno a la vez; parciales donde se indica):
  `codemap.md`, `src/agents/codemap.md`, `src/hooks/codemap.md`, `docs/council.md`
  (parcial 1–120), `docs/evals.md`, `docs/background-orchestration.md`,
  `docs/skills.md` (parcial 1–100). AGENTS.md del repo llegó como instructions
  (se usó para confirmar principios, no cuenta como lectura).
- **No se ejecutó ni instaló nada** del repositorio; solo lectura e inventario.
- No leídas (fuera de presupuesto de contexto): implementaciones de hooks/tools
  (umbrales exactos son declarados, no verificados en código), docs de presets,
  marketplace, interview, multiplexer, restante de council.md/skills.md.
- **Limitación:** todo lo anterior es diseño declarado, no comportamiento medido.

## Siguiente paso

Fase 2 → síntesis comparativa: ya realizada en
`reports/2026-12-18-synthesis-comparativa.md`. Cerrar en ROADMAP.md.

Patrones transferibles candidatos (pendientes confirmar en lecturas siguientes):
- A1: guards por repetición de herramienta (byte-identical loop detection, umbral aviso/bloqueo).
- A2: fail-fast en argumentos de búsqueda (validar path antes de ejecutar ripgrep).
- A3: inyección cache-safe solo en cola del payload; prompts/tools frozen por sesión.
- A4: feature-gate puro: subsystem deshabilitado no se construye.
- A5: no-duplicación de mecanismos del host (ledger, job persistence).
- A6: presid/overrides por presets con last-known-good (config inválido → reject, se conserva
  último bueno).
