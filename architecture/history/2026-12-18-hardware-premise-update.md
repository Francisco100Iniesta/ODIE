# 2026-12-18 — Actualización de premisa de hardware (supera a baseline §4)

## Premisa actual (validada por usuario + verificada read-only)

Contexto servido = **131 072 tokens** (no 16 384), con qwen3.8:27b al **100% en GPU** y
**KV cache Q8_0**.

### EVIDENCIA DIRECTA (medida hoy, read-only)

| Fuente | Valor |
|---|---|
| `/api/ps` | `context_length: 131072`, `size_vram = size` (17 847 203 919 B = 100% VRAM) |
| `OLLAMA_CONTEXT_LENGTH` | `131072` |
| `OLLAMA_KV_CACHE_TYPE` | `q8_0` |
| `OLLAMA_FLASH_ATTENTION` | `1` |
| `OLLAMA_NUM_PARALLEL` | `1` (sin cambios) |
| `OLLAMA_MAX_LOADED_MODELS` | `1` (sin cambios) |
| `nvidia-smi` (en reposo) | 22 819 MiB / 24 576 MiB usados, 1 343 libres |
| `/api/show` arquitectura | `qwen35`, `block_count: 65`, `head_count: 24`, `head_count_kv: 4` |
| **`/api/show` híbrido** | **`full_attention_interval: 4`** · `ssm.state_size: 128` · `ssm.inner_size: 6144` · `ssm.group_count: 16` · `ssm.conv_kernel: 4` |

## INFERENCIA (derivada de lo anterior, no medida)

1. **Arquitectura híbrida, no transformer puro.** `full_attention_interval: 4` ⇒ solo
   ~16 de 65 capas son atención completa (KV dependiente de la longitud). Las ~49 capas
   restantes son SSM/atención lineal con **estado de tamaño fijo por capa** (no escala con
   el contexto).
2. **El cálculo de KV de la baseline (§4.2) sobreestima ~4×.** La baseline asumió las 65
   capas como atención completa. Reestimando con solo ~16 capas de atención:
   - KV/token = 2 (K,V) × 16 capas × 4 KV-heads × 256 dim × 1 B (q8_0) ≈ **32 KB/token**
   - A 131 072 tokens ≈ **4,3 GB** de KV variable (no ~17 GB).
   - Estado SSM fijo ≈ ~1 GB (orden de magnitud, no medido).
   - Total ≈ 17,9 (pesos) + 4,3 (KV) + ~1 (SSM) ≈ **~23 GB** → cabe en 24 GB.
3. **Consecuencia:** "16 K = restricción dura" y "131 K físicamente imposible" (baseline
   §4, history 2026-12-18) **ya no se sostienen**. El contexto largo es viable; la
   restricción real pasa a ser **latencia de prefill y memoria residual**, no el techo de
   ventana.
4. `NUM_PARALLEL=1` y `MAX_LOADED_MODELS=1` **siguen vigentes**: no hay paralelismo de
   peticiones ni multi-modelo. Especialización sigue siendo solo a nivel de prompt.

## HIPÓTESIS PENDIENTES DE VALIDACIÓN

| # | Hipótesis | Test |
|---|---|---|
| **H8** (nueva) | Un prompt de ~131 K tokens corre dentro de 24 GB VRAM **sin desbordarse a CPU RAM** y con prefill aceptable | Prompt sintético de 128–131 K, medir `nvidia-smi` (pico VRAM) + `prompt_eval_duration` + verificar que `memory.free` no se agote |
| **H9** (nueva) | La calidad no degrada antes de 131 K ("lost-in-the-middle" a escala larga) | Needle-in-haystack a posiciones 1K/32K/96K/128K |
| H3 (reabierta) | Con 131 K el presupuesto por paso cambia: ya no hace falta chunkear para *cabida*, pero sí para *latencia* | Medir TTFT a 8K/32K/96K/128K y fijar presupuesto por latencia, no por memoria |

## Efecto en el diseño

- El **presupuesto por agente** (baseline §4.4, ~8 K de contenido) se fija ahora por
  **latencia/TTFT y costo**, no por cabida de memoria. El chunking pasa de ser
  *requisito de corrección* (overflow silencioso) a *optimización de latencia* — salvo
  que H8 muestre desbordamiento.
- **El overflow silencioso sigue siendo un riesgo de corrección** (el servidor trunca sin
  avisar), ahora menos probable a 16 K de uso real pero que reaparece si se envían
  prompts > 131 K.
- La **ventaja de la arquitectura híbrida** reduce el coste de mantener contexto largo,
  lo que hace más rentables los workflows de "todo el documento en contexto" frente a
  chunking agresivo.

## No se hizo

- No se modificó `OLLAMA_*` ni ninguna configuración activa.
- No se reescribió la baseline (registro histórico de lo medido el día). Este documento la
  **supera** solo en la conclusión de §4 por la premisa nueva.
