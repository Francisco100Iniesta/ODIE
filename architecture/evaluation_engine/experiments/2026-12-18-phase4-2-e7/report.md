# Informe — exp-2026-12-18-phase4-2-e7

**Propósito:** RB (design.md §2-E7): razonamiento adaptativo — simple: thinking OFF permitido SOLO con paridad de calidad (±0.2) + confirmación del control (thinking_chars ≈ 0); compleja: thinking ON obligatorio (calidad ≥ velocidad). 2 tareas (simple trains = prompt 4.1 verbatim, GT 10:24; compleja cinética Michaelis-Menten multi-paso Vmax/Km + conversión de unidades + justificación ≥2 pasos, GT Vmax 60 umol/min = 1000 nmol/s / Km 2 uM = 2000 nM) × 2 condiciones (think_on baseline sin extra; think_false_body extra {think:false} — hallazgo 4.1) = 4 (tarea,condición). Rutina 4.2 consumida en vivo: rt.reasoning_budget.classify_complexity + think_policy (la política extra_body de la rutina ES el mapeo de condiciones: simple→{think:false} con quality_gate parity_check; complex→{} con ON obligatorio). Aceptación pre-registrada (a)+(b) y operacionalización en el motor declaradas en el build (simple: primaria thinking_chars lower min_delta 50 + guard ans_correct tol 0.2; compleja: primaria ans_correct higher min_delta 0, sin guards). Presupuesto (design.md §3): 4 sondas + 20 réplicas = 24 llamadas ≤ max_calls 28, max_wall 3600 s, num_predict réplicas ≥ 800 SIEMPRE (min_probe_tokens=1600), hard_max=3000, regla anti-bucle E4. Riesgos documentados: cumplimiento VACUO de (a)/(b) (techo del control, mecanismo E1–E5) → NULO según §4; se declara, no se parchea. Verificación de niveles: thinking_chars por condición; backend admite think:false en body (sí) y no_think en options (no — 4.1, re-verificado en vivo); OpenCode no expone `extra` por skill → limitación de control documentada. · **Generado:** 2026-12-20T10:45:27.794112+00:00

Filas totales: 24 (sondas: 4) · objetivos puntuados: 20 · objetivos fallidos: 2 · objetivos con >1 intento: 0

## Tareas

### rb-simple-trains — **SOPORTADA**

Delta primario (`thinking_chars`): 1319.4 → 0.0 (delta 1319.4, umbral 50.0, dirección lower)

| métrica | think_on | think_false_body |
|---|---|---|
| ans_correct | {"rate": 0.0, "n_true": 0} | {"rate": 0.6, "n_true": 3} |
| thinking_chars | {"mean": 1319.4} | {"mean": 0.0} |
| wall_s | {"mean": 14.4} | {"mean": 35.0} |
| words | {"mean": 110.8} | {"mean": 561.6} |

tokens/completion (media): think_on=843.0 · think_false_body=1143.0 · thinking_chars (media): think_on=1319.4 · think_false_body=0.0 · empty_rate: think_on=0.2 · think_false_body=0.0

Guards:

- `ans_correct`: baseline=0.0 variante=0.6 min=None → OK

**Regresiones detectadas:**

- `thinking_chars` en `think_false_body`: 1319.4 → 0.0

**Ablación / selección:**

- seleccionada: **think_false_body**
- think_false_body: value=0.0 delta=1319.4 tokens=1143.0

### rb-complex-kinetics — **SOPORTADA**

Delta primario (`ans_correct`): 0.2 → 0.6 (delta 0.4, umbral 0.0, dirección higher)

| métrica | think_on | think_false_body |
|---|---|---|
| ans_correct | {"rate": 0.6, "n_true": 3} | {"rate": 0.2, "n_true": 1} |
| thinking_chars | {"mean": 3223.8} | {"mean": 0.0} |
| wall_s | {"mean": 19.8} | {"mean": 7.0} |
| words | {"mean": 124.2} | {"mean": 328.0} |

tokens/completion (media): think_on=1495.0 · think_false_body=839.4 · thinking_chars (media): think_on=3223.8 · think_false_body=0.0 · empty_rate: think_on=0.2 · think_false_body=0.0

**Regresiones detectadas:**

- `words` en `think_on`: 328.0 → 124.2

**Ablación / selección:**

- seleccionada: **think_on**
- think_on: value=0.6 delta=0.4 tokens=1495.0

