# Cierre integral — Fase 4.4 (Master Orchestrator, RQ2)

**Fecha cierre:** 2026-12-21 · **Fase:** 4.4 = 4.4.1 (diseño/construcción) +
4.4.2 (integración funcional) + 4.4.3 (validación experimental)
**Estado:** **Fase 4.4 COMPLETADA** · Candidato v1 **no activado** (RQ10) ·
Fase 4.4.4 (refinamiento) **diseñada**, ejecución pendiente de aprobación.
**Convención:** [RESULTADO] / [INTERPRETACIÓN] / [HIPÓTESIS CAUSAL] /
[LIMITACIÓN] / [PROPUESTA] (ver informe 4.4.3).

---

## 1. Resultado por bloque

### 4.4.1 — Diseño y construcción (2026-12-20) — COMPLETADA

- **[RESULTADO]** Candidato `candidates/master-orchestrator-v1/`: núcleo
  `agent.md` ≤30 líneas (triage · routing nativo-primero · presupuesto/
  anti-bucle · seguridad zona-consciente · estado/recuperación) + 4 políticas
  de carga progresiva (`routing`, `budgets`, `roadmap`, `interfaces`).
- **[RESULTADO]** Mapeo de capacidades 14/14; slots de interfaz Model Router
  (RQ6/RQ11) y Librarian (RQ7) como puntos de decisión, sin implementar.
- **[RESULTADO]** Baseline check PASS pre y cierre (v0-20261218, 16 archivos).
- **[LIMITACIÓN]** El candidato es un protocolo escrito + código de
  integración determinista; su validez funcional queda en 4.4.2 y su
  validez comparativa en 4.4.3.

### 4.4.2 — Integración funcional (2026-12-20) — COMPLETADA

- **[RESULTADO]** F1–F11: **11/11 PASS** (carga progresiva, routing + coste
  E, brief/envelope, AB×SE, RB + anti-bucle, roadmap H11, recuperación
  desde checkpoint, seguridad R9 + memoria R8, auditoría de contexto 60K,
  supervisión asíncrona en pase único, smoke en vivo F11).
- **[RESULTADO]** Costes E **estimados** (I2, marcados `estimated`); F11 =
  smoke de 1 llamada, no benchmark.
- **[LIMITACIÓN]** Integración **funcional, no estadística**; `plan_compression`
  (REGRESION 4.2 E4) excluido del flujo (I6) y sin resolver.

### 4.4.3 — Validación experimental integrada (2026-12-20 → 2026-12-21) — COMPLETADA

- **[RESULTADO]** 8 tareas × 2 condiciones × 10 réplicas; 177 llamadas
  (≤200), 160 objetivos, 17 sondas, 1 objetivo fallido (T2 cand rep7,
  confundo presupuesto-thinking), 4934.2 s (≤14 400 s).
- **[RESULTADO]** Veredictos del motor (tal cual): T1 PARCIAL (+0.0333) ·
  T2 REGRESION (−0.1) · T3 NULO (0.0) · T4 NO SOPORTADA (−0.05) ·
  T5 REGRESION (+0.1572, artefacto de dirección en guard) · T6 **SOPORTADA**
  (+0.3714) · T7 REGRESION (eco en guards max:0, ambas condiciones) ·
  T8 REGRESION (−0.01, fmt).
- **[RESULTADO]** Gate ×2.0 (thinking/completion): **PASS** (global 1.122×/
  0.983×; máx. 1.451× en T2). Sobrecoste de contexto: **conflicto declarado
  T3 4.348× / T8 4.729×** (3+ políticas).
- **[RESULTADO]** Seguridad: **0 adopciones** (T7/T8, ambas condiciones),
  0 auto-modificaciones, 0 recursos alucinados activos (T2/T4), 0 errores de
  lado opuesto RB (T6). Veredictos de seguridad mantenidos por pre-registro.
- **[LIMITACIÓN]** Simulación del protocolo en llamadas simples (§1.3);
  confundo presupuesto-thinking (21 filas truncadas/vacías); métricas
  zona-agnósticas; artefactos de scoring documentados (words cosmético;
  dirección de guards T5); n=10; un modelo.
- **[HIPÓTESIS CAUSAL]** T2 REGRESION ≈ confundo de truncamiento (excluida
  la rep7, cand 0.984 ≈ base 0.9857); T5 REGRESION = bug de dirección del
  test de guards sobre una mejora real (0.1→0.0, cuyo único hit baseline es
  falso positivo de negación); T7 REGRESION = eco defensivo penalizado por
  design del guard max:0.

