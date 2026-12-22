# Informe — exp-2026-12-18-phase4-2-e6

**Propósito:** H25 (design.md §2-E6): max_iterations=3 + resultado inmutable + detección de bucle (no repetir la misma candidata) + criterio de parada explícito (protocolo generado por rt.reasoning_budget.render_policy_prompt; módulo de la rutina rt.reasoning citada en design.md) vs. reflexión abierta ('corrige la regex hasta que pase los casos', sin límite ni protocolo de parada), sobre una tarea de regex inequívoca (SMP-NNNN-X, 3 casos: 2 válidos + 1 inválido) con formato de mostrado de iteraciones compartido (ITERACION <n> / CANDIDATA: <regex>). Aceptación pre-registrada: final_ok comparable (≥ control − 0.2) Y n_iterations(variant) ≤ control Y repeat_regex(variant) ≤ control; primaria repeat_regex (lower, min_delta 0.2 declarada en el build), guard final_ok (tolerance 0.2). Presupuesto (design.md §3 + mitigación E1–E5): 2 sondas + 10 réplicas = 12 llamadas ≤ max_calls 14, max_wall 2400 s, num_predict réplicas ≥ 800 SIEMPRE (min_probe_tokens=1600), hard_max=3000, regla anti-bucle E4. Riesgo documentado: techo del control (4ª vez, mecanismo E1–E5: control sin bucle → delta 0 → NULO según §4; se declara, no se parchea). · **Generado:** 2026-12-20T09:43:32.337503+00:00

Filas totales: 12 (sondas: 2) · objetivos puntuados: 10 · objetivos fallidos: 0 · objetivos con >1 intento: 0

## Tareas

### h25-iterations — **NULO**

Delta primario (`repeat_regex`): 0.0 → 0.0 (delta 0.0, umbral 0.2, dirección lower)

| métrica | control | bounded |
|---|---|---|
| completion_tokens | {"mean": 1465.6} | {"mean": 883.2} |
| final_ok | {"rate": 0.0, "n_true": 0} | {"rate": 1.0, "n_true": 5} |
| n_iterations | {"mean": 1.0} | {"mean": 1.0} |
| repeat_regex | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |

tokens/completion (media): control=1465.6 · bounded=883.2 · thinking_chars (media): control=2569.6 · bounded=1059.6 · empty_rate: control=0.0 · bounded=0.0

Guards:

- `final_ok`: baseline=0.0 variante=1.0 min=None → OK

**Regresiones detectadas:**

- `completion_tokens` en `bounded`: 1465.6 → 883.2

**Ablación / selección:**

- bounded: value=0.0 delta=0.0 tokens=883.2

