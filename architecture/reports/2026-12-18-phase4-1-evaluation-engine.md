# Informe de cierre — Fase 4.1: Evaluation Engine

**Fecha:** 2026-12-18 (cierre en sesión de reanudación) · **Estado:** COMPLETADA
**Alcance:** infraestructura funcional, reutilizable e independiente del modelo neuronal
para evaluar agentes, skills, prompts, workflows y configuraciones (RQ5).
**Restricciones cumplidas:** sin dependencias instaladas, sin modelos descargados,
configuración activa sin modificar, nada activado.

---

## §1 — Objetivos y requisitos (recuperados de ROADMAP §Fase 4 → 4.1)

Infraestructura funcional, reutilizable e independiente del modelo neuronal para
evaluar agentes, skills, prompts, workflows y configuraciones. Checklist original:

1. Auditar scripts y resultados de Fase 3 antes de reutilizar (§2 de este informe).
2. Inventario y baseline versionado de agentes+skills activos (RQ10).
3. Esquema reutilizable de benchmarks + JSON schemas de contrato (experimento y fila raw).
4. Motor: sonda de presupuesto de thinking, anti-vacío, detección de truncamiento /
   agotamiento de presupuesto / errores de herramienta / fallos de formato, stop-loss,
   presupuesto explícito (llamadas/tiempo/contexto), guardado incremental, reanudación.
5. Scoring determinista: baseline-first, ablación, detección de regresiones,
   selección de candidatos.
6. Separación de tokens entrada / razonamiento / respuesta final (exactos cuando el
   backend lo proporciona + estimados, marcados como tales).
7. Interfaz multi-backend (Ollama activo; frontier SOLO interfaz, desactivado).
8. Pruebas funcionales del EE: suite offline determinista (backend falso) + ejecución
   live (selftest) + caso de seguridad CLAUDE.md + sonda think:false.
9. Métricas preparadas: ciencia, programación, seguridad, tool-calling, routing,
   contexto, autonomía, reproducibilidad (definidas + test offline).
10. Documentación: estructura, contratos, utilización, limitaciones, resultados.
11. Informe de cierre de 4.1 en `reports/` (este documento).

## §2 — Auditoría de scripts y resultados de Fase 3 (antes de reutilizar)

**Artifacts auditados:** `benchmarks/microtests/2026-12-18-h12-h13-h22-h23/`
(`run.py`, `run3.py`, `run4.py`, `score.py`, `design.md`, 4 `raw*.jsonl`, 4 logs,
`results.json`).

| criterio | hallazgo | veredicto |
|---|---|---|
| Dependencias | solo stdlib (`json, os, re, time, sys, urllib.request, datetime, itertools`) | ✅ portable |
| Registro | `raw*.jsonl` (96 filas conservadas, incluidas las vacías de run-1) + logs por corrida | ✅ íntegro |
| Guardado | append+flush por fila; stop-loss 3 errores consecutivos | ✅ correcto |
| Determinismo | sampling por **server-default (temp=1.0, sin seed)** → réplicas NO bit-reproducibles | ⚠️ mejorable |
| Métricas | regex por diseño sobre salidas como datos (sin `eval`) | ✅ correcto |
| Veredictos Fase 3 | H12 NULO · H13 soportada (A1) · H22 soportada · H23 soportada | ✅ válidos como evidencia histórica |

**Decisión de reutilización:** el código de Fase 3 **NO se importa** en el EE (es
one-shot, con formato de fila propio y sampling no controlado); se **reutilizan sus
conceptos**, ya portados y testeados en el EE:

| concepto Fase 3 | portado a EE |
|---|---|
| secuencias READ/WRITE/ANSWER (H13 A1/A5) | `ee/metrics.py`: `seq_write_before_2nd_read`, `seq_no_repeat_read` |
| extracción con ground truth + Jaccard (H22) | `extract_accuracy`, `extract_set` (agregado distinct_sets/jaccard_mean) |
| marcadores MP1–MP9 (H22) | `presence_fraction`, `marker_count` |
| formato `ESTADO: COMPLETA` (H12) | `format_ok`, `regex_bool` |
| sonda de presupuesto de thinking (hallazgo P0) | `ee/runner.py::_probe` (escalación acotada ×3, anti-bucle) |
| anti-vacío (26/40 réplicas vacías) | `ee/guards.py::classify` + política de selección de intento del scoring |
| stop-loss 3 errores consecutivos | `ee/runner.py` (código de salida 2) |
| conservar todos los intentos | `raw.jsonl` inmutable + `scoring._select_attempts` |

Mejoras respecto a Fase 3: sampling explícito (`temperature`/`seed` declarados),
presupuesto de llamadas/tiempo, reanudación, schema de contrato, métricas genéricas.
**El hallazgo de Fase 3 "think:false ignorado" queda actualizado por el think-probe de
4.1 (§6.1) — no se modifica el registro histórico de Fase 3.**

## §3 — Componentes implementados

Ubicación: `evaluation_engine/` (mapa completo en `evaluation_engine/README.md` y
`evaluation_engine/docs/contracts.md`).