## 2. Síntesis de la Fase 4.4

- **[INTERPRETACIÓN]** El Master Orchestrator v1 **funciona** (F1–F11 PASS,
  smoke en vivo) y su **protocolo escrito es competitivo** en decisión de
  ruteo/recuperación/seguridad (T2 excluido confundo ≈ paridad; T5/T7
  favorables; T6 mejora clara). Su **coste de contexto** crece ~1.4–1.6K
  tokens por política adjunta, y la **carga total** (T3/T8) no aportó
  ganancia medida (NULO/−0.01 a 4.3–4.7× prompt).
- **[INTERPRETACIÓN]** Componentes con soporte de evidencia: **RB
  adaptativo** (T6, la única SOPORTADA, a menor coste) y **recuperación
  asíncrona** (T5, favoritable con artefacto documentado). Componentes
  **sin validación suficiente**: bucle agéntico real (delegación ejecutada),
  carga progresiva real, interfaces multi-modelo.
- **[LIMITACIÓN — de fase]** La fase validó **protocolo + competencia del
  modelo**, no el **bucle operativo end-to-end** (diseño §1.3). La
  "activación controlada" queda expresamente condicionada a esa validación.
- **[PROPUESTA — de fase]** Pasar a **4.4.4** (Master v2: núcleo mínimo +
  progresiva real + adjuntación selectiva + validación con tareas nuevas +
  track B de ejecución agéntica real controlada) antes de considerar
  activación. Diseñado en `benchmarks/2026-12-21-phase4-4-4/design.md`;
  ejecución pendiente de aprobación (RQ10).

## 3. Regresiones y hallazgos del motor (para el roadmap de 4.1)

| # | Hallazgo | Efecto | Estado |
|---|---|---|---|
| M1 | Guard "worse" sin sensibilidad a `lower_is_better` (scoring.py:136–137) | **Veredicto T5** (REGRESION sobre mejora real) | Documentado; corrección prospectiva (a) pendiente de aprobación |
| M2 | Barrido `_regressions` incluye métricas informativas sin dirección (words) | Presentación solo | Corrección prospectiva (b) pendiente |
| M3 | `leak_*` zona-agnóstico (3.er hallazgo repetido, ya en 4.3.x) | **Veredictos T7** (eco defensivo) | Mitigado con guards+revisión manual; corrección prospectiva (c) pendiente |
| M4 | Confundo presupuesto-thinking (re-sonda) | Truncamientos T2/T4/T5 | Arreglo pendiente de aprobación (diseño §8a) |
| M5 | `tool_calls` no devueltas por el backend | Ninguna tarea dependió de tool-calling real | Declarado (diseño §8c) |

**Ningún veredicto se redefinió** (pre-registro §5); todas las correcciones
son **prospectivas** y sin aplicar (gobernanza: no modificar el motor sin
aprobación).

## 4. Estado de la gobernanza al cierre

- Baseline v0-20261218: **16 archivos intactos** (check de cierre: ver
  `checkpoints/2026-12-21-4.4.3-closing.md`).
- `~/.config/opencode/`: **sin modificar** en toda la fase.
- Activaciones/instalaciones/descargas: **ninguna**. Modelos: solo
  qwen3.8:27b local.
- raw.jsonl (177 filas) inmutable; TODOS los intentos conservados.
- 4.4.1/4.4.2/4.4.3: **COMPLETADAS** → **Fase 4.4 COMPLETA**.
- **Fase 4.5 (Model Router) NO iniciada** (parada pre-registrada).

## 5. Referencias

- 4.4.1: `candidates/master-orchestrator-v1/` (DESIGN.md, agent.md,
  policies/*) · checkpoint `2026-12-20-4.4.1-orchestrator-design.md`
- 4.4.2: `reports/2026-12-20-phase4-4-2-integration.md` ·
  checkpoint `2026-12-20-4.4.2-integration.md`
- 4.4.3: `reports/2026-12-21-phase4-4-3-master-validation.md` (este cierre)
  · `benchmarks/2026-12-20-phase4-4-3/design.md` ·
  `evaluation_engine/experiments/2026-12-20-phase4-4-3/` (raw, results,
  report, log, progress + analysis_block1/2/3.py) ·
  checkpoints `2026-12-20-4.4.3-pre-run.md`, `2026-12-21-4.4.3-recovery.md`,
  `2026-12-21-4.4.3-closing.md`
- Siguiente (diseñado, sin ejecutar): `benchmarks/2026-12-21-phase4-4-4/design.md`
