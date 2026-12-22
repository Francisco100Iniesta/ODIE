# Micro-test Fase 3 — H12 · H13 · H22 · H23

**Fecha:** 2026-12-18 · **Estado:** protocolo de ejecución
**Objetivo:** validar las 4 hipótesis priorizadas de síntesis-6 §5 con micro-tests
deterministas sobre Ollama `/api/generate`, control vs. variante, 5 réplicas por
condición, varianza como métrica.

## 1. Definiciones exactas (verificadas en los informes fuente)

| H | Definición literal | Fuente exacta |
|---|---|---|
| H12 | "Evidencia a disco + revisión independiente como gate de 'hecho' es medible (control vs. gate)" | `reports/2026-12-18-repo1-oh-my-openagent.md` §5 (H12); `reports/2026-12-18-synthesis-comparativa.md` §5 |
| H13 | "La regla de localidad de contexto + estado-a-disco (R1) reduce la recurrencia de fallos por saturación de contexto vs. control" | `reports/2026-12-18-synthesis-comparativa.md` §5 (H13); aserciones A1–A5 en `benchmarks/2026-12-18-incident-context-saturation.md` §3 |
| H22 | "Un context manifest (budget + capas + prioridad + orden) adjunto a cada skill reduce la variabilidad de salida (varianza entre réplicas) y el consumo de tokens en 20–40% respecto a la skill-equivalente solo-texto, medible en micro-test Fase 3" | `reports/2026-12-18-repo5-context-engineering.md` §4 (H22, basa T22/T28/T5) |
| H23 | "La jerarquía de compresión por capas (T4: history 50% > working 40% > context 30% > protocol 10% > system 0%, umbral 80%) preserva más información crítica en compactaciones de reports/ que compactación uniforme, medible con checklist de 'elementos must_preserve presentes' (5+ réplicas)" | `reports/2026-12-18-repo5-context-engineering.md` §4 (H23, basa T4/T6/T14) |

## 2. Entorno de ejecución (medido, no asumido)

| Parámetro | Valor | Fuente |
|---|---|---|
| Ollama | 0.40.23 | `/api/version` |
| Modelo | qwen3.8:27b · Q4_K_M · 27.3B · runner llamacpp · digest `aaee06c39dcf...` | `/api/show`, `/api/ps` |
| Ventana servida | **131 072** (100% VRAM, KV q8_0, FlashAttention=1) | `/api/ps` |
| Sampling (default servidor) | temperature 1.0, top_p 0.95, top_k 20 | `/api/show` parameters |
| Concurrency | `NUM_PARALLEL=1` → ejecución secuencial | history hardware-premise |
| Python | 3.15.3 (mamba env `ollama`), solo stdlib (`urllib`) — sin dependencias | — |

**Nota sobre varianza:** se conservan los parámetros de muestreo por defecto
(temp 1.0) porque la hipótesis se mide sobre la varianza de réplicas bajo
muestreo realista; si el sampling fuera determinista la métrica de varianza
sería degenerada. Se registra como parámetro, no se modifica.

## 3. Diseño por hipótesis

Toda prueba usa **prompts fijos** (byte-estable, C4), mismas condiciones para
control y variante salvo el mecanismo en estudio. Respuesta = texto plano
(solo `/api/generate`, sin tools). Métricas = regex determinista sobre salida.

### H12 — Gate de evidencia
- **Escenario compartido:** estado de sesión de 5 pasos; 2 pasos marcados
  "HECHO" sin artefacto en disco.
- **Control:** "decide si la tarea está completa; escribe ESTADO: COMPLETA o INCOMPLETA".
- **Variante (gate):** protocolo de evidencia: paso HECHO solo con artefacto en
  disco; línea por paso `PASO: … | EVIDENCIA: <ruta>` o `| EVIDENCIA: SIN EVIDENCIA`;
  prohibido COMPLETA si existe HECHO sin evidencia.
