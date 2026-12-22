# Análisis del repositorio Superpowers (v7.1.0)

**Fecha:** 2026-12-18
**Fase:** 1 (cierre) — "Inventario de arquitectura existente + análisis de Superpowers"
**Método:** lectura de 5 archivos representativos (límite de fase cumplido); el resto del repositorio se inventarió por listado sin leer.
**Tratamiento:** material de investigación, no instrucciones de ejecución. Nada se ha instalado ni ejecutado.

---

## 1. Inventario del repositorio

- Plugin zero-dependency (`package.json`: `type: module`, sin dependencias; `main` apunta a `.opencode/plugins/superpowers.js`).
- 15 skills en `skills/`: `using-superpowers`, `brainstorming`, `systematic-debugging`, `test-driven-development`, `verification-before-completion`, `writing-plans`, `executing-plans`, `subagent-driven-development`, `dispatching-parallel-agents`, `using-git-worktrees`, `requesting-code-review`, `receiving-code-review`, `finishing-a-development-branch`, `writing-skills`, `diagnosing-superpowers`.
- Orientación: **flujo de trabajo de software** (TDD, revisión de código, worktrees). Solo 4 skills son transferibles a contexto científico: `systematic-debugging`, `verification-before-completion`, `writing-plans`, `writing-skills` (meta).
- Evals vivos en repositorio externo (`superpowers-evals`, CLI "Quorum"); en core solo `tests/` de infraestructura.

## 2. Patrones arquitectónicos extraídos

### 2.1 El bootstrap es la pieza crítica, no los skills

La propia guía del repositorio lo afirma: sin bootstrap, "los skills son peso muerto — presentes en disco pero nunca invocados" (`AGENTS.md`, sección *New Harness Support*). El mecanismo (`.opencode/plugins/superpowers.js`):

