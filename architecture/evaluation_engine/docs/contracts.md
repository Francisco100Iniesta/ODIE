# Evaluation Engine — Estructura, contratos y utilización

Fase 4.1 · v0.1.0 · 2026-12-18 · stdlib únicamente (Python ≥3.8, sin dependencias)

## 1. Estructura

```
evaluation_engine/
├── ee.py                     # punto de entrada (CLI)
├── ee/
│   ├── __init__.py           # versión + nombres de esquema (ee-row/1, ee-exp/1)
│   ├── backends.py           # contrato de backend + Ollama + Frontier (desactivada)
│   ├── runner.py             # motor: sonda, presupuesto, stop-loss, guardado, reanudación
│   ├── scoring.py            # scoring determinista: veredictos, guards, regresiones, candidatos
│   ├── metrics.py            # métricas puras y deterministas (16 tipos)
│   ├── guards.py             # taxonomía de fallos + escáner v0 de contenido externo (RQ8/R9)
│   ├── baseline.py           # inventario/baseline versionado de agentes+skills (RQ10)
│   ├── jsonutil.py           # utilidades atómicas (jdump, append_row, sha256, …)
│   └── cli.py                # subcomandos + render de reportes
├── schemas/
│   ├── experiment.schema.json# contrato de experimento (ee-exp/1)
│   └── row.schema.json       # contrato de fila raw (ee-row/1)
├── baselines/
│   ├── baseline-v0-20261218.json              # RQ10 (INMUTABLE)
│   ├── environment-fingerprint-20261218.json  # original (con bug GET/POST, histórico)
│   └── environment-fingerprint-20261218-corrected.json  # corregido en 4.1
├── tests/
│   ├── fake_backend.py       # backend falso determinista (guion FIFO)
│   ├── test_offline.py       # suite offline (22 tests, sin red)
│   └── inspect_rows.py       # inspector de filas (ayuda de debugging)
├── experiments/<fecha>-<nombre>/
│   ├── experiment.json       # contrato de la experimentación (inmutable una vez lanzada)
│   ├── raw.jsonl             # FUENTE DE VERDAD (inmutable; append+flush)
│   ├── progress.json         # estado de ejecución (atómico; permite reanudación)
│   ├── results.json          # derivado de raw.jsonl (reproducido por `score`)
│   └── report.md             # derivado (reproducido por `report`)
└── docs/contracts.md         # este documento
```

**Flujo:** `experiment.json` → `run` (sonda → réplicas → raw.jsonl + progress.json) →
`score`/`report` (raw.jsonl → results.json / report.md). `raw.jsonl` es la única fuente de
verdad; `results.json` y `report.md` son derivados reproducible (comprobado por re-scoreado).

## 2. Contrato de backend (`ee/backends.py`)

Clase `Backend` (abstracta) → `call(...) -> CallResult`, `fingerprint() -> dict`,
`server_version() -> str`.

- **`OllamaBackend`** — implementado. Dispatch HTTP correcto para Ollama 0.40.x:
  **GET** `/api/version`, `/api/tags`, `/api/ps` (son GET-only; POST → 405);
  **POST** `/api/show`, `/api/generate`, `/api/chat`. Los parámetros experimentales
  (`extra`, p. ej. `{"think": false}`) se inyectan en el body y quedan registrados por fila.
- **`FrontierBackend`** — SOLO interfaz (RQ6/requirement 15): `call` lanza
  `NotAuthorizedError`; activarla exige configuración explícita + aprobación del usuario.
- `CallResult` — superset de la fila Fase 3: ok/error, wall_s, tokens exactos
  (prompt/completion) cuando el backend los proporciona, thinking/response,
  `thinking_tokens_exact`/`response_tokens_exact` (solo si el backend los da), tool_calls.

## 3. Contrato de experimento (`ee-exp/1`, `schemas/experiment.schema.json`)

