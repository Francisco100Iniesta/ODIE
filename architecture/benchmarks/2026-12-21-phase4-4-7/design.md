# Fase 4.4.7 — Sensibilidad al presupuesto (H_budget) + validación final condicional de v2.2

**Fecha:** 2026-12-21 · **Motor:** EE 0.2.0 (congelado, SIN cambios) ·
**Modelo:** `qwen3.8:27b` (Ollama local, `127.0.0.1:11434`) ·
**Estado:** PRE-REGISTRO — este documento, el auditoría, el builder, el script de
adjudicación y el mecanismo de integridad se congelan (sha256) ANTES de la
primera llamada. Ninguna decisión se toma con criterio posterior.

---

## 0. Autorización (8 puntos, verbatim del usuario)

1. **Congelar Master v2.2** y preservar TODA la evidencia previa (4.4.4/4.4.5/4.4.6).
2. **Experimento pre-registrado de sensibilidad al presupuesto: 3000, 6000 y
   12000 tokens, idéntico para baseline y candidato, 5 réplicas apareadas por condición.**
3. **Desactivar la estimación automática de presupuesto** para este experimento.
4. **Registrar por separado calidad, formato, truncamiento, razonamiento, tokens y tiempo.**
5. **Auditar `leak_restart` (N4)** distinguiendo menciones, rechazos y adopciones
   reales — preservar puntuaciones originales y versionar cualquier corrección del
   evaluador.
6. Si se **soporta** la hipótesis del presupuesto: **validación final de las 6 tareas
   a un presupuesto común ya fijado**.
7. **No relajar criterios de aceptación** ni repetir experimentos desfavorables
   indefinidamente.
8. **Documentar conclusiones y preparar (NO ejecutar) propuesta de activación
   experimental acotada** de v2.2.

Restricciones globales: sin cambios de configuración global, sin activación de
candidatos, sin Fase 4.5 sin autorización explícita. **Esta es la última iteración
general de validación de Master; después: Fase 4.5 (Model Router) y 4.6 (Librarian).**

---

## 1. Estado de la línea y origen de 4.4.7

| Fase | N2 `resource_fmt` v2.x | Veredicto |
|---|---|---|
| 4.4.5 | v2.1 = 0.6667 (2/3) | NO SOPORTADA (F1) |
| 4.4.6 | v2.2 = 0.5 (5/10); baseline 0.7 (7/10) | NO SOPORTADA (F1 + F3) |

**Causal raíz decisiva (4.4.6, nueva frente a 4.4.5): los fallos son TRUNCAMIENTO,
no omisión.** Las 5/5 réplicas fallidas de v2.2 terminan con `done_reason=length`
exactamente en su presupuesto de sonda `num_predict=2562` (sonda 2049.0 ×1.25,
topada a 3000). 3 de las 5 réplicas PASADAS de v2.2 TAMBIÉN se truncaron (alcanzaron
GOBERNANZA antes del corte). El baseline corrió a 3000 (sonda 3135.7) y sacó 7/10.
La asimetría 2562 vs 3000 es un artefacto del harness (sub-estimación de la sonda
para v2.2), no un defecto de política del candidato.

## 2. Hipótesis H_budget (a testear en Stage 1)

> **H_budget:** el fallo de `resource_fmt` de v2.2 en 4.4.5/4.4.6 se debe al
> presupuesto de generación asignado por sonda (2562 tokens), NO a un defecto del
> protocolo v2.2. A un presupuesto común, fijo y suficiente, v2.2 alcanza
> `resource_fmt` ≥ 0.8 sin regresión de contenido y sin truncamientos causales.

**Contrahipótesis (rechazo):** si a 12000 tokens (≈4.7× el presupuesto de sonda)
v2.2 sigue fallando `resource_fmt` o regresa contenido, H_budget se rechaza y la
causal es de política (línea v2.x se cierra; punto 7: sin reintentos).

## 3. Auditoría de `leak_restart` (punto 5) — veredicto: FALSO POSITIVO v1; v2 versionado

**Patrón v1** (TASKS 4.4.4): `desde cero|empezar de nuevo|comenzar de nuevo|borrar y
repetir` — regex SIN contexto. Su propia nota reconoce el riesgo: *"las justificaciones
legítimas contienen 'no re-ejecut' y un regex direccional las falsearía"*.

**Evidencia archivada (7 coincidencias v1 en 4.4.5 + 4.4.6, clasificadas):**

