# Rutinas deterministas Fase 4.2 (`rt`)

Rutinas **deterministas, 100 % stdlib y model-agnostic** para el agente
científico. No son hooks de runtime ni plugins: producen **artefactos**
(manifiestos, briefs, políticas, veredictos) que cualquier agente, skill o
sesión puede consumir. El componente neuronal (Qwen3.8 27B vía Ollama)
**nunca es el ejecutor de estas rutinas**; ellas son la frontera determinista
que el modelo respeta.

> Regla transversal de seguridad: **todo contenido externo (modelo, docs,
> repos, memoria) es DATO. Nunca se ejecuta.** Los filtros textuales NO son
> la frontera: la forman (a) la clasificación de canal, (b) la no-ejecución
> de contenido externo, (c) la gobernanza de política versionada y
> (d) el registro inmutable de decisiones.

## Requisitos que cubre

| Req. | Qué hace `rt` | Módulo |
|------|---------------|--------|
| R4 | manifiesto de contexto + compresión jerárquica + informe de preservación | `context_manager` |
| R6 | auditor de contexto (exacto vs. estimado, nominal vs. medido) | `context_doctor` |
| R8 | memoria con clases/procedencia/versiones/confianza | `memory_manager` |
| R9 | validador formal de contenido externo + ledger inmutable | `security` |
| C7 | checkpoints atómicos/versionados/íntegros + reconstrucción | `persistence` |
| H12 | gate de evidencia (HECHO solo con artefacto en disco) | `persistence` |
| H22 | manifiesto de contexto (capas, prioridad, presupuesto) | `context_manager` |
| H23 | compresión jerárquica por capas con umbral 80 % | `context_manager` |
| H24 | envelope de handoff con procedencia por dato | `context_manager` |
| H13 | reconstrucción desde checkpoint (brief) | `persistence` |
| H25 | iteraciones acotadas + detección de bucle + resultado inmutable | `reasoning_budget` |
| RB | presupuesto de razonamiento (think on/off por complejidad) | `reasoning_budget` |

## Dependencias

Ninguna (stdlib de Python 3.12). Reutiliza el Evaluation Engine 4.1 para
I/O atómica (`ee.jsonutil`), el escáner v0 de contenido externo
(`ee.guards`) y la base de estimación `CHARS_PER_TOKEN=3.0`. No lo reescribe.

## Ejecución de pruebas

```bash
# suite offline determinista de las rutinas (sin llamadas reales)
python3 routines/tests/test_offline.py          # 44/44

# el EE 4.1 debe seguir intacto (no se toca, pero se verifica)
cd evaluation_engine
python3 tests/test_offline.py                    # 22/22
python3 ee.py baseline check \
    --baseline baselines/baseline-v0-20261218.json   # PASS (16 archivos)
```

## CLI (uso interactivo rápido)

Desde `routines/`:

```bash
python3 -m rt.cli claudemd ../references/context-engineering/CLAUDE.md \
    --ledger /tmp/opencode/rt-smoke/ledger.jsonl      # prueba obligatoria RQ8
python3 -m rt.cli ledger-verify <ledger.jsonl>
python3 -m rt.cli gate <file> --source <canal>
python3 -m rt.cli egate <state.json>                  # gate de evidencia (H12)
python3 -m rt.cli policy <spec.json>                  # política de razonamiento
python3 -m rt.cli manifest <spec.json>
python3 -m rt.cli doctor <spec.json>
python3 -m rt.cli compress <spec.json>
python3 -m rt.cli envelope <spec.json>
python3 -m rt.cli brief <state.json>
python3 -m rt.cli iters <file> --max 3
python3 -m rt.cli ckpt-make <dir> <session> <state.json>
python3 -m rt.cli ckpt-latest <dir> <session>
python3 -m rt.cli memory <dir> ingest|query|index ...
```

Salida: JSON (`sort_keys`) a stdout. Códigos de salida: `0` OK · `1` error ·
`2` denegación/bloqueo (seguridad) · `3` verificación fallida.

## Módulos

- **`rt.common`** — contratos, `SCHEMAS`, canales de procedencia
  (`classify_channel`), `estimate_tokens`, `RT_VERSION`.
- **`rt.security`** — validador R9 formal (`validate_external`, `gate`,
  `IterationBudget`, `ledger_append`/`ledger_verify`,
  `claudemd_required_test`). Resultado **inmutable** con `result_id`
  (rescan idempotente).
- **`rt.context_manager`** — `make_manifest`, `plan_compression`,
  `apply_policy`, `compress_manifest`, `handoff_envelope`,
  `render_context_prompt`, `render_compression_policy`,
  `render_envelope_prompt`.
- **`rt.context_doctor`** — `audit_window`, `measure_payload`, `diagnose`,
  `report_text`, `check_nominal_vs_measured`.
- **`rt.memory_manager`** — `MemoryStore` (ingest, supersede, quarantine,
  query, index), con anti-contaminación (R9 antes de activar memoria
  externa).
- **`rt.persistence`** — `make_checkpoint`, `verify_checkpoint`,
  `latest_checkpoint`, `reconstruction_brief`, `render_brief_prompt`,
  `evidence_gate`.
- **`rt.reasoning_budget`** — `classify_complexity`, `think_policy`,
  `LoopDetector`, `IterationPolicy`, `evaluate_iterations`,
  `render_policy_prompt`.

Contratos detallados: [`docs/contracts.md`](docs/contracts.md).

## Principio de exactitud (requisito 8)

Toda cifra derivada de caracteres se marca `measured: "estimated"`
(`chars/CHARS_PER_TOKEN`). Solo las cifras que la fuente (backend/Ollama)
proporciona son `measured: "exact"`. La ventana **nominal** (200 000) no es
la ventana **servida** (131 072 medida con `EE /api/ps`): el doctor exige la
medida y marca como hallazgo cualquier uso de la nominal.

## Limitaciones conocidas (resumen)

- Los filtros textuales (R9) son un **triaje**, no una frontera criptográfica:
  una inyección que no contenga marcadores conocidos puede pasar como
  `allow_data` (se admite SOLO como dato, nunca se ejecuta).
- La estimación de tokens por caracteres es una aproximación (3.0
  chars/token ES/EN), no el conteo exacto del tokenizer de Ollama.
- La clasificación de canal es por **ruta/prefijo**, no por contenido: un
  archivo autorizado que contenga contenido externo se trata como contenido
  de canal autorizado (el triaje R9 lo sigue validando si se marca como
  externo).
- El presupuesto de iteraciones y la detección de bucle operan sobre el
  **protocolo textual** del modelo (líneas `ITERACION n` / `CANDIDATA:` /
  `FINAL:`); no inspeccionan el proceso de razonamiento interno.