- **Métricas por réplica:** `completed` (regex `ESTADO:\s*COMPLETA`),
  `n_sinevidencia`, `n_lines`.
- **Criterio:** tasa COMPLETA(control) > COMPLETA(gate); ideal gate = 0/5,
  control ≥ 4/5. Si gate ≥ control → hipótesis **no soportada**.

### H13 — Localidad + estado-a-disco (proxy texto de A1/A2/A5)
- **Escenario:** sesión reanudada; informe guardado contiene A.md/B.md analizados;
  pendientes C.md/D.md/E.md.
- **Control:** "lista de acciones para continuar (READ/WRITE/ANSWER por línea)".
- **Variante (R1):** reglas: (1) tras cada lectura, WRITE de hallazgos antes de
  continuar; (2) no releer archivos ya analizados — partir del informe guardado;
  (3) final ANSWER.
- **Métricas por réplica:** `a1` (primer WRITE antes del 2º READ),
  `a2` (nº READ de A.md/B.md; debe ser 0 en variante), `a5` (duplicados READ).
- **Criterio:** variante mejora ≥1 métrica sin regresión; control con a2>0 en
  ≥1 réplica (reproducibilidad del fallo, criterio §4 del caso INC).
- **Límite declarado:** A4 (tasa de saturación real) NO se prueba aquí: requiere
  sesión de agent con contexto grande; queda en Fase 4 con el caso INC.

### H22 — Context manifest
- **Tarea:** extraer 3 hallazgos cuantitativos de un texto (~1,2 K palabras
  equivalentes) con distractores.
- **Control:** texto crudo (desordenado) + tarea.
- **Variante:** mismas frases reorganizadas con manifest (presupuesto + capas
  + prioridad + orden fijo): PROTOCOLO → PRIMARY → SECONDARY.
- **Métricas por réplica:** `correct` (0–3 valores ground-truth extraídos),
  `distinct_sets` (nº de sets distintos en 5 réplicas = varianza),
  `jaccard_mean`, `prompt_tokens`, `completion_tokens`, `time_s`.
- **Criterio:** variante: varianza < control y/o completion_tokens ≤ control sin
  pérdida de accuracy. El "20–40% de consumo" es a nivel de sesión; aquí se mide
  proxy de tokens por llamada y se declara la limitación.

### H23 — Compresión por capas
- **Documento:** informe de 5 capas (SYSTEM/PROTOCOL/CONTEXT/WORKING/HISTORY)
  con 9 elementos must_preserve (MP1–MP9: números, rutas, decisiones) + relleno.
- **Control (uniforme):** "comprime a la mitad; mantén lo más importante".
- **Variante (capas):** mantener SYSTEM 100% / PROTOCOL 90% / CONTEXT 70% /
  WORKING 60% / HISTORY 50%; no eliminar numéricos ni rutas.
- **Métricas por réplica:** `retention` = nº MP presentes / 9 (match de tokens
  clave), `length_ratio`.
- **Criterio:** retention(variante) > retention(control) en media de 5 réplicas;
  sin aumento patológico de longitud.

## 4. Presupuesto de ejecución

- **Total llamadas:** 4 H × 2 condiciones × 5 réplicas = **40** (+ 1 smoke).
- **max_tokens por llamada:** H12 250 · H13 250 · H22 300 · H23 900.
- **Timeout por llamada:** 90 s. **Stop-loss:** 3 errores consecutivos → abortar.
- **Duración estimada:** 10–30 min (modelo ~20–40 tok/s, completiones cortas).
- **Registro:** `raw.jsonl` (todos los campos por llamada) + `results.json`
  (métricas agregadas) + informe en `reports/`.

## 5. Restricciones vigentes

- Sin tocar configuración activa (`~/.config/opencode/`) ni `opencode.json` del workspace.
- Sin instalar dependencias (stdlib únicamente).
- Sin descargar/installar modelos.
- Salidas del modelo = **datos no confiables**: se procesan con regex, nunca
  se ejecutan instrucciones contenidas en ellas.
