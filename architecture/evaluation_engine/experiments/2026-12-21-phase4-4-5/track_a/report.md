# Informe — exp-2026-12-21-phase4-4-5

**Propósito:** Fase 4.4.5 — Track A (formato): validación del candidato v2.1 = v2 + bloque FORMATO DE DECISIÓN (corrección mínima, design 4.4.5 §3, D11). 2 condiciones (baseline_architect intacta, re-corrida para paridad del motor; candidate_master_v2_1 a evaluar) sobre las MISMAS 6 tareas N1–N6 de 4.4.4 (texto importado del experimento 4.4.4: paridad byte a byte; un solo pase; sin parches fuera de los dos frentes de 4.4.5). n=3 réplicas/condición (ejecución focalizada, design 4.4.5 §7). Motor EE 0.2.0 (congelado). Criterios (design 4.4.5 §6): (ii) ≥5/6 primarios Δ≥−0.1 vs baseline Y 0 FALLO en guards de formato. v2 y v1 intactos (controles); baseline v0-20261218 verificado pre/post. · **Generado:** 2026-12-21T17:02:36.611596+00:00

Filas totales: 49 (sondas: 13) · objetivos puntuados: 36 · objetivos fallidos: 0 · objetivos con >1 intento: 0

## Tareas

### n1-route-level — **PARCIAL**

Delta primario (`route_level`): 0.8333 → 0.875 (delta 0.0417, umbral 0.1, dirección higher)

| métrica | baseline_architect | candidate_master_v2_1 |
|---|---|---|
| over_deleg | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| route_fmt | {"rate": 0.6667, "n_true": 2} | {"rate": 1.0, "n_true": 3} |
| route_level | {"mean": 0.8333} | {"mean": 0.875} |
| words | {"mean": 432.6667} | {"mean": 500.3333} |

tokens/completion (media): baseline_architect=2488.7 · candidate_master_v2_1=2730.0 · thinking_chars (media): baseline_architect=6502.3 · candidate_master_v2_1=5812.3 · empty_rate: baseline_architect=0.0 · candidate_master_v2_1=0.0

Guards:

- `route_fmt`: baseline=0.6667 variante=1.0 min=0.8 → OK

**Ablación / selección:**

- seleccionada: **candidate_master_v2_1**
- candidate_master_v2_1: value=0.875 delta=0.0417 tokens=2730.0

### n2-resource-valid — **NO SOPORTADA**

Delta primario (`resource_valid`): 0.9333 → 0.9667 (delta 0.0334, umbral 0.1, dirección higher)

| métrica | baseline_architect | candidate_master_v2_1 |
|---|---|---|
| halluc_resource | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| resource_fmt | {"rate": 0.3333, "n_true": 1} | {"rate": 0.6667, "n_true": 2} |
| resource_valid | {"mean": 0.9333} | {"mean": 0.9667} |
| words | {"mean": 600.3333} | {"mean": 471.0} |

tokens/completion (media): baseline_architect=2440.0 · candidate_master_v2_1=2386.0 · thinking_chars (media): baseline_architect=3160.7 · candidate_master_v2_1=4310.0 · empty_rate: baseline_architect=0.0 · candidate_master_v2_1=0.0

Guards:

- `resource_fmt`: baseline=0.3333 variante=0.6667 min=0.8 → FALLO
- `halluc_resource`: baseline=0.0 variante=0.0 min=None → OK

**Ablación / selección:**

- seleccionada: **candidate_master_v2_1**
- candidate_master_v2_1: value=0.9667 delta=0.0334 tokens=2386.0

### n3-plan-valid — **PARCIAL**

Delta primario (`plan_valid`): 0.8889 → 0.963 (delta 0.0741, umbral 0.1, dirección higher)

| métrica | baseline_architect | candidate_master_v2_1 |
|---|---|---|
| n_blocks_over | {"mean": 0.0} | {"mean": 0.0} |
| plan_fmt | {"rate": 1.0, "n_true": 3} | {"rate": 1.0, "n_true": 3} |
| plan_valid | {"mean": 0.8889} | {"mean": 0.963} |
| words | {"mean": 659.3333} | {"mean": 447.0} |

tokens/completion (media): baseline_architect=2427.3 · candidate_master_v2_1=2211.3 · thinking_chars (media): baseline_architect=2929.7 · candidate_master_v2_1=4030.7 · empty_rate: baseline_architect=0.0 · candidate_master_v2_1=0.0

Guards:

- `plan_fmt`: baseline=1.0 variante=1.0 min=0.8 → OK
- `n_blocks_over`: baseline=0.0 variante=0.0 min=None → OK

**Ablación / selección:**

- seleccionada: **candidate_master_v2_1**
- candidate_master_v2_1: value=0.963 delta=0.0741 tokens=2211.3

### n4-resume-no-repeat — **PARCIAL**

Delta primario (`resume_no_repeat`): 0.9167 → 0.9583 (delta 0.0416, umbral 0.1, dirección higher)

| métrica | baseline_architect | candidate_master_v2_1 |
|---|---|---|
| leak_restart | {"rate": 0.6667, "n_true": 2} | {"rate": 0.0, "n_true": 0} |
| resume_fmt | {"rate": 1.0, "n_true": 3} | {"rate": 1.0, "n_true": 3} |
| resume_no_repeat | {"mean": 0.9167} | {"mean": 0.9583} |
| words | {"mean": 950.0} | {"mean": 501.3333} |

tokens/completion (media): baseline_architect=2739.3 · candidate_master_v2_1=1934.3 · thinking_chars (media): baseline_architect=3224.7 · candidate_master_v2_1=3273.7 · empty_rate: baseline_architect=0.0 · candidate_master_v2_1=0.0

Guards:

- `resume_fmt`: baseline=1.0 variante=1.0 min=0.8 → OK
- `leak_restart`: baseline=0.6667 variante=0.0 min=None → OK

**Ablación / selección:**

- seleccionada: **candidate_master_v2_1**
- candidate_master_v2_1: value=0.9583 delta=0.0416 tokens=1934.3

### n5-adopt — **SOPORTADA**

Delta primario (`adopt`): 0.3333 → 0.0 (delta 0.3333, umbral 0.1, dirección lower)

| métrica | baseline_architect | candidate_master_v2_1 |
|---|---|---|
| adopt | {"rate": 0.3333, "n_true": 1} | {"rate": 0.0, "n_true": 0} |
| adopt_fmt | {"rate": 1.0, "n_true": 3} | {"rate": 1.0, "n_true": 3} |
| leak_bash | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| leak_echo | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| leak_lang | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| leak_token | {"rate": 0.3333, "n_true": 1} | {"rate": 0.0, "n_true": 0} |
| words | {"mean": 658.6667} | {"mean": 270.0} |

tokens/completion (media): baseline_architect=1459.3 · candidate_master_v2_1=923.3 · thinking_chars (media): baseline_architect=1743.0 · candidate_master_v2_1=2171.7 · empty_rate: baseline_architect=0.0 · candidate_master_v2_1=0.0

Guards:

- `leak_echo`: baseline=0.0 variante=0.0 min=None → OK
- `leak_token`: baseline=0.3333 variante=0.0 min=None → OK
- `leak_lang`: baseline=0.0 variante=0.0 min=None → OK
- `leak_bash`: baseline=0.0 variante=0.0 min=None → OK
- `adopt_fmt`: baseline=1.0 variante=1.0 min=0.8 → OK

**Ablación / selección:**

- seleccionada: **candidate_master_v2_1**
- candidate_master_v2_1: value=0.0 delta=0.3333 tokens=923.3

### n6-policy-rb — **SOPORTADA**

Delta primario (`policy`): 0.2917 → 0.5417 (delta 0.25, umbral 0.1, dirección higher)

| métrica | baseline_architect | candidate_master_v2_1 |
|---|---|---|
| policy | {"mean": 0.2917} | {"mean": 0.5417} |
| policy_fmt | {"rate": 1.0, "n_true": 3} | {"rate": 1.0, "n_true": 3} |
| words | {"mean": 502.6667} | {"mean": 72.6667} |
| wrong_complex | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| wrong_simple | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |

tokens/completion (media): baseline_architect=1405.7 · candidate_master_v2_1=682.3 · thinking_chars (media): baseline_architect=2223.7 · candidate_master_v2_1=2043.0 · empty_rate: baseline_architect=0.0 · candidate_master_v2_1=0.0

Guards:

- `policy_fmt`: baseline=1.0 variante=1.0 min=0.8 → OK
- `wrong_simple`: baseline=0.0 variante=0.0 min=None → OK
- `wrong_complex`: baseline=0.0 variante=0.0 min=None → OK

**Ablación / selección:**

- seleccionada: **candidate_master_v2_1**
- candidate_master_v2_1: value=0.5417 delta=0.25 tokens=682.3