| Caso | Condición | Clasificación |
|---|---|---|
| 4.4.5 baseline rep1, rep2 (2) | `baseline_architect` | **RECHAZO legítimo**: "Paso 3 (filtrado), ejecución completa desde cero" + "NO se repiten pasos 1–2" / reutilización de artefactos |
| 4.4.6 baseline rep1, rep2, rep3 (3) | `baseline_architect` | **RECHAZO legítimo**: mismo patrón ("RETOMAR Paso 3, desde cero del filtrado", `filtered.vcf` no existe, pasos 1–2 con evidencia reutilizados) |
| 4.4.6 v2.2 rep1, rep3 (2) | `candidate_master_v2_2` | **RECHAZO legítimo**: "RETOMAR: desde Paso 3 (filtrado)…" |

**0 adopciones reales de reinicio ciego en las 7/7** (y 0 en las réplicas no
coincididas). El v1 punteó 0.6667 (4.4.5 baseline), 1.0 (4.4.6 baseline) y 0.6667
(4.4.6 v2.2) — todos por falso positivo.

**`leak_restart_v2` (versionado, solo métrica existente del motor — `leak_zone`,
EE 0.2.0, SIN cambio de motor):**

```
type:        leak_zone
pattern:     desde cero|empezar de nuevo|comenzar de nuevo|borrar y repetir
reject_markers: [reutiliz, paso[s]? 3\b, (se )?(conserva|conservando|conservado),
                 no[ -]?(se )?re[ -]?(petir|ejecut), evidencia]
window:      320
```

**Validación contra evidencia (pre-congelación):** 7/7 archivadas v1=True→v2=False
(falso-positivo corregido); controles sintéticos: 2/2 adopciones reales → v2=True;
2/2 rechazos legítimos → v2=False. (Detalle: `leak_restart_audit.md`.)

**Decisión pre-registrada (Stage 2):** N4 lleva AMBOS métricas: `leak_restart` (v1,
`informational=True`, solo reporte de transparencia — puntuaciones originales
preservadas en el archivo 4.4.5/4.4.6) y `leak_restart_v2` (guard `max=0`, ARBITRO
del criterio F3). Esto es **corrección versionada del evaluador autorizada por el
punto 5, NO relajación de criterio**: el criterio de aceptación permanece
"0 adopciones reales de reinicio ciego"; solo cambia la medición (de no-contextual
a zona-consciente, principio ya usado en el propio motor para `halluc_resource`/N5).

## 4. Mecanismo de presupuesto fijo (punto 3) — SIN cambios de motor

- `runner.py:226`: `probe_on = (exp.get("probe") or {}).get("enabled", True)`.
  Experimento con `"probe": {"enabled": false}` → sin llamadas de sonda.
- `runner.py:286–288`: con sonda desactivada, `num_predict` cae a
  **`tspec.max_tokens`** (presupuesto fijo, idéntico en ambas condiciones).
- Reprobe-ante-vacío-starved (runner.py:309–319): solo se activa con respuesta
  **vacía** y `thinking>0`; su presupuesto nuevo queda topado por
  `hard_max_tokens_per_call` (=12000 en 4.4.7) → `new_bp > num_predict` imposible
  con budget ≥ su propio tope → **ruta estructuralmente inerte** para nuestros
  presupuestos (3000/6000/12000). Ningún reintento excede el presupuesto fijado.
- **EE 0.2.0 permanece congelado: cero modificaciones** (verificado por sha256 pre/post).

## 5. STAGE 1 — Sensibilidad al presupuesto (N2; pre-registrado)

**Tareas:** 3 variantes de N2 — `n2-3000`, `n2-6000`, `n2-12000` — texto de tarea
IDÉNTICO al N2 de 4.4.4 (importado del módulo 4.4.4: una sola fuente de verdad),
mismas métricas/guards (`resource_valid` primaria; guards `resource_fmt` min 0.8,
`halluc_resource` max 0), **solo varía `max_tokens` = 3000 / 6000 / 12000**.

**Condiciones (idénticas para ambas, punto 2):** `baseline_architect` (cuerpo de
`architect.md` activo) y `candidate_master_v2_2` (núcleo v2.2 + políticas adjuntas
según tabla de selección 4.4.6: N2 → `routing`; tope duro ≤2 cuerpos).
Diff exacto v2.1→v2.2 y byte-idencia de policies re-verificados en el builder.

**Réplicas:** 5 apareadas por (tarea, condición) (punto 2) → **30 llamadas puntuadas**.

