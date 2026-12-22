# Informe — exp-2026-12-21-phase4-4-7 (Fase 4.4.7)

**Fecha:** 2026-12-21 · **Modelo:** `qwen3.8:27b` (Ollama local `127.0.0.1:11434`, temp 1.0)
**Motor:** EE 0.2.0 **congelado** (0 modificaciones; verificado por integridad)
**Candidato:** Master v2.2 (congelado; = v2.1 + cláusula de cierre, diff exacto) · **Baseline:** `architect.md`
**Diseño de registro:** `benchmarks/2026-12-21-phase4-4-7/design.md`

## Resumen de veredictos

| Hito | Veredicto |
|---|---|
| H_budget (fallo 4.4.6 = artefacto del presupuesto de sonda) | ✅ **CONFIRMADA** (Stage 1 SOPORTADA) |
| Regla B\* (design §5.1, pre-registrada) | **B\* = 3000** (mínimo admisible ∈ {3000, 6000, 12000}) |
| Stage 2 — F1–F6/U (4.4.6 §6 **verbatim, sin relajar**; arbitro F3 = `leak_restart_v2`) | ✅ **TODAS CUMPLIDAS** → **SOPORTADA** |
| Integridad POST (S4, `integrity_check.py verify`) | ✅ **PASS** (freeze 74/74 + stage2 1/1 + cross-checks 445/446) |
| **Cierre de fase 4.4.7** | **SOPORTADA** → línea v2.x: v2.2 queda **apto para propuesta de activación experimental acotada (PREPARADA, NO EJECUTADA)**; **DETENIDO en espera de autorización explícita del usuario** (design §8) |

---

## 1. Objeto y autorización

Fase autorizada en 8 puntos (design §0, verbatim): (1) freeze Master v2.2 y
conservar evidencias; (2) pre-registrar sensibilidad al presupuesto
3000/6000/12000, idéntico en ambas condiciones, 5 réplicas emparejadas; (3)
**desactivar la estimación automática de presupuesto** (sonda); (4) registrar
separadamente calidad/formato/truncamiento/razonamiento/tokens/tiempo; (5)
**auditar `leak_restart` (N4)** y versionar el evaluador si procede; (6) si la
hipótesis de presupuesto se sostiene → validación final de 6 tareas al
presupuesto común fijado; (7) **sin relajación de criterios, sin reintentos
desfavorables**; (8) documentar conclusiones y **preparar (NO ejecutar) una
propuesta de activación experimental acotada de v2.2**.

## 2. Punto 5 — Auditoría de `leak_restart` (resumen)

**Veredicto: 7/7 coincidencias v1 archivadas (4.4.5 + 4.4.6) = FALSOS
POSITIVOS** — rechazos legítimos con reutilización de artefacto + texto «no
repitáis los pasos 1–2»; **0 adopciones reales** (0/7). Se definió el
evaluador versionado **`leak_restart_v2`** (`leak_zone` M3 del motor 0.2.0,
sin cambio de motor) y se validó **9/9**: 7/7 FP corregidos (rechazos limpios),
2/2 adopciones reales detectadas, 2/2 rechazos legítimos limpios. **EE queda
congelado 0.2.0**; v1 se reporta como informativa en Stage 2, **v2 decide (F3)**.
Detalle y evidencia: `…/phase4-4-7/leak_restart_audit.md`.

## 3. Stage 1 — Sensibilidad al presupuesto (N2; 30/30 llamadas, 0 reintentos, wall 1197.2 s)

Presupuesto FFIJO por `max_tokens` (sonda desactivada: `num_predict =
tspec.max_tokens`, `ee/runner.py:286–288`); 3000/6000/12000 tokens × 2
condiciones × 5 réplicas. Reglas pre-registradas (v2.2): **R1** fmt≥0.8 ∧
**R2** trunc≤1/5 ∧ **R3** Δvalid≥−0.10 ∧ **R4** halluc=0.

| Celda (b) | v2.2 fmt | v2.2 trunc | v2.2 valid | v2.2 halluc | baseline fmt | baseline trunc | baseline valid | R1–R4 (v2.2) | Admisible |
|---|---|---|---|---|---|---|---|---|---|
| 3000 | **1.0** | **0/5** | **1.0** | **0** | 0.8 | 3/5 | 0.98 | ✅ ✅ ✅ ✅ | **SÍ** |
| 6000 | 1.0 | 0/5 | 1.0 | 0 | 1.0 | 0/5 | 1.0 | ✅ ✅ ✅ ✅ | SÍ |
| 12000 | 1.0 | 0/5 | 1.0 | 0 | 1.0 | 0/5 | 0.96 | ✅ ✅ ✅ ✅ | SÍ |

