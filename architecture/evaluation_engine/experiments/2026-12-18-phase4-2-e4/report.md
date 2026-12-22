# Informe — exp-2026-12-18-phase4-2-e4

**Propósito:** H23 (design.md §2-E4): jerarquía de compresión por capas (política generada por rt.context_manager.plan_compression + render_compression_policy: retención por capa + checklist MP + regla de no-pérdida crítica) vs. compresión uniforme ('a la mitad; mantén lo más importante') de un informe de 5 capas con 9 elementos críticos MP1–MP9 (números, rutas, decisiones, restricciones). Aceptación pre-registrada: retention(layers) > retention(control) (min_delta 0.05) Y no_critical_loss(layers) ≥ 0.8; guard: words(layers) ≤ words(control) × 1.3 (se evalúa sobre results.json en el checkpoint; no expresable como guard absoluta del motor). Parámetro operacional (declarado, no cambia criterios): usage_tokens=117964 (90 % de la ventana servida 131072) para activar plan_compression (umbral 80 %). Presupuesto (mitigación E1–E3): num_predict réplicas ≥ 800 SIEMPRE (min_probe_tokens=1600), hard_max=3000; máx. 2 sondas×2 + 10 réplicas = 14 llamadas. Riesgo de efecto techo DOCUMENTADO (control puede conservar la mayoría de los 9 MP → delta ≤ 0.05 → NULO/PARCIAL según régimen §4; se declara, no se parchea el protocolo). · **Generado:** 2026-12-19T22:24:59.514063+00:00

Filas totales: 13 (sondas: 3) · objetivos puntuados: 10 · objetivos fallidos: 5 · objetivos con >1 intento: 0

## Tareas

### h23-layers — **REGRESION**

Delta primario (`retention`): 1.0 → 0.0 (delta -1.0, umbral 0.05, dirección higher)

| métrica | control | layers |
|---|---|---|
| length_ratio | {"mean": 348.8} | {"mean": 0.0} |
| no_critical_loss | {"mean": 1.0} | {"mean": 0.0} |
| retention | {"mean": 1.0} | {"mean": 0.0} |

tokens/completion (media): control=1245.0 · layers=3000.0 · thinking_chars (media): control=2392.0 · layers=8674.8 · empty_rate: control=0.0 · layers=1.0

Guards:

- `no_critical_loss`: baseline=1.0 variante=0.0 min=0.8 → FALLO

**Regresiones detectadas:**

- `retention` en `layers`: 1.0 → 0.0
- `no_critical_loss` en `layers`: 1.0 → 0.0

**Ablación / selección:**

- layers: value=0.0 delta=-1.0 tokens=3000.0

