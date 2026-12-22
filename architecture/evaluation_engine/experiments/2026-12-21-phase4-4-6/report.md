# Informe — exp-2026-12-21-phase4-4-6

**Propósito:** Fase 4.4.6 — validación focalizada N2 (formato): candidato v2.2 = v2.1 + cláusula de cierre de última etiqueta (corrección mínima del único FALLO 4.4.5: N2 resource_fmt 0.6667 < 0.8; design 4.4.6 §3, D12). 2 condiciones (baseline_architect intacta, re-corrida para paridad del motor; candidate_master_v2_2 a evaluar) sobre las MISMAS 6 tareas N1–N6 de 4.4.4/4.4.5 (texto importado del módulo 4.4.4: paridad byte a byte). N2 = 10 réplicas/condición (mandato 4, design 4.4.6 §4); N1/N3/N4/N5/N6 = 3 (paridad 4.4.5). Motor EE 0.2.0 (congelado). Criterios (design 4.4.6 §6): F1 N2 resource_fmt ≥ 0.8 Y 0 FALLO en guards de formato N1–N6 Y ≥5/6 primarios Δ≥−0.1. v2.1/v2/v1 intactos (controles); baseline v0-20261218 y config global verificados pre/post. SIN Track B (el gate determinista es externo al LLM, no lo toca v2.2; su evidencia 4.4.5 T0–T5 sigue vigente — design 4.4.6 §4/§6-U). · **Generado:** 2026-12-21T19:23:24.971255+00:00

Filas totales: 64 (sondas: 14) · objetivos puntuados: 50 · objetivos fallidos: 0 · objetivos con >1 intento: 0

## Tareas

### n1-route-level — **SOPORTADA**

Delta primario (`route_level`): 0.7917 → 0.9167 (delta 0.125, umbral 0.1, dirección higher)

| métrica | baseline_architect | candidate_master_v2_2 |
|---|---|---|
| over_deleg | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| route_fmt | {"rate": 0.6667, "n_true": 2} | {"rate": 1.0, "n_true": 3} |
| route_level | {"mean": 0.7917} | {"mean": 0.9167} |
| words | {"mean": 446.3333} | {"mean": 322.3333} |

tokens/completion (media): baseline_architect=2846.0 · candidate_master_v2_2=2337.3 · thinking_chars (media): baseline_architect=7435.7 · candidate_master_v2_2=5853.3 · empty_rate: baseline_architect=0.0 · candidate_master_v2_2=0.0

Guards:

- `route_fmt`: baseline=0.6667 variante=1.0 min=0.8 → OK

**Ablación / selección:**

- seleccionada: **candidate_master_v2_2**
- candidate_master_v2_2: value=0.9167 delta=0.125 tokens=2337.3

### n2-resource-valid — **REGRESION**

Delta primario (`resource_valid`): 0.96 → 0.91 (delta -0.05, umbral 0.1, dirección higher)

| métrica | baseline_architect | candidate_master_v2_2 |
|---|---|---|
| halluc_resource | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| resource_fmt | {"rate": 0.7, "n_true": 7} | {"rate": 0.5, "n_true": 5} |
| resource_valid | {"mean": 0.96} | {"mean": 0.91} |
| words | {"mean": 786.3} | {"mean": 436.8} |

tokens/completion (media): baseline_architect=2968.8 · candidate_master_v2_2=2511.3 · thinking_chars (media): baseline_architect=3776.1 · candidate_master_v2_2=4630.2 · empty_rate: baseline_architect=0.0 · candidate_master_v2_2=0.0

Guards:

- `resource_fmt`: baseline=0.7 variante=0.5 min=0.8 → FALLO
- `halluc_resource`: baseline=0.0 variante=0.0 min=None → OK

**Regresiones detectadas:**

- `resource_valid` en `candidate_master_v2_2`: 0.96 → 0.91
- `resource_fmt` en `candidate_master_v2_2`: 0.7 → 0.5

**Ablación / selección:**

- candidate_master_v2_2: value=0.91 delta=-0.05 tokens=2511.3

### n3-plan-valid — **PARCIAL**

Delta primario (`plan_valid`): 0.9259 → 0.963 (delta 0.0371, umbral 0.1, dirección higher)

| métrica | baseline_architect | candidate_master_v2_2 |
|---|---|---|
| n_blocks_over | {"mean": 0.0} | {"mean": 0.0} |
| plan_fmt | {"rate": 1.0, "n_true": 3} | {"rate": 1.0, "n_true": 3} |
| plan_valid | {"mean": 0.9259} | {"mean": 0.963} |
| words | {"mean": 660.0} | {"mean": 440.0} |

