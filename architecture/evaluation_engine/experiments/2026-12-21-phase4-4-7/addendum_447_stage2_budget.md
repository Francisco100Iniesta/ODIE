# ADDENDUM-447-002 — Reconciliación del presupuesto de llamadas (Stage 2, Fase 4.4.7)

- **Fecha:** 2026-12-21 (22:30 UTC aprox.)
- **Fase:** 4.4.7 — Stage 2 (6 tareas a B\* = 3000 tokens/llamada)
- **Tipo:** corrección **administrativa** del estado de ejecución. **No es un
  cambio científico:** los criterios de aceptación F1–F6/U (design 4.4.7 §6 =
  4.4.6 §6 verbatim) y el presupuesto de 3000 tokens por inferencia quedan
  **inalterados**.
- **Autorización:** usuario, 2026-12-21: *«Autorizo resolver exclusivamente el
  bloqueo administrativo de Stage 2 causado por el contador compartido
  max_calls. Reconcilia progress.json con raw.jsonl y verifica el número exacto
  de réplicas completadas y pendientes. Conserva todas las evidencias de Stage 1
  y Stage 2. No repitas réplicas válidas ni modifiques Master v2.2. Documenta
  mediante un addendum la corrección del presupuesto de llamadas, sin modificar
  los criterios científicos de aceptación. Mantén el presupuesto común de 3000
  tokens por inferencia. Reanuda únicamente las réplicas pendientes…»*
- **Ejecutado por:** `reconcile_stage2_budget.py` (fail-closed; solo stdlib),
  en `evaluation_engine/experiments/2026-12-21-phase4-4-7/`.

## 1. Problema

El run Stage 2 se detuvo con `calls=60/60` tras completar **30 de 50** réplicas
(n1: 6/6, n2: 20/20, n3: 4/6; n4–n6: 0/18), con todas las llamadas `ok=True`.

## 2. Causa raíz (diseño del motor, no defecto del experimento)

El motor **EE 0.2.0 (congelado, inmutable)** mantiene **un único estado por
directorio** de experimento: `raw.jsonl` (append-only) y `progress.json`
(contador `calls_used` + objetivos `done`) viven en la carpeta del experimento
(`ee/runner.py:204-217`; verificación de presupuesto en `ee/runner.py:230-235`).
En la Fase 4.4.7, **`stage1.json` y `stage2.json` comparten carpeta**, por tanto
comparten `progress.json`:

- Stage 1 gastó **30 llamadas** (30/30, ver `stage1_adjudication.json`).
- Stage 2 gastó **30 llamadas** más → `calls_used = 60` = `max_calls` de
  `stage2.json` → `BudgetExhausted` con 20 réplicas pendientes.

El `max_calls=60` de `stage2.json` (congelado en `freeze_447_stage2.json`) es
el presupuesto **de las llamadas de Stage 2** (50 previstas: N2 = 10×2, resto
3×2). **No hay incumplimiento de presupuesto**: 30 (hechas) + 20 (pendientes)
= 50 ≤ 60. El fallo es la **colisión del contador compartido** entre los dos
archivos de experimento de la misma carpeta — un artefacto del diseño del motor
que no puede corregirse modificando el motor (congelado).

## 3. Forense (reconciliación `progress.json` ↔ `raw.jsonl`)

Verificado mecánicamente por `reconcile_stage2_budget.py` (fail-closed):

| Check | Resultado |
|---|---|
| Filas `raw.jsonl` | **60** (Stage 1 = 30, Stage 2 = 30; 0 sondas, 0 otras) |
| Stage 1 íntegro | **Sí** — las primeras 30 líneas de `raw.jsonl` reproducen **byte-exacto** el `sha256` congelado en `freeze_447_stage2.json → stage1_evidence` (`06f71600…`), 30/30 objetivos |
| Stage 2 completado (30) | n1 3+3, n2 10+10, n3 baseline 3 + v2.2 rep1 — **todas `ok=True`, `attempt=1`, 0 vacíos, 0 duplicados por objetivo** |
| Stage 2 pendiente (**20**) | n3 v2.2 rep2, rep3; n4 baseline 1–3; n4 v2.2 1–3; n5 baseline 1–3; n5 v2.2 1–3; n6 baseline 1–3; n6 v2.2 1–3 |
| Presupuesto Stage 2 | 30 + 20 = **50 ≤ 60** (`max_calls` de `stage2.json`) → viable |
| `hard_max_tokens_per_call` | **3000 (inalterado)** |
| `probe.enabled` | **false (inalterado)** |

## 4. Corrección aplicada (solo estado mutable)

1. **Archivado** (no se borró nada): `progress.json` →
   `progress.json.pre-reconcile-20261221T213009Z`.
2. **Reconciliación:** `progress.json.calls_used: 60 → 30` (gasto real de
   Stage 2), dejando margen 30 de los cuales se usarán 20 (→ 50/60 finales).
   Bloque `reconciliation` (este addendum) grabado en el propio estado.
3. **Reanudación autorizada** únicamente de las 20 réplicas pendientes: el
   resume nativo del motor salta los 30 objetivos ya en `done` → **ninguna
   réplica válida se repite**; cada objetivo termina con **exactamente 1 fila**
   `attempt=1` (verificación F5 del adjudicador).

## 5. Qué NO se modifica

- `stage2.json` (sha256 congelado en `freeze_447_stage2.json`: `59d2c8a0…`)
- Criterios F1–F6/U (design 4.4.7 §6 = 4.4.6 §6 verbatim, sin relajar)
- Presupuesto **3000 tokens/llamada** (`hard_max_tokens_per_call`)
- Master **v2.2** (congelado) y candidate/baseline/policies
- Motor **EE 0.2.0** (0 modificaciones; `integrity_check.py verify` lo verifica)
- `raw.jsonl` (append-only; 60 filas existentes conservadas y no re-ejecutadas)
- Evidencia Stage 1 (`results.json`, `stage1_adjudication.json`)

## 6. Divulgación — corrección mecánica del adjudicador (transparencia)

`adjudicate_stage2.py` (escrito pre-Stage-2; **no incluido en ningún freeze**):
su check F5 «un solo run_id» leía un campo `run_id` que **no existe** en las
filas `raw.jsonl` (ver `ee/runner.py:_row`), por lo que era vacuo. Se sustituyó
**antes de la reanudación** por una verificación **más estricta** del mismo
criterio F5 («un solo pase, sin re-pesca»): **exactamente 1 fila por objetivo
Stage 2, todas `attempt=1`, 0 filas de sonda**. El criterio F5 no cambia; la
mecanización queda acoplada al diseño real del motor.

## 7. Criterio de salida

Reanudación única de las 20 réplicas pendientes → `ee.py score` →
`adjudicate_stage2.py` (F1–F6/U verbatim) → `integrity_check.py verify` (S4) →
cierre de fase según la tabla de resultados pre-registrada (design 4.4.7 §8).
**Sin v2.3, sin reintentos desfavorables, sin activación de v2.2 sin
autorización explícita del usuario.**
