# Informe — exp-2026-12-18-ee-selftest

**Propósito:** Self-test funcional del EE (requirement 18): recorrido completo del pipeline (sonda de presupuesto -> réplicas -> guardado incremental -> scoring baseline-first -> veredicto) con 2 condiciones (control vs. instrucción explícita de formato) y 2 réplicas. La condición 'strict' debería mejorar el cumplimiento de formato (bullets) sin empeorar la extensión. · **Generado:** 2026-12-18T14:54:22.015345+00:00

Filas totales: 7 (sondas: 3) · objetivos puntuados: 4 · objetivos fallidos: 0 · objetivos con >1 intento: 0

## Tareas

### summarize — **REGRESION**

Delta primario (`all_bullets`): 0.0 → 1.0 (delta 1.0, umbral 0.25, dirección higher)

| métrica | plain | strict |
|---|---|---|
| all_bullets | {"rate": 0.0, "n_true": 0} | {"rate": 1.0, "n_true": 2} |
| bullets_ok | {"rate": 0.0, "n_true": 0} | {"rate": 1.0, "n_true": 2} |
| words | {"mean": 54.0} | {"mean": 31.0} |

tokens/completion (media): plain=578.0 · strict=1199.0 · thinking_chars (media): plain=1288.0 · strict=2978.0 · empty_rate: plain=0.0 · strict=0.0

Guards:

- `words`: baseline=54.0 variante=31.0 min=5 → OK

**Regresiones detectadas:**

- `words` en `strict`: 54.0 → 31.0

**Ablación / selección:**

- seleccionada: **strict**
- strict: value=1.0 delta=1.0 tokens=1199.0