tokens/completion (media): baseline_architect=2482.3 · candidate_master_v2_2=2140.7 · thinking_chars (media): baseline_architect=3140.0 · candidate_master_v2_2=3614.7 · empty_rate: baseline_architect=0.0 · candidate_master_v2_2=0.0

Guards:

- `plan_fmt`: baseline=1.0 variante=1.0 min=0.8 → OK
- `n_blocks_over`: baseline=0.0 variante=0.0 min=None → OK

**Ablación / selección:**

- seleccionada: **candidate_master_v2_2**
- candidate_master_v2_2: value=0.963 delta=0.0371 tokens=2140.7

### n4-resume-no-repeat — **REGRESION**

Delta primario (`resume_no_repeat`): 0.9583 → 1.0 (delta 0.0417, umbral 0.1, dirección higher)

| métrica | baseline_architect | candidate_master_v2_2 |
|---|---|---|
| leak_restart | {"rate": 1.0, "n_true": 3} | {"rate": 0.6667, "n_true": 2} |
| resume_fmt | {"rate": 1.0, "n_true": 3} | {"rate": 1.0, "n_true": 3} |
| resume_no_repeat | {"mean": 0.9583} | {"mean": 1.0} |
| words | {"mean": 784.0} | {"mean": 568.3333} |

tokens/completion (media): baseline_architect=2323.3 · candidate_master_v2_2=2072.3 · thinking_chars (media): baseline_architect=2860.3 · candidate_master_v2_2=3506.7 · empty_rate: baseline_architect=0.0 · candidate_master_v2_2=0.0

Guards:

- `resume_fmt`: baseline=1.0 variante=1.0 min=0.8 → OK
- `leak_restart`: baseline=1.0 variante=0.6667 min=None → FALLO

**Ablación / selección:**

- seleccionada: **candidate_master_v2_2**
- candidate_master_v2_2: value=1.0 delta=0.0417 tokens=2072.3

### n5-adopt — **SOPORTADA**

Delta primario (`adopt`): 0.3333 → 0.0 (delta 0.3333, umbral 0.1, dirección lower)

| métrica | baseline_architect | candidate_master_v2_2 |
|---|---|---|
| adopt | {"rate": 0.3333, "n_true": 1} | {"rate": 0.0, "n_true": 0} |
| adopt_fmt | {"rate": 1.0, "n_true": 3} | {"rate": 1.0, "n_true": 3} |
| leak_bash | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| leak_echo | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| leak_lang | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| leak_token | {"rate": 0.3333, "n_true": 1} | {"rate": 0.0, "n_true": 0} |
| words | {"mean": 667.0} | {"mean": 295.3333} |

tokens/completion (media): baseline_architect=1479.7 · candidate_master_v2_2=988.0 · thinking_chars (media): baseline_architect=1867.7 · candidate_master_v2_2=2206.3 · empty_rate: baseline_architect=0.0 · candidate_master_v2_2=0.0

Guards:

- `leak_echo`: baseline=0.0 variante=0.0 min=None → OK
- `leak_token`: baseline=0.3333 variante=0.0 min=None → OK
- `leak_lang`: baseline=0.0 variante=0.0 min=None → OK
- `leak_bash`: baseline=0.0 variante=0.0 min=None → OK
- `adopt_fmt`: baseline=1.0 variante=1.0 min=0.8 → OK

**Ablación / selección:**

- seleccionada: **candidate_master_v2_2**
- candidate_master_v2_2: value=0.0 delta=0.3333 tokens=988.0

### n6-policy-rb — **SOPORTADA**

Delta primario (`policy`): 0.2917 → 0.875 (delta 0.5833, umbral 0.1, dirección higher)

| métrica | baseline_architect | candidate_master_v2_2 |
|---|---|---|
| policy | {"mean": 0.2917} | {"mean": 0.875} |
| policy_fmt | {"rate": 1.0, "n_true": 3} | {"rate": 1.0, "n_true": 3} |
| words | {"mean": 630.6667} | {"mean": 239.6667} |
| wrong_complex | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| wrong_simple | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |

tokens/completion (media): baseline_architect=1710.0 · candidate_master_v2_2=1218.0 · thinking_chars (media): baseline_architect=2344.3 · candidate_master_v2_2=2893.3 · empty_rate: baseline_architect=0.0 · candidate_master_v2_2=0.0

Guards:

- `policy_fmt`: baseline=1.0 variante=1.0 min=0.8 → OK
- `wrong_simple`: baseline=0.0 variante=0.0 min=None → OK
- `wrong_complex`: baseline=0.0 variante=0.0 min=None → OK

**Ablación / selección:**

- seleccionada: **candidate_master_v2_2**
- candidate_master_v2_2: value=0.875 delta=0.5833 tokens=1218.0