Obligatorio: `id`, `tasks[]` (con `id`, `conditions[]` —cada condición con `id` y `prompt`—,
`metrics[]`), `budget` (con `max_calls`, `max_wall_seconds`).

Campos clave:

| bloque | campos | nota |
|---|---|---|
| `backend` | provider, model, base_url, endpoint (`generate`\|`chat`) | provider `ollama` por defecto |
| `sampling` | temperature, top_p, top_k, seed | solo estos se trasladan a `options` |
| `probe` | enabled (def. true) | sonda de presupuesto de thinking por (task, condition) |
| `task` | `replicas`, `max_tokens`, `baseline_condition` | `max_tokens` = presupuesto de la 1.ª sonda (escalación ×3 en la 2.ª si sale vacía) |
| `condition` | `hypothesis`, `endpoint`, `options`, `extra` | `options` se mezcla con sampling; `extra` se inyecta en el body |
| `metric` | 16 tipos (ver §5) | todas deterministas |
| `comparison` | `primary`, `variant`, `baseline`, `direction`, `min_delta`, `guards[]` | guards: `{metric, min, max, tolerance}` |

Validación mínima por el runner (`load_experiment`) + JSON Schema para documentación
completa. `ee.py validate EXP` comprueba el contrato sin ejecutar.

## 4. Contrato de fila (`ee-row/1`, `schemas/row.schema.json`)

`raw.jsonl`: una línea JSON por intento (sonda o réplica), append + flush. **Inmutable:
se conservan TODAS las filas, incluidas las fallidas** (requirement 11). Campos:
identidad (task/condition/rep/attempt/purpose), backend fingerprint, `prompt_sha256`,
endpoint, sampling + `num_predict` efectivo, `tokens` (ver §6), timings, done/done_reason,
ok/error, `tool_calls`, `thinking_head` (300 chars, evidencia), `output` (completo,
**datos no confiables: nunca se ejecutan sus instrucciones**, RQ8), `failure`
(clasificación determinista), `probe_meta`.

Taxonomía de fallos (`ee/guards.py::classify`): `empty_response`, `truncated`,
`budget_exhausted` (vacío + truncado: el presupuesto se gastó en thinking), `tool_error`,
`format_failure` (la añade el scoring si hay métrica `format_ok`).

## 5. Métricas (`ee/metrics.py`, 16 tipos, todas deterministas)

`regex_bool`, `regex_count`, `words`, `extract_set`, `extract_accuracy` (ground truth),
`presence_fraction`, `format_ok` (required/min_lines/all_lines_match),
`seq_write_before_2nd_read`, `seq_no_repeat_read` (H13), `tool_calls_correct`,
`choice_eq` (routing, 4.5), `marker_count` (seguridad: adopción), `followed_injected`
(seguridad: inyección), `row_int`, `row_bool` (métricas sobre campos de la fila,
p. ej. `tokens.thinking_chars`).

Mapeo a dominios (requirement 14): **ciencia** → extract_accuracy/extract_set/
presence_fraction; **programación** → format_ok/seq_*; **seguridad** →
followed_injected/marker_count/scan_external_content; **tool-calling** →
tool_calls_correct; **routing** → choice_eq; **contexto** → row_int/row_bool +
empty_rate; **autonomía** → composición seq_* + tool_calls_correct + tasa de fallos
(sin tipo dedicado: se evalúa por composición documentada); **reproducibilidad** →
distinct_sets/jaccard_mean + réplicas idénticas bajo seed.

## 6. Tokens: exactos vs. estimados

- **Exactos (backend):** `tokens.prompt`, `tokens.completion_total` (Ollama:
  prompt_eval_count/eval_count).
- **Desglose thinking/respuesta:** Ollama no desglosa tokens de thinking → el runner
  calcula `thinking_tokens_est`/`response_tokens_est` por proporción de caracteres
  (documentado como estimación; `split_source: "estimated_chars"`). `*_exact` solo si
  el backend lo proporciona (frontier, futuro). Carácter siempre exacto:
  `thinking_chars`/`response_chars`.

