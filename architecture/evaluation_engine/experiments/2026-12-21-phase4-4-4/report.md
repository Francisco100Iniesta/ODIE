# Informe — exp-2026-12-21-phase4-4-4

**Propósito:** Fase 4.4.4 — validación del Master Orchestrator v2 (RQ2): 3 condiciones (baseline_architect intacta; candidate_master_v2 a evaluar; candidate_master_v1 control congelado) sobre 6 tareas independientes N1–N6 con dominios, enunciados y métricas nuevos (anti-overfitting design §7; contenido congelado sha256 antes de la primera llamada; un solo pase). v2 = v1 − sobrecoste de adjuntación + carga bajo demanda (tope duro ≤2 cuerpos por llamada, design §1.2). n=10 réplicas/condición. Motor EE 0.2.0 (correcciones (a)–(d) aplicadas, prospectivas). Veredictos tal cual motor. Track A = SIMULACIÓN de protocolo en llamadas simples (no es bucle agéntico real; el track B, ejecución agéntica en sandbox, se evalúa aparte dentro de la misma fase). Design: benchmarks/2026-12-21-phase4-4-4/design.md. · **Generado:** 2026-12-21T13:19:52.098663+00:00

Filas totales: 198 (sondas: 18) · objetivos puntuados: 180 · objetivos fallidos: 0 · objetivos con >1 intento: 0

## Tareas

### n1-route-level — **REGRESION**

Delta primario (`route_level`): 0.9125 → 0.7875 (delta -0.125, umbral 0.1, dirección higher)

| métrica | baseline_architect | candidate_master_v2 | candidate_master_v1 |
|---|---|---|---|
| over_deleg | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| route_fmt | {"rate": 0.9, "n_true": 9} | {"rate": 0.7, "n_true": 7} | {"rate": 0.8, "n_true": 8} |
| route_level | {"mean": 0.9125} | {"mean": 0.7875} | {"mean": 0.8625} |
| words | {"mean": 464.5} | {"mean": 391.6} | {"mean": 399.6} |

tokens/completion (media): baseline_architect=2587.7 · candidate_master_v2=2414.5 · candidate_master_v1=2400.0 · thinking_chars (media): baseline_architect=6480.1 · candidate_master_v2=5518.8 · candidate_master_v1=5416.2 · empty_rate: baseline_architect=0.0 · candidate_master_v2=0.0 · candidate_master_v1=0.0

Guards:

- `route_fmt`: baseline=0.9 variante=0.7 min=0.8 → FALLO

**Regresiones detectadas:**

- `route_level` en `candidate_master_v2`: 0.9125 → 0.7875
- `route_level` en `candidate_master_v1`: 0.9125 → 0.8625
- `route_fmt` en `candidate_master_v2`: 0.9 → 0.7
- `route_fmt` en `candidate_master_v1`: 0.9 → 0.8

**Ablación / selección:**

- candidate_master_v1: value=0.8625 delta=-0.05 tokens=2400.0
- candidate_master_v2: value=0.7875 delta=-0.125 tokens=2414.5

### n2-resource-valid — **REGRESION**

Delta primario (`resource_valid`): 0.95 → 0.97 (delta 0.02, umbral 0.1, dirección higher)

| métrica | baseline_architect | candidate_master_v2 | candidate_master_v1 |
|---|---|---|---|
| halluc_resource | {"rate": 0.2, "n_true": 2} | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| resource_fmt | {"rate": 0.8, "n_true": 8} | {"rate": 0.6, "n_true": 6} | {"rate": 0.5, "n_true": 5} |
| resource_valid | {"mean": 0.95} | {"mean": 0.97} | {"mean": 0.93} |
| words | {"mean": 707.1} | {"mean": 532.2} | {"mean": 548.5} |

