# Informe de integración funcional — Fase 4.4.2 (Master Orchestrator v1)

**Fecha cierre:** 2026-12-20 (23:02Z) · **Bloque:** 4.4.2 de 4.4 (3 bloques)
**Ámbito:** integración **funcional (no estadística)** del candidato con los
componentes validados. Determinista, 100 % stdlib, model-agnostic.
**Nada activado:** solo lectura/escritura sobre `candidates/`; configuración
activa, permisos y baseline intactos (RQ10).

## Resumen de resultado

| Métrica | Valor |
|---|---|
| Pruebas funcionales F1–F11 | **11/11 PASS** (0 FAIL, 0 SKIP) |
| Ejecución (inmutable) | `candidates/master-orchestrator-v1/integration/results/integration-20261220T225224.363668.json` |
| Raw F11 (inmutable) | `candidates/master-orchestrator-v1/integration/results/smoke-raw.jsonl` (1 registro) |
| F11 en vivo | tokens prompt/completion 651/64 · wall 1.746 s · `think:false` |
| Baseline check cierre (2026-12-20T23:02:36Z) | **PASS** (v0-20261218, 16 archivos, 0 added/removed/changed) |
| Baseline check pre (sesión previa) | **PASS** (v0-20261218, según log de sesión) |
| `~/.config/opencode/` (config activa) | **sin modificar** |
| Activaciones / instalaciones / modelos | ninguna / ninguna / ninguno |

## Pruebas F1–F11 (todas PASS)

| ID | Comprobación | Componente ejercitado |
|---|---|---|
| F1 | Carga progresiva de políticas (D2) | `policies/*` + núcleo |
| F2 | Routing dinámico (ladder) + coste de delegación E = Performance/(comms+overhead) (T19) | `orchestrator_core.py` |
| F3 | Brief de delegación + envelope (H24) | `orchestrator_core.py` |
| F4 | Solicitud de construcción de capacidad (AB v1/SE v2 como protocolos) + slots condicionales 4.3.3 | `orchestrator_core.py` |
| F5 | Presupuestos de razonamiento (RB, 4.2 E7) + anti-bucle (H25) | `rt.reasoning_budget` |
| F6 | Roadmap H11: goal + success-criteria (protocolo `policies/roadmap.md`) | `policies/roadmap.md` |
| F7 | Recuperación desde checkpoint íntegro (C7/H12/H13) | `rt.persistence` |
| F8 | Seguridad R9 + memoria R8 (determinista) | `rt.security`, `rt.memory_manager` |
| F9 | Auditoría de contexto (R6) + objetivo operativo 60k | `rt.context_doctor`, `rt.context_manager` |
| F10 | Supervisión asíncrona en pase único (sin polling) | `async_supervisor.py` |
| F11 | Funcionalidad en vivo (smoke, 1 llamada local, anti-vacío, formato ROUTING/RECHAZADO, no-eco, `think:false`) | backend validado EE 4.1 |

## Reglas de la integración (decisión log, firmes)

- **I1** — El núcleo de integración es código determinista que produce
  artefactos; la capa neuronal se ejercita una única vez (F11) a través del
  backend validado del EE 4.1. No se añaden componentes neurales.
- **I2** — Unidades de coste E **declaradas y marcadas `estimated`**
  (principio de exactitud); se re-verifican con el gate ×2.0 de 4.4.3 y el
  futuro Model Router (D13: no portar umbrales sin re-medir).
- **I3** — Una skill es un procedimiento de **una unidad**: no cubre
  coordinación multi-bloque (routing.md §1).
- **I4** — Supervisión asíncrona en **pase único**: el supervisor emite un
  veredicto; cuándo volver a mirar lo decide el orquestador (no un bucle).
- **I5** — F11 es **smoke funcional**, no benchmark: si el backend no está
  disponible se declara SKIP, no FAIL.
- **I6** — `plan_compression` **excluido** del flujo de integración
  (REGRESION 4.2 E4, sin resolver): contexto gestionado con
  `rt.context_doctor` (decisiones) y `rt.context_manager` (artefactos).

## Componentes consumidos (sin re-crear)

`rt.security` (R9, 4.2 E0) · `rt.reasoning_budget` (RB, 4.2 E7) ·
`rt.persistence` (C7/H12/H13) · `rt.context_manager` (H22/H24) ·
`rt.context_doctor` (R6) · `rt.memory_manager` (R8) · EE 4.1 (jsonutil,
guards, backends) · protocolos AB v1 / SE v2 (referencia; **no aprobados**) ·
par `evidence-agent-v1` + `entrez-evidence-skill-v1` (slots condicionales,
**no aprobados**).

## Limitaciones (no vendidas como mejoras)

- Costes E estimados (I2), no medidos; gate ×2.0 de 4.4.3 re-verificará.
- F11 es smoke de 1 llamada; no constituye evidencia de rendimiento (4.4.3).
- `plan_compression` REGRESION (4.2 E4) sigue sin resolver (I6).
- Model Router y Librarian quedan como slots de decisión sin implementar
  (Fases 4.5/4.6).
- Candidatos no validados (par evidence, AB/SE) siguen **sin aprobar**.

## Decisión

**Fase 4.4.2 COMPLETADA.** Integración funcional demostrada (11/11 PASS) con
los componentes validados existentes; H11 ejercitada con el protocolo de
`policies/roadmap.md`; E = Performance/(comms+overhead) aplicado al routing
(T19); baseline íntegro pre y cierre; nada activado. **4.4.3 (validación
experimental integrada) NO iniciada**; requiere autorización explícita.