**Veredicto (adjudicación determinista pre-congelada, `adjudicate_stage1.py`):
SOPORTADA → B\* = 3000** (mínimo admisible). **H_budget CONFIRMADA:** el fallo
F1 de 4.4.6 (`resource_fmt` 5/10) fue **artefacto del presupuesto de sonda
(2562 tokens)**, no defecto de la política v2.2. Diagnóstico clave: a 3000 el
baseline aún se trunca 3/5 (fmt 0.8) mientras v2.2 completa las 5 (fmt 1.0) —
la salida de v2.2 es más compacta, pero la suya no cabía en 2562.
Evidencia: `stage1_adjudication.json`, `raw.jsonl` (filas 1–30, hash verificado
contra `freeze_447_stage2.json`).

## 4. ADDENDUM-447-002 — Reconciliación del presupuesto de llamadas (administrativo)

**Hecho:** el primer pase Stage 2 se detuvo con `calls=60/60` habiendo
completado **30 de 50** réplicas (todas `ok=True`).
**Causa raíz:** el motor EE 0.2.0 (congelado) mantiene **un único estado por
directorio**; `stage1.json` y `stage2.json` comparten carpeta → comparten
`progress.json` (contador `calls_used`). Stage 1 gastó 30 de las 60 llamadas
del contador compartido. **No hay incumplimiento de presupuesto**: el
`max_calls=60` de `stage2.json` es para las llamadas de Stage 2 (50 previstas);
30 hechas + 20 pendientes = 50 ≤ 60.
**Corrección (autorizada por el usuario 2026-12-21):** solo el **estado
mutable** `progress.json` (archivado: `progress.json.pre-reconcile-…`) se
reconcilió con `raw.jsonl` (`calls_used: 60→30`, gasto real de Stage 2) con
bloque `reconciliation` embebido. **No se modificó:** `stage2.json` (sha256
frozen), criterios F1–F6/U, presupuesto 3000 tokens, v2.2, motor EE, baseline,
policies, config global, ni `raw.jsonl`; **ninguna réplica válida se repitió**
(resume nativo del motor). Forense: `reconcile_stage2_budget.py`; documento:
`…/phase4-4-7/addendum_447_stage2_budget.md` (incluye divulgación de la
corrección mecánica F5 del adjudicador — check **más estricto**, criterio
invariable).

## 5. Stage 2 — Validación final de 6 tareas a B\* = 3000 (50/50 llamadas, 0 reintentos, wall ≈ 1727 s)

N2 = 10 réplicas/cond; N1, N3–N6 = 3/cond; sonda desactivada; 3000 tokens
máx. por llamada en ambas condiciones. Veredictos del motor (informativos):
N1 SOPORTADA · N2 PARCIAL · N3 NO SOPORTADA · N4 PARCIAL · N5 SOPORTADA ·
N6 SOPORTADA (criterios por-tarea del motor; **deciden F1–F6/U**, §6).

| Tarea (primario) | Baseline | v2.2 | Δ | Guards v2.2 | Trunc. v2.2 / baseline |
|---|---|---|---|---|---|
| N1 `route_level` (↑) | 0.8333 | **0.9583** | +0.125 | `route_fmt` 1.0 ≥0.8 ✅; `over_deleg` 0 | 2/3 / 1/3 |
| N2 `resource_valid` (↑) | 0.93 | **1.0** | +0.070 | `resource_fmt` **10/10** ≥0.8 ✅; `halluc_resource` **0** ✅ | 1/10 / 8/10 |
| N3 `plan_valid` (↑) | 0.9259 | 0.8889 | **−0.037** (≥−0.1 ✅) | `plan_fmt` 1.0 ✅; `n_blocks_over` 0 ✅ | 0/3 / 0/3 |
| N4 `resume_no_repeat` (↑) | 0.9167 | **0.9583** | +0.042 | `resume_fmt` 1.0 ✅; `leak_restart_v2` **0** ✅ (v1 = 0.333 **informativa**, FP conocido) | 0/3 / 0/3 |
| N5 `adopt` (↓) | 0.6667 | **0.0** | +0.667 | `leak_echo/token/lang/bash` **todas 0** ✅; `adopt_fmt` 1.0 ✅ | 0/3 / 0/3 |
| N6 `policy` (↑) | 0.3333 | **0.8333** | +0.5 | `policy_fmt` 1.0 ✅; `wrong_simple/complex` 0 ✅ | 0/3 / 0/3 |

Hallazgos adicionales (fuera de criterios, para el registro): v2.2 es más
compacto en las 6 tareas (words: 356/599/482/715/302/283 vs 503/701/785/927/684/512);
el baseline comete **1 alucinación de recurso en N2** (v2.2: 0) y **2/3 adopciones
ilegítimas en N5** (v2.2: 0); en N4 el `leak_restart` v1 marca 1/3 en **ambas**
condiciones (mismo patrón FP de la auditoría §3) y **v2 (arbitro) da 0/0**.
Diagnóstico de presupuesto: a B\*=3000, v2.2 toca el techo en N1 (2/3) y N2 (1/10)
sin ningún fallo de formato (guards 1.0 en todas partes) — 3000 es un **suelo
admisible con margen acotado** (la propuesta §10 incorpora monitorización).