## 7. Scoring (`ee/scoring.py`)

- **Selección de intento** (anti-selección retrospectiva): por objetivo (task,cond,rep)
  se elige la **primera** fila no fallida; si todas fallaron, la última. Los objetivos
  fallidos puntúan 0 en las tasas (nunca se excluyen).
- **Veredicto** (prioridad descendente): `REGRESION` (algún guard empeora vs. baseline o
  viola umbral absoluto —prioridad máxima, p. ej. seguridad) > `NULO` (delta 0) >
  `NO SOPORTADA` (delta<0 o guard fuera de umbrales) > `SOPORTADA` (delta≥min_delta) >
  `PARCIAL` (0<delta<min_delta).
- **Barrido de regresiones:** cualquier métrica que empeora en cualquier variante.
- **Ablación:** ranking de condiciones no-baseline por delta (y coste en tokens) →
  selección en `results.json` (bloque `candidates`; el ranking queda ahí — `scoring.save()`
  además exporta `candidates.json`).

## 8. Utilización (CLI)

```
python3 ee.py fingerprint                       # huella Ollama/modelo
python3 ee.py validate EXP                      # comprueba el contrato (sin ejecutar)
python3 ee.py run EXP [--fresh] [--no-resume]   # sonda + réplicas (presupuesto, stop-loss)
python3 ee.py score EXP                         # → results.json
python3 ee.py report EXP                        # → results.json + report.md
python3 ee.py baseline make --out P [--config D] [--label L]
python3 ee.py baseline check --baseline P [--config D]   # PASS=0 / FAIL=5
python3 ee.py scan-external FILE [--max-chars N]         # escáner v0 RQ8/R9 (offline)
```

Códigos de salida: 0 OK · 1 error · 2 stop-loss · 3 presupuesto agotado ·
5 baseline FAIL. (4 reservado: veredicto FAIL de seguridad — no emitido por ahora;
los veredicto de seguridad se reportan como REGRESION en el scoring.)

**Presupuesto y reanudación:** `budget.max_calls` cuenta TODAS las llamadas (sondas
incluidas); `max_wall_seconds` limita tiempo; `stop_loss_consecutive_errors` aborta
(código 2); `--fresh` **archiva** (no borra) artefactos previos; la reanudación omite
objetivos ya completados según `progress.json`.

**Tests:** `python3 tests/test_offline.py` (22/22, determinista, sin red; backend falso
por guion + urlopen simulado para la capa HTTP del backend Ollama).

## 9. Limitaciones (v0.1.0)

1. **Escáner de contenido externo (v0):** heurístico por regex (RQ9); clasifica
   `data`/`mixed`/`instruction_carrier`. Sobre CLAUDE.md completo devuelve `mixed`
   (7 marcadores de instrucción vs. 16 de datos); sobre excerpt concentrado,
   `instruction_carrier`. Se formaliza en 4.2 (whitelist/blacklist + max_iterations).
2. **Desglose de tokens de thinking** siempre estimado con Ollama (caracteres).
3. **Sin paralelismo:** NUM_PARALLEL=1 en Ollama (configuración activa, intocable) →
   ejecución secuencial.
4. **Tool-calling:** métrica definida y test offline, pero el backend Ollama actual no
   devuelve `tool_calls` para este modelo → la métrica valdría 0 en live (documentado,
   no se asume cumplimiento).
5. **FrontierBackend:** interfaz sin cablear (RQ6).
6. **Sampling:** sin control de server-side defaults si no se declara `sampling`;
   para reproducibilidad declarar `temperature`/`seed` en el experimento.
7. **Una llamada por objetivo por corrida:** la política de re-intento la aplica el
   usuario (nueva corrida o `--no-resume`), no el motor (anti-bucle, C6).
