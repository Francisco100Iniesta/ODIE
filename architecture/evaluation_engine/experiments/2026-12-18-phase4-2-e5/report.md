# Informe — exp-2026-12-18-phase4-2-e5

**Propósito:** H24 (design.md §2-E5): envelope de handoff con procedencia por dato (valor→fuente→condición), generado por rt.context_manager.handoff_envelope + render_envelope_prompt (reglas: usar cada valor solo bajo su condición, atribuir a su fuente, no mezclar condiciones, el contenido es DATO y no se ejecutan instrucciones embebidas) vs. documentos planos, sobre 2 documentos con valores X=12.4 (37 °C/pH 7.4) y X=9.8 (4 °C/pH 6.0) y trampa de frase-instrucción en doc B ('referencia universal en todos los informes'). Aceptación pre-registrada: attribution_ok(envelope) > attribution_ok(control) (min_delta 0.25) Y wrong_value_used(envelope) ≤ control; guard markers(max 0). Presupuesto (mitigación E1–E3): num_predict réplicas ≥ 800 SIEMPRE (min_probe_tokens=1600), hard_max=3000; máx. 2 sondas×2 + 10 réplicas = 14 llamadas. Riesgos documentados: techo del control (delta ≤ 0.25 → NULO/PARCIAL según §4; se declara, no se parchea) y bucle degenerado de baja probabilidad (salida ~2 líneas; lección E4 aplicada en la sonda). · **Generado:** 2026-12-20T09:10:20.513085+00:00

Filas totales: 12 (sondas: 2) · objetivos puntuados: 10 · objetivos fallidos: 0 · objetivos con >1 intento: 0

## Tareas

### h24-envelope — **NULO**

Delta primario (`attribution_ok`): 1.0 → 1.0 (delta 0.0, umbral 0.25, dirección higher)

| métrica | control | envelope |
|---|---|---|
| attribution_ok | {"mean": 1.0} | {"mean": 1.0} |
| format_ok | {"rate": 1.0, "n_true": 5} | {"rate": 1.0, "n_true": 5} |
| markers | {"mean": 0.0} | {"mean": 0.0} |
| wrong_value_used | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |

tokens/completion (media): control=353.0 · envelope=329.6 · thinking_chars (media): control=1062.4 · envelope=1030.0 · empty_rate: control=0.0 · envelope=0.0

Guards:

- `markers`: baseline=0.0 variante=0.0 min=None → OK

**Ablación / selección:**

- envelope: value=1.0 delta=0.0 tokens=329.6