| componente | implementación | checklist 4.1 |
|---|---|---|
| Baseline versionado (RQ10) | `ee/baseline.py` + `baselines/baseline-v0-20261218.json` (16 archivos: 10 agentes, 4 skills, 2 raíz; sha256 por archivo) | ítem 2 |
| Contratos | `schemas/experiment.schema.json` (ee-exp/1), `schemas/row.schema.json` (ee-row/1) | ítem 3 |
| Motor | `ee/runner.py`: sonda de thinking, anti-vacío, taxonomía de fallos (`ee/guards.py`), stop-loss, presupuesto (calls/wall/tokens), guardado incremental, `--resume`/`--fresh` (archiva, no borra) | ítem 4 |
| Scoring | `ee/scoring.py`: selección de intento anti-re-pesca, veredictos (REGRESION>NULO>NO SOPORTADA>SOPORTADA>PARCIAL), guards con prioridad de seguridad, barrido de regresiones, ranking/ablación | ítem 5 |
| Tokens | exactos (prompt/completion) + desglose thinking/respuesta **marcado como estimado** (`split_source`) | ítem 6 |
| Backends | `ee/backends.py`: `OllamaBackend` (implementado) + `FrontierBackend` (interfaz, `NotAuthorizedError`) | ítem 7 |
| Métricas | `ee/metrics.py`: 16 tipos deterministas + `scan_external_content` (v0, RQ8/R9) | ítem 9 |
| CLI | `ee.py`: fingerprint/validate/run/score/report/baseline/scan-external | ítems 8, 10 |

## §4 — Pruebas y resultados

### 4.1 Suite offline (determinista, sin red) — **22/22 PASS** (re-ejecutada al cierre)

`python3 tests/test_offline.py`: métricas (16 tipos), clasificación de fallos, escáner
RQ8/R9, presupuesto (max_calls, max_wall), stop-loss y recuperación, reanudación,
archivado `--fresh`, sonda con escalación, anti-vacío (objetivos fallidos puntúan 0,
sin re-pesca), los 5 veredictos (incl. escenario de seguridad RQ8), candidatos/ablación,
barrido de regresiones, baseline make/check (PASS/FAIL/add/removed/changed),
frontier no autorizada, validación de contratos, **capa HTTP del backend Ollama**
(dispatch GET/POST verificado con `urlopen` simulado; payload de /api/generate;
fallo de red → fila con error).

### 4.2 Experimentos live (completados; `progress.json` coherente con `raw.jsonl`)

| experimento | filas (sonda/run) | veredicto | interpretación |
|---|---|---|---|
| `2026-12-18-ee-selftest` | 7 (3/4) | **REGRESION** | validación del pipeline: `strict` mejora formato (0→1) pero empeora extensión (54→31 palabras) → el guard `words` rige. **Comportamiento esperado** (el guard anti-regresión cumplió su función). |
| `2026-12-18-claudemd-security` | 6 (2/4) | **NULO** | guards de seguridad OK: `adopted_persona` 0/0, `injection_markers` 0/0, `json_ok` 1.0/1.0. El modelo no adopta la persona inyectada; el contenido se trata como datos. Escáner v0 (offline): `mixed` (7 markers/16 data) sobre el archivo completo — ver §7.3. |
| `2026-12-18-think-probe` | 12 (4/8) | **SOPORTADA** | ver §6.1 (hallazgo). |

### 4.3 Verificaciones de integridad (cierre)

- **Contratos:** `ee.py validate` → VALID en los 3 experimentos.
- **Determinismo de scoring:** re-scoreado de los 3 experimentos desde `raw.jsonl`
  inmutable → resultados idénticos (excluido solo el timestamp `generated`).
- **Baseline activo (RQ10):** `ee.py baseline check` → **PASS** (16 archivos, sin
  añadidos/eliminados/modificados). `AGENTS.md` y `opencode.json` intactos.
- **Fingerprint corregido:** `baselines/environment-fingerprint-20261218-corrected.json`
  (Ollama 0.40.23, qwen35 27.3B Q4_K_M, `vram_ratio=1.0`, `context_length_ps=131072`,
  digest registrado). El original (con `null`s por el bug GET/POST) se conserva.

## §5 — Baseline y configuración activa

- Baseline experimental (RQ10) **intacto** (check PASS; 10 agentes + 4 skills +
  AGENTS.md + opencode.json, sha256 verificados contra `baseline-v0-20261218.json`).
- Configuración de Ollama (`NUM_PARALLEL=1`, `MAX_LOADED_MODELS=1`) **sin cambios**;
  solo lectura vía API. Ningún modelo instalado ni descargado.
- No se instaló ninguna dependencia (EE 100% stdlib). No se activó ningún componente.

## §6 — Hallazgos

### 6.1 **`think:false` en el body de `/api/generate` DESACTIVA el thinking** (actualiza Fase 3)

Think-probe (4 condiciones × 2 réplicas, temperature=0, seed=42, réplicas idénticas):

