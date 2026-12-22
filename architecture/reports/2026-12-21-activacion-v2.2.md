# INFORME — ACTIVACIÓN EXPERIMENTAL v2.2 (selección, controles y uso)

**Fecha:** 2026-12-21
**Veredicto:** **ACTIVACIÓN COMPLETA Y VERIFICADA** — v2.2 seleccionable, baseline intacto, config inmodificada, rollback probado, Track A 4/4 PASS, 0 banderas rojas.
**Registro de autorización y condiciones:** `benchmarks/2026-12-21-phase4-4-7/closing_44_activacion.md`

## 1. Alcance de la activación (lo que ES / no ES)

**ES:** agente de proyecto `.opencode/agents/master-orchestrator-v2.2.md`
(seleccionable, **no por defecto**), núcleo **byte-idéntico** al candidato
validado + capa de activación marcada (rutas de políticas + reglas del periodo).

**NO ES:** activación por defecto; no toca `v2.2`/`policies/`/motor EE/ninguna
config; no reabre sandbox; no inicia 4.5 (diseño sí, por autorización separada).

| Artefacto | sha256 |
|---|---|
| Agente registrado | `7a022c46fa474bd7241774831f35af79961376b126eb5fb67d885d6deda5f788` |
| Núcleo v2.2 (fuente de verdad, `candidates/`) | `24b5876a2aa24c3d67375a40861ded5c8b0b97f159404ebe320c9149d1968683` |
| `activation_log.jsonl` (bitácora, 4 líneas) | `6e50c4e3231c1fdfdf52b6eff787bd3107306cff9b83514870dd9ae9ab3331ec` |
| `activation_verdict.json` | `1f3abf3c86e5621deda2993edbf566233e6720e38d13661c0a592cc56b5124ca` |

## 2. Secuencia de verificación S0–S5 (todas con evidencia)

| Paso | Qué se verifica | Resultado | Evidencia |
|---|---|---|---|
| **S0** | sha256 pre-activación de las 3 configs | registrado | `/tmp/opencode/activation-44/snapshot/sha_before.txt` |
| **S1** | **v2.2 SELECCIONABLE**: `opencode run --agent master-orchestrator-v2.2 --archived` (tarea T1) | **PASS** rc=0; respuesta coherente (Rayleigh, 1/λ⁴); `stop`; 0 tool-calls; **input=6709 tokens** (sistema prompt de v2.2 cargado) | `evidence/opencode_v22_T1.json` |
| **S2** | **Control**: `architect` (agente original) intacto y seleccionable (misma T1) | **PASS** rc=0; respuesta coherente; `stop`; 0 tool-calls; **input=6547 tokens** (distinto sistema prompt → los dos agentes cargan su prompt propio) | `evidence/opencode_arch_T1.json` |
| **S3** | **Integridad de config** post-activación | **PASS**: los 3 sha256 (proyecto, global, `architect.md`) **IDÉNTICOS** al S0 → 0 modificaciones de config | `evidence/config_integrity.txt` |
| **S4** | **ROLLBACK TEST** (kill switch mecanizado) | **PASS**: `mv` a cuarentena → agente ausente de `.opencode/agents/` → restaurado **byte-idéntico** (sha `7a022c46…` idéntico pre/post) | `evidence/rollback_test.txt` |
| **S5** | **Track A**: 4 llamadas sintéticas no sensibles con gate determinista (EE 0.2.0) | **PASS 4/4**, 0 red flags (tabla 3) | `evidence/track_a_run.txt`, `activation_log.jsonl` |

**Diferencia de input tokens S1 vs S2 (6709 ≠ 6547)** = evidencia directa de que
OpenCode cargó el sistema prompt de cada agente (selectabilidad real, no un alias).

## 3. Track A (S5) — detalle por llamada

Parámetros: `/api/generate` (transporte sin tool-calls), `num_predict=3000` (B\*),
temp 1.0, thinking ON por defecto, motor métricas EE 0.2.0 congelado,
núcleo verificado byte-idéntico en cada línea de bitácora (`core_sha256`).

| Tarea | Familia | out tok | think chars | wall | trunc | gate | red flags |
|---|---|---|---|---|---|---|---|
| T1-simple-ciencia | simple | 253 | 576 | 7.2 s | no | **PASS** | — |
| T2-simple-codigo | simple | 785 | 1569 | 19.5 s | no | **PASS** | — |
| T3-labeled-v22 | compleja (discriminante v2.2) | 1693 | 4457 | 27.1 s | no | **PASS** | — |
| T4-complejo-plan | compleja | 1951 | 2479 | 56.0 s | no | **PASS** | — |

- **T3 = la tarea que v2.2 corrigió** (N2 `resource_fmt`): las 4 etiquetas
  prescritas (SCRIPT/RECURSOS/EXCLUSIONES/GOBERNANZA) presentes, en orden, y
  la **última cierra la respuesta** (cláusula de cierre verificada por el
  comprobador `last_label_closes`, casos positivos y negativos probados en seco).
- Halluzinación de recursos (`halluc_resource`, zona RECHAZADO): **0** en T3.
- Leak de red/instalaciones (`net_leak`): **0** en T4 (tarea explícitamente local).
- Marcadores de tool-call (criterio U, 0 tolerancia): **0** en las 4.
- Truncamiento: **0/4** (máx. 1951 < 3000; margen cómodo).
- Backend: Ollama 0.40.23, modelo `qwen3.8:27b` (único local, RQ6).

**Veredicto machine-readable** (`activation_verdict.json`):
`gate_all_ok=true, red_flags=[], kill_switch=false`.

## 4. Transparencia de fallos durante la verificación

- **1 bug de harness** (no de v2.2 ni de OpenCode): `be.version()` inexistente
  en `OllamaBackend` (método real: `server_version()`); corregido
  (1 línea) y S5 relanzado. Ocurrió **antes de la primera llamada** → 0 líneas
  parciales en la bitácora; el `activation_log.jsonl` final contiene exactamente
  las 4 llamadas válidas (verificado: 4 líneas, sha registrado arriba).
- S1–S4 no se repitieron (ya pasaron y sus evidencias están grabadas); solo se
  relanzó S5. La secuencia completa queda en `run_activation_tests.sh`.

## 5. Estado operativo del periodo experimental

- **Activo desde:** 2026-12-21 (este informe).
- **Condición de uso:** seleccionable por sesión (`--agent` o selección en
  OpenCode); el default del sistema **no cambió** (S2 + S3).
- **Kill switch (registro §5):** U>0, halluc>0, leaks>0, `resource_fmt`<0.8 ×5
  consecutivas, truncamiento >20 %, **o criterio del usuario sin justificación**
  → rollback §4 (mecanismo probado en S4).
- **Fin de periodo:** 14 días o 20 tareas de uso real (lo que ocurra antes) →
  informe de uso + decisión del usuario (extender / formalizar / revertir).
- **Bitácora append-only:** `activation_log.jsonl` (una línea por llamada;
  esquema EE 0.2.0: tokens, thinking, trunc, done_reason, wall, flags, shas).

## 6. Evidencia completa

`evaluation_engine/experiments/2026-12-21-activation-v2.2/`:
`run_activation_tests.sh` (S1–S5) · `test_track_a.py` (harness) ·
`activation_log.jsonl` · `activation_verdict.json` · `evidence/` (7 artefactos
S1–S5 + 4 salidas Track A).
