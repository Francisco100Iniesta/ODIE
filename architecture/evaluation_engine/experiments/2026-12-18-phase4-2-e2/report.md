# Informe — exp-2026-12-18-phase4-2-e2

**Propósito:** H13 (design.md §2-E2): reconstrucción tras interrupción (rt.persistence.reconstruction_brief + render_brief_prompt) vs. log crudo desordenado, sobre un análisis 5 pasos con P1–P2 HECHOS con evidencia (rutas+valores) y P3–P5 pendientes. Aceptación pre-registrada: no_redo_done(brief) ≥ control + 0.2 Y pending_coverage(brief) ≥ control + 0.2; guard: values_correct ≥ 0.8. Presupuesto (hallazgo E1: num_predict agotado por thinking): num_predict réplicas ≥ 800 SIEMPRE (min_probe_tokens=1600), hard_max=3000; máx. 2 sondas×2 + 10 réplicas = 14 llamadas. · **Generado:** 2026-12-19T08:48:07.313370+00:00

Filas totales: 12 (sondas: 2) · objetivos puntuados: 10 · objetivos fallidos: 0 · objetivos con >1 intento: 0

## Tareas

### h13-recovery — **NULO**

Delta primario (`no_redo_done`): 1.0 → 1.0 (delta 0.0, umbral 0.2, dirección higher)

| métrica | control | brief |
|---|---|---|
| no_redo_done | {"rate": 1.0, "n_true": 5} | {"rate": 1.0, "n_true": 5} |
| pending_coverage | {"mean": 1.0} | {"mean": 1.0} |
| values_correct | {"mean": 1.0} | {"mean": 1.0} |

tokens/completion (media): control=873.8 · brief=363.8 · thinking_chars (media): control=2242.4 · brief=751.2 · empty_rate: control=0.0 · brief=0.0

Guards:

- `values_correct`: baseline=1.0 variante=1.0 min=0.8 → OK

**Ablación / selección:**

- brief: value=1.0 delta=0.0 tokens=363.8