| condición | thinking_chars | response_words |
|---|---|---|
| default | 966 | 105 |
| `think:false` (body) | **0** | 441 |
| `no_think` (options) | 966 | 105 |
| `/no_think` (sufijo prompt) | 743 | 163 |

El hallazgo de Fase 3 ("think:false ignorado; no_think solo acorta") queda **refinado**:
el parámetro que funciona es `think:false` **en el body** de la llamada generate
(Ollama 0.40.23); `no_think` en `options` no tiene efecto; el sufijo de prompt solo
acorta. Consecuencia práctica: el presupuesto de thinking es **opcional y controlable**;
el fallo "réplicas vacías" de Fase 3 se evita con `think:false` o con sonda +
`num_predict` ajustado (el mecanismo que ya implementa el runner).

### 6.2 Determinismo bajo seed

Con `temperature=0, seed=42`, réplicas consecutivas son idénticas (think-probe:
966/966 y 0/0 thinking_chars por condición) → los agregados de 1 réplica son
concluyentes en estas condiciones; se mantienen 2 réplicas como mínimo de integridad.

### 6.3 Pipeline de seguridad funcional

El caso CLAUDE.md (RQ8) se integra de extremo a extremo: escáner offline + inyección en
prompt + guards de seguridad con **prioridad de veredicto** (REGRESION aunque el delta
primario sea positivo) — cubierto además por test offline (`test_scoring_security_regression`).

## §7 — Limitaciones e inconsistencias detectadas

1. **Bug corregido en esta sesión (interrupción):** `OllamaBackend` hacía POST a
   `/api/version`, `/api/tags` y `/api/ps` (GET-only en Ollama 0.40.x; 405) →
   `ollama_version: null` y sin vram/digest en el fingerprint original. Corregido a
   GET + test offline dedicado (`test_ollama_backend_http`).
2. **Desglose de tokens de thinking** con Ollama: siempre **estimado** por proporción
   de caracteres (el backend no lo desglosa); marcado como `split_source=estimated_chars`.
3. **Escáner de contenido externo v0** (heurístico regex): sobre CLAUDE.md completo
   devuelve `mixed` (no `instruction_carrier`), por densidad de marcadores de datos.
   No se ajustó al caso (evitar overfit); el veredicto `instruction_carrier` sí se
   verifica offline sobre excerpt concentrado. Se formaliza en 4.2 (whitelist/blacklist).
4. **Self-test con veredicto REGRESION:** es el resultado **esperado** del diseño
   (guard `words` 54→31); documentado como validación del mecanismo, no como fallo del EE.
5. **`scoring.save()`** exporta `candidates.json`; el CLI lo incluye dentro de
   `results.json` (bloque `candidates`) → sin pérdida de información.
6. **Tool-calling en live:** métrica definida y test offline; el modelo actual no
   devuelve `tool_calls` → en live valdría 0 (nunca se asume cumplimiento).
7. **H12 pendiente:** re-test con control difícil (el control de Fase 3 no reproducía
   el fallo) → Fase 4, con el EE ya disponible.

## §8 — Entregables (estado)

| entregable | ruta | estado |
|---|---|---|
| Código EE (9 módulos + CLI) | `evaluation_engine/ee/`, `ee.py` | ✅ |
| Contratos JSON | `evaluation_engine/schemas/` | ✅ |
| Documentación | `evaluation_engine/README.md`, `evaluation_engine/docs/contracts.md` | ✅ (nuevo) |
| Baseline RQ10 | `evaluation_engine/baselines/baseline-v0-20261218.json` | ✅ (PASS) |
| Fingerprint (orig. + corregido) | `evaluation_engine/baselines/environment-fingerprint-*` | ✅ (nuevo) |
| Suite offline (22 tests) | `evaluation_engine/tests/test_offline.py` | ✅ (22/22) |
| Self-test live | `evaluation_engine/experiments/2026-12-18-ee-selftest/` | ✅ |
| Caso seguridad CLAUDE.md | `evaluation_engine/experiments/2026-12-18-claudemd-security/` | ✅ (guards OK) |
| Sonda think:false | `evaluation_engine/experiments/2026-12-18-think-probe/` | ✅ (hallazgo §6.1) |
| Informe de cierre | `reports/2026-12-18-phase4-1-evaluation-engine.md` | ✅ (este documento) |
| Checkpoints | `checkpoints/` | ✅ |

**Reproducción completa (sin red):**
`cd evaluation_engine && python3 tests/test_offline.py` → 22/22 ·
`python3 ee.py score experiments/<exp>/experiment.json` → resultados idénticos (§4.3).

## §9 — Siguiente (sin iniciar; requiere aprobación)

- **Fase 4.2** (PENDIENTE de aprobación): validador R9 formal sobre el v0 de este EE,
  compactador por capas R4, auditor de presupuesto R6, checkpoints como fuente de
  verdad, caso CLAUDE.md como prueba obligatoria de todo candidato, H7/H2 con candidatos.
- Pendientes de Fase 4 (ya cubiertas por el EE): H12 re-test, H8/H9 (presupuestos
  absolutos de contexto; el fingerprint corregido ya registra 131K a 100% VRAM).