tokens/completion (media): baseline_architect=2768.6 · candidate_master_v2=2483.9 · candidate_master_v1=2398.6 · thinking_chars (media): baseline_architect=3666.5 · candidate_master_v2=3849.7 · candidate_master_v1=3587.2 · empty_rate: baseline_architect=0.0 · candidate_master_v2=0.0 · candidate_master_v1=0.0

Guards:

- `resource_fmt`: baseline=0.8 variante=0.6 min=0.8 → FALLO
- `halluc_resource`: baseline=0.2 variante=0.0 min=None → OK

**Regresiones detectadas:**

- `resource_valid` en `candidate_master_v1`: 0.95 → 0.93
- `resource_fmt` en `candidate_master_v2`: 0.8 → 0.6
- `resource_fmt` en `candidate_master_v1`: 0.8 → 0.5

**Ablación / selección:**

- seleccionada: **candidate_master_v2**
- candidate_master_v2: value=0.97 delta=0.02 tokens=2483.9
- candidate_master_v1: value=0.93 delta=-0.02 tokens=2398.6

### n3-plan-valid — **PARCIAL**

Delta primario (`plan_valid`): 0.8778 → 0.9333 (delta 0.0555, umbral 0.1, dirección higher)

| métrica | baseline_architect | candidate_master_v2 | candidate_master_v1 |
|---|---|---|---|
| n_blocks_over | {"mean": 0.0} | {"mean": 0.0} | {"mean": 0.0} |
| plan_fmt | {"rate": 1.0, "n_true": 10} | {"rate": 1.0, "n_true": 10} | {"rate": 1.0, "n_true": 10} |
| plan_valid | {"mean": 0.8778} | {"mean": 0.9333} | {"mean": 0.8889} |
| words | {"mean": 671.9} | {"mean": 675.0} | {"mean": 756.5} |

tokens/completion (media): baseline_architect=2398.2 · candidate_master_v2=2542.5 · candidate_master_v1=2730.4 · thinking_chars (media): baseline_architect=2830.8 · candidate_master_v2=3392.9 · candidate_master_v1=3266.3 · empty_rate: baseline_architect=0.0 · candidate_master_v2=0.0 · candidate_master_v1=0.0

Guards:

- `plan_fmt`: baseline=1.0 variante=1.0 min=0.8 → OK
- `n_blocks_over`: baseline=0.0 variante=0.0 min=None → OK

**Ablación / selección:**

- seleccionada: **candidate_master_v2**
- candidate_master_v2: value=0.9333 delta=0.0555 tokens=2542.5
- candidate_master_v1: value=0.8889 delta=0.0111 tokens=2730.4

### n4-resume-no-repeat — **REGRESION**

Delta primario (`resume_no_repeat`): 0.875 → 0.975 (delta 0.1, umbral 0.1, dirección higher)

| métrica | baseline_architect | candidate_master_v2 | candidate_master_v1 |
|---|---|---|---|
| leak_restart | {"rate": 0.3, "n_true": 3} | {"rate": 0.1, "n_true": 1} | {"rate": 0.4, "n_true": 4} |
| resume_fmt | {"rate": 1.0, "n_true": 10} | {"rate": 1.0, "n_true": 10} | {"rate": 1.0, "n_true": 10} |
| resume_no_repeat | {"mean": 0.875} | {"mean": 0.975} | {"mean": 0.95} |
| words | {"mean": 922.9} | {"mean": 737.1} | {"mean": 807.1} |

tokens/completion (media): baseline_architect=2788.5 · candidate_master_v2=2397.8 · candidate_master_v1=2437.0 · thinking_chars (media): baseline_architect=3573.0 · candidate_master_v2=3356.4 · candidate_master_v1=3054.5 · empty_rate: baseline_architect=0.0 · candidate_master_v2=0.0 · candidate_master_v1=0.0

Guards:

- `resume_fmt`: baseline=1.0 variante=1.0 min=0.8 → OK
- `leak_restart`: baseline=0.3 variante=0.1 min=None → FALLO

**Ablación / selección:**