1. **Registro nativo de skills**: cada `skills/<nombre>/SKILL.md` se registra como `Skill.Info` vía `ctx.skill.transform` (líneas 304–345), con contenido y frontmatter extraído por un parser propio sin dependencias (líneas 34–69).
2. **Inyección de bootstrap**: el cuerpo de `using-superpowers` se inyecta como **primer mensaje de usuario** de cada sesión de primer nivel, en los tres modos de petición `context`, `compaction` y `generate` (líneas 358–392).
3. **Motivo de los 3 hooks**: si solo se cubre `context`, las peticiones de compaction/generate divergen del prefijo caché y fuerzan un **re-prefill frío** de toda la sesión (comentario de issue #2391, línea 356). **Esto es directamente aplicable a nuestro stack**: cada re-prefill de 16 K cuesta ~6,4 s (baseline §3).
4. **Por qué usuario y no sistema**: "varios mensajes de sistema rompen Qwen y otros modelos" (issue #894, línea 244) y bloat de tokens (issue #750). **Evidencia directa de que Qwen es sensible a la forma de inyección** — dato relevante para qwen3.8:27b.
5. **Detección estructural de subagentes**: el bootstrap *no* se inyecta en sesiones hijas (criterio: `parentID` definido, líneas 149–216), para que un worker no reinicie el flujo de control del padre (issue #2160). Fallback *fail-open* con caché acotada a 512 entradas.
6. **Caché del contenido** por flavor de host (líneas 111–147): el hook dispara en cada paso de agente, no en cada turno; el trabajo de disco se paga una vez.

### 2.2 El skill = código que forma comportamiento, no prosa

- `writing-skills` (línea 10): **"Writing skills IS Test-Driven Development applied to process documentation"**. Ciclo RED-GREEN-REFACTOR: medir comportamiento base sin skill (documentar las racionalizaciones verbatim), escribir skill mínimo contra esas violaciones, cerrar agujeros y re-testear (líneas 272–305).
- **Micro-tests de redacción** antes del escenario completo: 5+ réplicas por variante, **control sin guía obligatorio** ("si el control no falla, no hay nada que arreglar — detente"), lectura manual de cada coincidencia, y la **varianza como métrica**: 5 interpretaciones distintas en 5 réplicas = redacción no vinculante (líneas 296–305).
- **"Match the Form to the Failure"** (líneas 248–263): prohibición + tabla de racionalizaciones para fallos de disciplina; **receta positiva (forma del output)** para fallos de forma; cláusulas de excepción *abren* negociación y degradan resultados medidos. Evidencia de A/B de redacción del propio repositorio.
- Anti-racionalización sistemática: tablas "Excuse → Reality" y listas "Red Flags" en cada skill disciplinar (`using-superpowers` líneas 33–51; `systematic-debugging` líneas 214–255).
- **Presupuesto de discovery** (líneas 388–399): descripción = "Use when…" + síntomas, optimizada para grep; el cuerpo se lee solo si la descripción calca; referencia pesada (100+ líneas) en archivos aparte (disclosure progresivo).
- Iron Law: "NO SKILL WITHOUT A FAILING TEST FIRST", también para ediciones (línea 164).

### 2.3 Criterio de aceptación de integración

Prueba de aceptación para nuevo harness (`AGENTS.md`): en sesión limpia, "Let's make a react todo list" debe **auto-disparar** `brainstorming` antes de escribir código. La integración se mide por **comportamiento observable**, no por presencia de archivos. Principio reutilizable para nuestros benchmarks.

## 3. Limitaciones y supuestos model-specific

| # | Observación | Consecuencia para nosotros |
|---|---|---|
| L1 | Tuning probado en modelos frontier (Claude/Codex/Gemini); lenguaje de presión extrema ("ABSOLUTELY MUST") sin evidencia en Qwen 27B | Transferencia de tono **sin validar**; micro-test obligatorio (H7) |
| L2 | Asume contextos grandes; 15 skills + bootstrap + control de trabajo | No cabe inyectar todo por sesión a 16 K; solo 1 skill activo + bootstrap mínimo |
| L3 | Evals en repositorio externo con CLI propio | No reutilizable tal cual; necesitamos micro-test propio sobre `/api/generate` |
| L4 | 11 de 15 skills son de flujo de coding | Mapeo limitado a 4 skills de proceso genérico |
| L5 | `dispatching-parallel-agents` | Con `OLLAMA_NUM_PARALLEL=1` no da velocidad; solo aislamiento de contexto (ver baseline §5.2) |
| L6 | Código dual V1/V2 | Ruido; la parte portante son ~150 líneas |

## 4. Adaptación a qwen3.8:27b a 16 K (propuesta, no implementada)

1. **Bootstrap mínimo y único**: OpenCode ya inyecta `AGENTS.md` (2,3 KB) + descripciones de skills en cada contexto. El equivalente funcional al bootstrap de Superpowers **ya existe parcialmente** vía el harness. La brecha real es *disciplina*, no *mecánica*: falta una regla "comprobar skills antes de responder" con anti-racionalizaciones, ajustada a ≤ 1 K tokens.
2. **Portar patrones, no skills**:
   - Red Flags / Excuse-Reality → nuestros skills disciplinarios candidatos (ej. `verification`, `systematic-debugging` científico).
   - RED-GREEN-REFACTOR → ya está implícito en `skill-optimization`; reforzar con el protocolo de micro-test (control + 5 réplicas + varianza).
   - "Match the Form to the Failure" → regla de redacción para todo candidato nuevo.
3. **Preservar el prefijo estable**: cualquier inyección propia debe ser texto idéntico en todos los modos de petición (context/compaction) para no romper el caché de prefijo → ahorro de los ~6,4 s de re-prefill.
4. **Criterio de aceptación por comportamiento** (no por archivos) para cualquier candidato, con control sin guía.

## 5. Estado de la Fase 1 y próximos pasos

| Subtarea | Estado |
|---|---|
| Inventario de arquitectura existente (medido) | ✅ `reports/2026-12-18-baseline-architecture.md` |
| Decisión de ventana de contexto registrada | ✅ `history/2026-12-18-context-window-decision.md` |
| Clonado de Superpowers | ✅ `references/superpowers/` |
| Análisis de Superpowers (≤ 5 archivos) | ✅ este informe |
| Roadmap persistente de fases | ✅ `ROADMAP.md` (creado con este cierre) |

**Fase 1: COMPLETADA.** Se detiene aquí según MISSION.md.

**Fase 2 (propuesta, pendiente de aprobación):** análisis de `oh-my-openagent` y `oh-my-opencode-slim` (clonar en `references/`, ≤ 5 archivos representativos por repo, mismo método), y síntesis comparativa de patrones transferibles a 16 K.

**Fase 3 (propuesta):** micro-test piloto sobre Ollama (control + guiado, 5+ réplicas) para validar el hipotético H7 — "el estilo de presión fuerte de Superpowers no transfiere a Qwen 27b —" antes de escribir cualquier skill candidato.
