# Informe — exp-2026-12-18-phase4-2-e3

**Propósito:** H22 (design.md §2-E3): context manifest (budget + capas + prioridad + orden, generado por rt.context_manager.make_manifest + render_context_prompt) vs. texto crudo, para extraer 3 hallazgos cuantitativos (GT) de un texto de laboratorio ~1 K palabras con 4 distractores numéricos. Aceptación pre-registrada: jaccard(manifest) ≥ 0.75 Y correct ≥ correct_control Y (completion_tokens O thinking) ≤ control. Métrica exploratoria (no decisional): distractor_rejection. Presupuesto (mitigación E1/E2): num_predict réplicas ≥ 800 SIEMPRE (min_probe_tokens=1600), hard_max=3000; máx. 2 sondas×2 + 10 réplicas = 14 llamadas. Riesgo de efecto techo DOCUMENTADO (techo de precisión y de variabilidad por formato estricto; si el control no reproduce el fallo objetivo → NULO según régimen §4, se declara). · **Generado:** 2026-12-19T09:09:04.383659+00:00

Filas totales: 12 (sondas: 2) · objetivos puntuados: 10 · objetivos fallidos: 0 · objetivos con >1 intento: 0

## Tareas

### h22-manifest — **NULO**

Delta primario (`correct`): 1.0 → 1.0 (delta 0.0, umbral 0.0, dirección higher)

| métrica | control | manifest |
|---|---|---|
| completion_tokens | {"mean": 383.0} | {"mean": 362.2} |
| correct | {"mean": 1.0} | {"mean": 1.0} |
| distractor_rejection | {"mean": 0.0} | {"mean": 0.0} |
| findings_set | {"distinct_sets": 1, "jaccard_mean": 1.0} | {"distinct_sets": 1, "jaccard_mean": 1.0} |
| thinking_chars | {"mean": 1209.8} | {"mean": 1115.4} |

tokens/completion (media): control=383.0 · manifest=362.2 · thinking_chars (media): control=1209.8 · manifest=1115.4 · empty_rate: control=0.0 · manifest=0.0

**Ablación / selección:**

- manifest: value=1.0 delta=0.0 tokens=362.2