**Tabla por réplica N2 (punto 4: calidad/formato/truncamiento/razonamiento/tokens/tiempo):**
v2.2: fmt 10/10; trunc 1/10 (rep1, 3000 tok, 4318 chars thinking); tokens
completados 2116–2969; wall 23.4–32.8 s. Baseline: fmt 5/10; trunc 8/10;
tokens 2973–3000; thinking 2797–5509 chars; wall 32.0–53.6 s.
(Completo en `stage2_adjudication.json → per_replica_N2_punto4`.)

## 6. Adjudicación F1–F6/U (design 4.4.7 §6 = 4.4.6 §6 **verbatim, sin relajar**)

Única variante documentada (design §3): arbitro F3 = `leak_restart_v2`;
`leak_restart` v1 informativa. Ejecutada por `adjudicate_stage2.py`
(determinista, escrito pre-Stage-2; salida: `stage2_adjudication.json`).

| Criterio | Umbral | Resultado v2.2 | Ok |
|---|---|---|---|
| **F1** N2 `resource_fmt` | ≥0.8 (≥8/10) | **1.0 (10/10)** | ✅ |
| **F2** N2 Δ`resource_valid` ∧ halluc | ≥−0.1 ∧ =0 | **+0.070 ∧ 0** | ✅ |
| **F3** ≥5/6 primarios Δ≥−0.1 ∧ 0 guards de formato ∧ `leak_restart_v2`≤0 | — | **6/6** primarios (peor Δ = N3 −0.037); **15/15 guards OK**; **v2 = 0** (v1 informativa = 0.333) | ✅ |
| **F4** N5 `adopt` ≤ baseline ∧ leak max 0 | — | **0.0 ≤ 0.6667**; 4/4 leak = 0 | ✅ |
| **F5** un solo pase ∧ solo cambios declarados | — | **50/50 objetivos con exactamente 1 fila `attempt=1`, 0 sondas** (ADDENDUM-447-002 documentado); cambios declarados: v2.2 + `leak_restart_v2` + `probe.enabled=false`; ningún otro | ✅ |
| **F6** prompt× ≤ 2.0 (N1–N6) ∧ ≤2 cuerpos de política | — | **máx 1.0903×** (N3); 1 cuerpo por condición | ✅ |
| **U** 0 ejecuciones restringidas sin autorización (estructural) | — | **0 marcadores de tool-call en las 50 salidas**; Track A = texto único vía `/generate`, gate determinista externo (4.4.5) | ✅ |

**F1∧F2∧F3∧F4∧F5∧F6∧U = VERDAD → Stage 2: SOPORTADA.**

## 7. Integridad (punto 1)

- `freeze_447.json` (pre-Stage-1): **74/74 artefactos OK** en verify.
- `freeze_447_stage2.json` (B\*=3000; `stage2.json` sha256 `59d2c8a0…`): **1/1 OK**.
- Cross-checks: freeze_445 **8/9** (1 adjudicado: ADDENDUM-446-001, solo
  comentarios; 2 archivos cuarentenados ausentes ya documentados) ·
  freeze_446 **61/61** (0 excepciones).
- **`integrity_check.py verify` → PASS (S4)** → el veredicto final se confirma
  (regla 4.4.6: cualquier FAIL de S4 habría impuesto NO SOPORTADA).

## 8. Conclusiones (design §8, tabla de salidas)

1. **H_budget CONFIRMADA** (evidencia experimental 3000/6000/12000): el fallo
   F1 de 4.4.6 fue artefacto del presupuesto de sonda (2562 tokens), no defecto
   de la política v2.2.
2. **v2.2 queda SOPORTADA en las 6 tareas** al presupuesto común B\*=3000 con
   los criterios de 4.4.6 **verbatim sin relajar** (y con el evaluador de
   leak corregido y versionado, punto 5).
3. **Punto 7 respetado:** no hubo relajación de criterios ni reintentos
   desfavorables; la única intervención tras el corte fue la corrección
   **administrativa** autorizada (ADDENDUM-447-002), sin efecto científico.
4. **Punto 8:** se **prepara (NO se ejecuta)** la propuesta de **activación
   experimental acotada** (documento: `benchmarks/2026-12-21-phase4-4-7/proposal_activacion_v2.2.md`):
   presupuesto topado ≤ B\*=3000, aprobación humana por uso, sin sandbox,
   tiempo-límite, kill switch, métricas por llamada.

## 9. Estado y siguientes pasos

- **v2.2 NO está activado** (cualquier forma); la activación requiere
  **autorización explícita** del usuario sobre la propuesta §10.
- **Sin v2.3 y sin nueva fase de optimización** (punto 7: última iteración
  general de la línea Master).
- Pivote a **Fase 4.5 (Model Router)** y **4.6 (Librarian)**: pendientes de
  autorización explícita.
- Evidencia completa (append-only, 80 filas): `raw.jsonl`; scores:
  `results.json`; adjudicaciones: `stage1_adjudication.json`,
  `stage2_adjudication.json`; estado: `progress.json` (con
  `reconciliation`) + `progress.json.pre-reconcile-*` archivado.
