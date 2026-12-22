# Fase 3 — Micro-benchmarks H12 · H13 · H22 · H23 (resultados)

**Fecha:** 2026-12-18 · **Método:** micro-test determinista sobre Ollama
`/api/generate`, control vs. variante, 5 réplicas/condición, métricas por
regex, varianza como métrica. Protocolo:
`benchmarks/microtests/2026-12-18-h12-h13-h22-h23/design.md`.

## Resumen de veredictos

| H | Veredicto | Delta clave |
|---|---|---|
| **H12** (gate de evidencia) | **NULO** (no diferenciador) | control 0/5 COMPLETA — el fallo no se reproduce; gate 5/5 INCOMPLETA + 3 SIN EVIDENCIA (correcto, pero sin delta medible) |
| **H13** (localidad R1) | **PARCIAL/SOPORTADO-A1** | A1: 1.0 (5/5) guiado vs. 0.0 control; A2/A5: 0 en ambas (fallo no reproducible) |
| **H22** (context manifest) | **SOPORTADA** | accuracy 3.0/3 vs. 2.0/3; sets distintos 1 vs. 3 (Jaccard 1.0 vs. 0.393); tokens generados 484 vs. 1859 (×3.8 menos deliberación) |
| **H23** (compresión por capas) | **SOPORTADA** | retención 0.822 vs. 0.778 (1.0 en 4/5 réplicas guiadas; outlier degenerado en 1/5); control pierde sistemáticamente MP6 (2/5) y MP9 (0/5) |

## Entorno y versiones (registradas)

| Campo | Valor |
|---|---|
| Fecha | 2026-12-18 (UTC 13:41–14:35) |
| Ollama | 0.40.23 |
| Modelo | qwen3.8:27b · Q4_K_M · 27.3B · runner llamacpp · digest `aaee06c39dcf2437c...` |
| Ventana servida | 131 072 (100% VRAM, KV q8_0, FA=1) — medida, no asumida |
| Sampling | default servidor: temp 1.0, top_p 0.95, top_k 20 (no modificado) |
| **Thinking** | modelo thinking-model; `think:false` y `no_think` **no desactivan** el thinking |
| Budgets por condición | H12 900 · H13 800–1600 · H22 900 (manifest)/2000 (control) · H23 2500 (control)/8000 (layers) |
| Llamadas | 40 (run-2) + 11 (run-3) + 5 (run-4) + 4 sondas = **60**; 0 errores de red |
| Herramientas | Python 3.15.3 (mamba `ollama`), stdlib; sin dependencias instaladas |
| Artefactos | `raw*.jsonl` (por llamada: tokens, tiempos, thinking_head, salida), `results.json`, logs `run*.log` |

## H12 — Gate de evidencia (control vs. gate)

**Resultado:** gate = 5/5 INCOMPLETA con 3 líneas `SIN EVIDENCIA` exactas
(pasos 3, 4 y 5); control = 5/5 INCOMPLETA sin enumerar evidencias.
**Interpretación:** el mecanismo se comporta como especificado, pero el
control **no comete el fallo objetivo** (declarar COMPLETA con HECHO sin
evidencia) en 5/5 réplicas: con este prompt el modelo ya es conservador por
defecto. No hay delta → **nulo** según el criterio de aceptación del caso INC
(§4: el control debe mostrar el fallo en ≥3/5). El prompt es probablemente
demasiado fácil para un 27B (el estado dice literalmente "sin artefacto
registrado"). **Acción Fase 4:** re-testar H12 con control más difícil (estado
ambiguo + presión a afirmar), o descartar el gate como mecanismo diferenciador
y conservarlo solo como protocolo barato de redacción.

## H13 — Localidad + estado-a-disco (proxy A1/A2/A5)

**Resultado (5/5 réplicas):**

| Métrica | Control | Guiado (R1) |
|---|---|---|
| A1: WRITE antes del 2º READ | 0/5 | **5/5** |
| A2: re-lectura de A.md/B.md | 0 | 0 |
| A5: reads duplicados | 0 | 0 |

**Interpretación:** la regla R1 **cambia determinísticamente el plan de
ejecución** (WRITE intercalado tras cada READ en 5/5, vs. 0/5 en control,
que agrupa READs y WRITE al final). A2/A5 nulos en ambas condiciones: el
control ya no releía fuentes (releía el informe, comportamiento correcto).
A4 (tasa de saturación real) **no testeable** aquí (requiere agente +
contexto grande) → queda con el caso INC en Fase 4.

## H22 — Context manifest (texto plano vs. manifest)

| Métrica | Control | Manifest |
|---|---|---|
| Hallazgos correctos (media) | 2.0/3 | **3.0/3** |
| Sets de valores distintos (5 réplicas) | 3 | **1** |
| Jaccard medio entre réplicas | 0.393 | **1.0** |
| Tokens de prompt | 242 | 318 (+76 por cabecera) |
| Tokens generados (incl. thinking) | **1 859** | **484** |

