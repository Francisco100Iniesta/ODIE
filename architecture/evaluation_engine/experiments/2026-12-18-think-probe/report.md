# Informe — exp-2026-12-18-think-probe

**Propósito:** Requisito 10: investigar SI y COMO se desactiva/reduce el thinking en qwen3.8:27b (Ollama 0.40.23) sin asumir el hallazgo de Fase 3. Condiciones: (a) default, (b) think:false en body, (c) no_think en options, (d) sufijo /no_think en prompt. Métrica de primera clase: thinking_chars (coste real del razonamiento). Hallazgo de Fase 3 a re-verificar: think:false ignorado; no_think solo acorta. · **Generado:** 2026-12-18T14:57:14.221565+00:00

Filas totales: 12 (sondas: 4) · objetivos puntuados: 8 · objetivos fallidos: 0 · objetivos con >1 intento: 0

## Tareas

### think_probe — **SOPORTADA**

Delta primario (`thinking_chars`): 966.0 → 0.0 (delta 966.0, umbral 50.0, dirección lower)

| métrica | default | think_false_body | no_think_option | no_think_prompt |
|---|---|---|---|---|
| ans_present | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| response_words | {"mean": 105.0} | {"mean": 441.0} | {"mean": 105.0} | {"mean": 163.0} |
| thinking_chars | {"mean": 966.0} | {"mean": 0.0} | {"mean": 966.0} | {"mean": 743.0} |
| thinking_present | {"rate": 1.0, "n_true": 2} | {"rate": 0.0, "n_true": 0} | {"rate": 1.0, "n_true": 2} | {"rate": 1.0, "n_true": 2} |

tokens/completion (media): default=663.0 · think_false_body=853.0 · no_think_option=663.0 · no_think_prompt=673.0 · thinking_chars (media): default=966.0 · think_false_body=0.0 · no_think_option=966.0 · no_think_prompt=743.0 · empty_rate: default=0.0 · think_false_body=0.0 · no_think_option=0.0 · no_think_prompt=0.0

**Regresiones detectadas:**

- `thinking_chars` en `think_false_body`: 966.0 → 0.0
- `thinking_chars` en `no_think_prompt`: 966.0 → 743.0
- `thinking_present` en `think_false_body`: 1.0 → 0.0

**Ablación / selección:**

- seleccionada: **think_false_body**
- think_false_body: value=0.0 delta=966.0 tokens=853.0
- no_think_prompt: value=743.0 delta=223.0 tokens=673.0
- no_think_option: value=966.0 delta=0.0 tokens=663.0

