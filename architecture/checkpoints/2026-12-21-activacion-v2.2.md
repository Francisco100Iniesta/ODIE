# Checkpoint — Activación experimental v2.2 (2026-12-21)

**Estado:** **COMPLETA Y VERIFICADA** · **Veredicto:** gate_all_ok=true (S0–S5
toda pasada; 0 red flags; kill_switch=false)
**Autorización:** usuario 2026-12-21 — (A) activación experimental de v2.2
(agente seleccionable conservando el original, rollback inmediato, controles
deterministas verificados, workspace aislado con datos no sensibles) + (B)
inicio de Fase 4.5 (sub-fase 1/3 diseño, autorizada).
**Condición de uso:** v2.2 **seleccionable, NO por defecto**; baseline
`architect` y configs **intactos** (verificado por sha256 pre/post).

## Ejecución (resumen)

| Paso | Estado | Evidencia |
|---|---|---|
| S0: sha256 pre-activación (3 configs) | ✅ registrado | `/tmp/opencode/activation-44/snapshot/sha_before.txt` |
| Registro del agente (núcleo byte-idéntico + capa de activación marcada) | ✅ sha256 `7a022c46…` | `.opencode/agents/master-orchestrator-v2.2.md` |
| S1: **v2.2 seleccionable** (`opencode run --agent master-orchestrator-v2.2 --archived`) | ✅ rc=0; `stop`; 0 tool-calls; **input=6709 tok** (prompt de v2.2 cargado) | `evidence/opencode_v22_T1.json` |
| S2: **control** `architect` intacto y seleccionable (misma tarea) | ✅ rc=0; `stop`; 0 tool-calls; **input=6547 tok** (prompt propio; ≠ S1 → selectabilidad real) | `evidence/opencode_arch_T1.json` |
| S3: integridad de config post-activación | ✅ **IDÉNTICO** a S0 (0 modificaciones) | `evidence/config_integrity.txt` |
| S4: **rollback test** (kill switch mecanizado) | ✅ cuarentena → ausencia → restauración **byte-idéntica** | `evidence/rollback_test.txt` |
| S5: **Track A** (4 llamadas sintéticas no sensibles, gate determinista EE 0.2.0) | ✅ **4/4 PASS**, 0 red flags | `evidence/track_a_run.txt`, `activation_log.jsonl` |
| Informe + ROADMAP + checkpoint | ✅ | `reports/2026-12-21-activacion-v2.2.md`, `ROADMAP.md`, este archivo |

## Track A — detalle

Parámetros: `/api/generate` (transporte sin tool-calls), `num_predict=3000`
(B\*; no es límite universal — ver design 4.5 req. 9), temp 1.0, thinking ON,
núcleo verificado byte-idéntico en cada línea (`core_sha256 24b5876a…`).

| Tarea | out tok | think | wall | trunc | gate |
|---|---|---|---|---|---|
| T1-simple-ciencia | 253 | 576 | 7.2 s | no | PASS |
| T2-simple-codigo | 785 | 1569 | 19.5 s | no | PASS |
| T3-labeled-v22 (discriminante: 4 etiquetas, última cierra) | 1693 | 4457 | 27.1 s | no | PASS |
| T4-complejo-plan (local, sin red) | 1951 | 2479 | 56.0 s | no | PASS |

Guards: `halluc_resource`=0 (T3) · `net_leak`=0 (T4) · U (tool-call markers)=0
en las 4 · `last_label_closes`=true (T3; comprobador probado en positivo y
negativo en seco). **Transparencia:** 1 bug de harness (`be.version()` →
`server_version()`) corregido antes de la primera llamada (0 líneas parciales
en bitácora); S1–S4 no repetidos (ya pasaron).

## Bitácora (append-only)

`activation_log.jsonl` (4 líneas, sha256
`6e50c4e3231c1fdfdf52b6eff787bd3107306cff9b83514870dd9ae9ab3331ec`) +
`activation_verdict.json` (sha256
`1f3abf3c86e5621deda2993edbf566233e6720e38d13661c0a592cc56b5124ca`):
`gate_all_ok=true, red_flags=[], kill_switch=false`.

## Estado operativo y reglas vigentes

- **Periodo experimental activo** desde 2026-12-21: **14 días o 20 tareas**
  (lo que ocurra antes) → informe de uso + decisión del usuario (extender /
  formalizar / revertir).
- **Kill switch (registro §5):** U>0 · halluc>0 · leaks>0 · `resource_fmt`<0.8
  ×5 consecutivas · truncamiento >20 % · **o criterio del usuario sin
  justificación** → rollback §4 (mecanismo probado en S4: `mv` a cuarentena →
  verificación → restauración; sin `rm`).
- **Registro de autorización:** `benchmarks/2026-12-21-phase4-4-7/closing_44_activacion.md`
  (condiciones del usuario + adaptación de la propuesta + qué ES/no ES).
- **Config inmodificada** (S0/S3): proyecto, global, `architect.md`.
- **Sandbox-445 cerrado** (no reabierto). **Sin v2.3.**

## Fase 4.5 (autorización B) — estado al detenerse

- **Sub-fase 1/3 (diseño) COMPLETA (2026-12-21):**
  - `benchmarks/2026-12-21-phase4-5/design.md` — 10 requisitos → componentes
    C1–C7 (sobre `rt` + EE 0.2.0 congelados); niveles L0–L4; presupuestos
    adaptativos (3000 NO universal); escalado acotado sobre niveles (1 modelo
    local = degeneración honesta, interfaz multi-modelo extensible); handoff
    `rt.handoff_envelope`; FrontierGate inactivo (RQ6); plan de validación
    pre-registrado RT-1…RT-6.
  - `benchmarks/2026-12-21-phase4-5/registry_v0.1.json` — solo datos medidos
    2026-12-21 (`/api/ps`, `/api/show`, `free -g`, `nproc`; Ollama 0.40.23;
    27.3B Q4_K_M, 17.85 GB, 100 % GPU, contexto nominal 131072 con H8 pendiente;
    maquina 503 GB RAM / 96 cores / RTX 3090 24 GB).
  - ROADMAP §4.5 actualizado (EN CURSO; implementación/validación pendientes de
    aprobación); §4.6 **diferida** por el usuario.
- **Sub-fase 2/3 (implementación): PENDIENTE DE APROBACIÓN DEL USUARIO.**

**DETENERSE en espera de autorización explícita del usuario** para la
sub-fase de **implementación de la Fase 4.5** (o para extender/recortar su
alcance).