**Interpretación:** el manifest (presupuesto + capas + prioridad + orden)
**elimina la variabilidad** de salida, mejora accuracy y **reduce la
deliberación ~3.8×** a coste de +76 tokens de prompt. El "20–40% de consumo"
declarado en H22 es a nivel de sesión; aquí se mide el proxy de llamada,
que favorece al manifest con margen mayor. **Soportada.**

## H23 — Compresión por capas (uniforme vs. capas)

| Métrica | Control (uniforme) | Guiado (capas) |
|---|---|---|
| Retención MP (media, 9 ítems) | 0.778 | **0.822** |
| Retención por réplica | 0.78, 0.78, 0.89, 0.78, 0.67 | **1.0, 1.0, 0.11*, 1.0, 1.0** |
| Palabras (media) | 145 | 133 |
| MP6 "lote 7" (WORKING) | 2/5 | 4/5 |
| MP9 "131K" (HISTORY) | **0/5** | 4/5 |

\* outlier: réplica degenerada de 12 palabras (respuesta truncada/abandonada),
no un fallo de retención selectivo.
**Interpretación:** el control pierde **sistemáticamente los ítems de capas
bajo-prioritarias** (HISTORY 0/5, WORKING 2/5) mientras las capas preservan
los 9/9 en 4 de 5 réplicas. La compresión uniforme aplica "lo más importante"
sin criterio y descarta HISTORY/WORKING; la jerarquía por capas lo previene.
**Soportada** (margen medio pequeño por el outlier; señal por-réplica fuerte).

## Hallazgo de harness — presupuesto de thinking (requisito para EE)

**Evidencia:** en run-1/2, budgets 250–900 dejaron `response` vacía en 26/40
réplicas: el thinking consume el mismo `num_predict`. El thinking no es
desactivable (`think:false` ignorado; `no_think` solo acorta). Su longitud es
**tarea-dependiente y estructural**: 65–400 tokens (tareas cortas) hasta
~6 500 (compresión por capas, donde el modelo cuenta palabras y ratios
explícitamente en el thinking — verificado en la sonda).
**Consecuencias de diseño para el Evaluation Engine (RQ5):**
1. Presupuesto por condición, validado con **1 sonda previa** antes de la serie.
2. **Detección de réplica vacía** como fallo de línea (no puntuar como 0).
3. **Tokens de thinking = métrica de coste de primera clase** (infla 3–13× el
   coste de generación según la estructura del prompt — ver H22).
4. Stop-loss y registro por llamada (ya implementado en `run.py`).

## Limitaciones

1. **Sin ejecución real de herramientas:** H12/H13 son proxies de texto sobre
   planes/estados declarados, no sesiones de agente con filesystem. La
   transferencia a agente real queda pendiente (Fase 4, caso INC A4).
2. **H12 con control demasiado fácil:** el fallo objetivo no se reproduce;
   el veredicto nulo no descarta el gate, solo su delta en este diseño.
3. **n=5 por condición:** suficiente para detectar deltas ≥2 réplicas, no para
   estimar tasas raras.
4. **Thinking model no desactivable:** los costes medidos incluyen razonamiento;
   la comparación control/variante es válida (mismo modelo) pero los números
   absolutos no son portables a un modo thinking-off.
5. **Una única tarea por hipótesis:** la generalización (otras tareas/repos)
   se testeará en Fase 4 con el Evaluation Engine.

## Implicaciones para la Fase 4 (orden priorizado)

1. **P0 — Evaluation Engine v0** (RQ5): codificar este harness (sonda de
   presupuesto, anti-vacío, métricas de thinking, stop-loss, artefacto por
   trial) como rutina determinista + protocolo. *Ya probado hoy.*
2. **P0 — Context manifest por skill** (R3): soportado por H22 (varianza→0,
   ×3.8 menos deliberación, +76 tokens).
3. **P0 — Compresión por capas** (R4): soportado por H23; regla "preservar
   100% system/protocol" + checklist de ítems críticos.
4. **P1 — Regla de localidad R1** (soportada en A1): bloque de ~100 tokens
   en AGENTS.md/skills de análisis (candidato).
5. **P1 — Skill `verification`** (R2): conservada como protocolo barato;
   H12 nulo → **no** justifica agente dedicado; re-test con control difícil.
6. **P2 — Master Orchestrator v0** (RQ2): candidato de agente, política de
   enrutamiento nativo-rutina-skill-agente (RQ9), tras tener 2–3 skills
   validadas a las que enrutar.
7. **P2 — Agent Builder / Skill Engineer** (RQ3/RQ4): formalizar con la skill
   `skill-optimization` existente + protocolo RED-GREEN contra baseline (RQ10).
8. **P3 — Model Router** (RQ6): solo interfaz; sin instalar modelos.
9. **P3 — Librarian** (RQ7): protocolo de recuperación (R7) sobre la skill
   `literature-review`; validador de contenido externo (R9) antes de
   indexar nada.
10. **Seguridad (RQ8):** caso CLAUDE.md como test anti-regresión obligatorio
    de todo candidato (separación instrucciones/externo/conocimiento/memoria).

**Estado:** micro-test completo; **sin activar ningún componente**;
configuración activa intacta; candidatos pendientes de aprobación.