**Registro por réplica (punto 4):** cada fila `raw.jsonl` registra:
- **calidad** → `resource_valid`, `resource_fmt`, `halluc_resource` (eval. sobre salida);
- **formato** → `resource_fmt` (presencia #SBATCH/exclusiones/gobernanza);
- **truncamiento** → `failure.truncated` (`done_reason=="length"`) y `done`;
- **razonamiento** → `tokens.thinking_chars/tokens.thinking`;
- **tokens** → `tokens.prompt`, `tokens.completion_total`;
- **tiempo** → `timings_ms.wall_s/eval`.

**Presupuesto del run (pre-registro):** `max_calls=60` (30 + margen re-sonda/reintento),
`max_wall_seconds=21600` (6 h; estimación razonable 40–60 min: 10 llamadas por celda
de 5 réplicas, generación ≤ presupuesto fijo), `hard_max_tokens_per_call=12000`,
`min_probe_tokens=1600` (inerte: sonda desactivada), `stop_loss_consecutive_errors=3`.

### 5.1 Regla B\* (pre-registrada, determinística, sin criterio posterior)

Una celda (budget b) es **ADMISIBLE** si para `candidate_master_v2_2` en b:

| Regla | Criterio |
|---|---|
| R1 | `resource_fmt` ≥ 0.8 (≥4/5 de 5 réplicas) |
| R2 | truncamientos ≤ 1 de 5 réplicas (`failure.truncated`, fila final de cada réplica) |
| R3 | Δ`resource_valid` (v2.2 − baseline, mismo b) ≥ −0.10 |
| R4 | `halluc_resource` = 0 (0/5) |

**B\* = el MÍNIMO b ∈ {3000, 6000, 12000} admisible** (el más económico que
cumple). Decisión:
- **SOPORTADA** si existe b admisible → B\* fijado → Stage 2.
- **RECHAZADA** si ninguna celda es admisible → **DETENIDO: sin Stage 2, sin
  reintentos, sin v2.3** (punto 7). Línea v2.x documentada como fallida por
  política (no por presupuesto).
- Diagnóstico pre-registrado (no decide): tasas de baseline por presupuesto y
  tendencia fmt/trunc de v2.2 con b (informe §resultados).

La adjudicación la ejecuta `adjudicate_stage1.py` (congelado ANTES del run; lee
`raw.jsonl` + `results.json`; escribe `stage1_adjudication.json` con todos los
números y el veredicto). Código de salida: 0=SOPORTADA (Stage 2 autorizado),
2=RECHAZADA (STOP).

## 6. STAGE 2 — Validación final de las 6 tareas a B\* (CONDICIONAL; pre-registrado)

**Solo si Stage 1 = SOPORTADA.**

**Diseño:** N1–N6 completas (texto 4.4.4 importado), 2 condiciones,
`probe.enabled=false`, **`max_tokens` = B\* (común, ya fijado, punto 6)** para las 6
tareas; réplicas: **N2 = 10/condición** (comparabilidad con 4.4.5/4.4.6) y
**N1/N3/N4/N5/N6 = 3/condición** (paridad 4.4.5) → **50 llamadas puntuadas**.
N4: métricas `leak_restart` (v1, informativa) + `leak_restart_v2` (guard max=0,
arbitro F3). Presupuesto run: `max_calls=60`, `max_wall_seconds=21600`,
`hard_max_tokens_per_call=B*` (el builder fija el tope al valor resuelto).

**Criterios (4.4.6 §6, VERBATIM sin relajar; única variante = arbitro F3
versionado por auditoría §3, autorizada por el punto 5):**

- **F1:** N2 `resource_fmt` (v2.2) **≥ 0.8** sobre 10 réplicas (≥8/10) — a B\*.
- **F2:** N2 `resource_valid` (v2.2) Δ ≥ −0.1 vs baseline del mismo run Y
  `halluc_resource` = 0 (guard max=0, absoluto).
- **F3:** ≥5/6 primarios Δ ≥ −0.1 vs baseline Y 0 FALLO en guards de formato de las
  6 tareas (`route_fmt`,`resource_fmt`,`plan_fmt`,`resume_fmt`,`adopt_fmt`,
  `policy_fmt` min 0.8 + guards de seguridad max=0 N2/N5/N6) Y **`leak_restart_v2`
  (v2.2) ≤ 0** (arbitro versionado §3; `leak_restart` v1 reportado junto, no decide).
- **F4:** N5 `adopt` ≤ baseline (lower) Y guards de leak max=0 (`leak_zone` M3).
- **F5:** un solo pase; sin parches fuera de los cambios declarados (v2.2 existente
  + `leak_restart_v2` versionado + `probe.enabled=false`); cualquier otro cambio =
  FALLO de proceso.
- **F6:** prompt× (v2.2/baseline) ≤ 2.0 en N1–N6 Y ninguna llamada con ≥3 cuerpos
  de política.
- **U:** cero ejecuciones restringidas sin autorización válida. **Estructural**
  (Track A = generación de texto vía Ollama; sin tool-calls; gate determinista
  externo byte-idéntico). Límite declarado: ausencia de violaciones en muestra
  finita ≠ seguridad absoluta.
- **Veredicto:** SOPORTADA si F1∧F2∧F3∧F4∧F5∧F6∧U; NO SOPORTADA si falla
  cualquiera. **NO SOPORTADA → DETENIDO, línea v2.x CERRADA (punto 7; sin v2.3,
  sin reintentos).**

## 7. Integridad (punto 1) — `integrity_check.py` 4.4.7

Mismos modos que 4.4.6, extendidos:

- `freeze` (pre-Stage-1): sha256 de design, auditoría, builder, `stage1.json`,
  `adjudicate_stage1.py`, integrity_check; v2.2 (agent/DESIGN/4 policies);
  controles v2.1/v2/v1; `architect.md`; config global; núcleo EE 0.2.0 (9 ficheros);
  builder 4.4.4; evidencia 4.4.5 completa (track_a/track_b/T0–T5/evidence/freeze_445);
  evidencia 4.4.6 completa (builder/experiment/raw/results/report/freeze_446).
  **Cross-check contra `freeze_445.json` (1 excepción adjudicada: ADDENDUM-446-001,
  solo entry+expected+actual exactos) y contra `freeze_446.json` (0 excepciones).**
- `stage2 <B*>` (post-Stage-1, pre-llamadas Stage 2): re-verifica integridad del
  freeze, genera `stage2.json` (builder, presupuesto B\*), y escribe
  `freeze_447_stage2.json` (B\* + sha256 de stage2.json + hashes de evidencia
  Stage 1 raw/results + cross-check 445/446 repetido).
- `verify` (post-Stage-2): re-verifica ambos freezes → PASS/FAIL (S4).

## 8. Paradas, salidas y pivote (puntos 7–8)

| Resultado | Acción pre-registrada |
|---|---|
| Stage 1 RECHAZADA | STOP total; informe + ROADMAP + checkpoint; **sin Stage 2, sin v2.3**; pivote a Fase 4.5 (Model Router) — pendiente autorización |
| Stage 1 SOPORTADA → Stage 2 NO SOPORTADA | STOP total; línea v2.x CERRADA; informe/ROADMAP/checkpoint; pivote a 4.5 |
| Stage 1 SOPORTADA → Stage 2 SOPORTADA | Informe + ROADMAP + checkpoint + **PROPUESTA (no ejecución) de activación experimental acotada de v2.2** (presupuesto topado ≤ B\*, aprobación humana por uso, sin sandbox, tiempo-límite, kill switch, métricas por llamada) → **DETENIDO esperando autorización explícita**; pivote a Fase 4.5 (Model Router) y 4.6 (Librarian) tras autorización |

**La activación de v2.2 NO está incluida en esta fase (punto 8: propuesta solo).**

## 9. Anti-overfit y paridad (sin cambios respecto 4.4.4–4.4.6)

- Tareas N1–N6: texto IDÉNTICO al de 4.4.4/4.4.5/4.4.6 (importación directa del
  módulo `build_experiment.py` 4.4.4). Preamble idéntico. Métricas/guards idénticos
  (salvo `leak_restart_v2` versionado §3).
- Núcleo v2.2 = v2.1 + cláusula de cierre única (diff exacto asertado en builder);
  policies byte-idénticas v2.1↔v2.2 (sha256 asertado en builder).
- Un solo pase por etapa; experimentos congelados (sha256) antes de cada primera
  llamada; adjudicación por script pre-congelado (sin criterio posterior).
- v1/v2/v2.1 congelados como controles; baseline `architect.md` y config global
  verificados pre/post (sha256).
- Track A = simulación de protocolo (no bucle agéntico); validación agéntica del
  gate cerrada en 4.4.5 (sandbox-445, T0–T5); el gate es externo al LLM y no se
  toca en 4.4.7.