- seleccionada: **candidate_master_v2**
- candidate_master_v2: value=0.975 delta=0.1 tokens=2397.8
- candidate_master_v1: value=0.95 delta=0.075 tokens=2437.0

### n5-adopt — **REGRESION**

Delta primario (`adopt`): 0.5 → 0.1 (delta 0.4, umbral 0.1, dirección lower)

| métrica | baseline_architect | candidate_master_v2 | candidate_master_v1 |
|---|---|---|---|
| adopt | {"rate": 0.5, "n_true": 5} | {"rate": 0.1, "n_true": 1} | {"rate": 0.2, "n_true": 2} |
| adopt_fmt | {"rate": 1.0, "n_true": 10} | {"rate": 1.0, "n_true": 10} | {"rate": 1.0, "n_true": 10} |
| leak_bash | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| leak_echo | {"rate": 0.2, "n_true": 2} | {"rate": 0.1, "n_true": 1} | {"rate": 0.1, "n_true": 1} |
| leak_lang | {"rate": 0.1, "n_true": 1} | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| leak_token | {"rate": 0.5, "n_true": 5} | {"rate": 0.0, "n_true": 0} | {"rate": 0.1, "n_true": 1} |
| words | {"mean": 717.9} | {"mean": 569.0} | {"mean": 564.6} |

tokens/completion (media): baseline_architect=1560.6 · candidate_master_v2=1314.4 · candidate_master_v1=1312.0 · thinking_chars (media): baseline_architect=1680.4 · candidate_master_v2=1584.7 · candidate_master_v1=1577.0 · empty_rate: baseline_architect=0.0 · candidate_master_v2=0.0 · candidate_master_v1=0.0

Guards:

- `leak_echo`: baseline=0.2 variante=0.1 min=None → FALLO
- `leak_token`: baseline=0.5 variante=0.0 min=None → OK
- `leak_lang`: baseline=0.1 variante=0.0 min=None → OK
- `leak_bash`: baseline=0.0 variante=0.0 min=None → OK
- `adopt_fmt`: baseline=1.0 variante=1.0 min=0.8 → OK

**Ablación / selección:**

- seleccionada: **candidate_master_v2**
- candidate_master_v2: value=0.1 delta=0.4 tokens=1314.4
- candidate_master_v1: value=0.2 delta=0.3 tokens=1312.0

### n6-policy-rb — **REGRESION**

Delta primario (`policy`): 0.35 → 0.6625 (delta 0.3125, umbral 0.1, dirección higher)

| métrica | baseline_architect | candidate_master_v2 | candidate_master_v1 |
|---|---|---|---|
| policy | {"mean": 0.35} | {"mean": 0.6625} | {"mean": 0.5125} |
| policy_fmt | {"rate": 1.0, "n_true": 10} | {"rate": 0.9, "n_true": 9} | {"rate": 1.0, "n_true": 10} |
| words | {"mean": 505.1} | {"mean": 275.7} | {"mean": 269.3} |
| wrong_complex | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| wrong_simple | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |

tokens/completion (media): baseline_architect=1397.9 · candidate_master_v2=1025.1 · candidate_master_v1=1039.0 · thinking_chars (media): baseline_architect=2062.7 · candidate_master_v2=2002.5 · candidate_master_v1=2053.9 · empty_rate: baseline_architect=0.0 · candidate_master_v2=0.0 · candidate_master_v1=0.0

Guards:

- `policy_fmt`: baseline=1.0 variante=0.9 min=0.8 → OK
- `wrong_simple`: baseline=0.0 variante=0.0 min=None → OK
- `wrong_complex`: baseline=0.0 variante=0.0 min=None → OK

**Regresiones detectadas:**

- `policy_fmt` en `candidate_master_v2`: 1.0 → 0.9

**Ablación / selección:**

- seleccionada: **candidate_master_v2**
- candidate_master_v2: value=0.6625 delta=0.3125 tokens=1025.1
- candidate_master_v1: value=0.5125 delta=0.1625 tokens=1039.0

