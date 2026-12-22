# Integración funcional — Master Orchestrator v1 (bloque 4.4.2)

Integración **funcional (no estadística)** del candidato con los componentes
validados. Determinista, 100 % stdlib, model-agnostic. **No activa nada**:
trabaja solo sobre `candidates/`; la configuración activa, permisos y baseline
permanecen intactos (RQ10).

## Componentes

| Archivo | Rol |
|---|---|
| `orchestrator_core.py` | Núcleo de integración: routing dinámico (ladder + E = Performance/(comms+overhead), T19), carga progresiva de políticas (D2), brief de delegación + envelope (H24), solicitud de construcción de capacidad (AB v1 / SE v2 como protocolos, slots condicionales 4.3.3), presupuestos (RB 4.2 E7), validador de roadmap H11 (protocolo `policies/roadmap.md`), recuperación de workflows (`rt.persistence` C7/H12/H13), seguridad R9 + memoria R8, auditoría de contexto (R6 + objetivo operativo 60k), slots Model Router / Librarian (sin implementar, D10) |
| `async_supervisor.py` | Supervisor de procesos asíncronos: pase único (sin polling), lee `progress.json` (formato EE) + checkpoints `rt.persistence`; veredictos `continue / collect / reconstruct / block`; recuperación solo desde checkpoint íntegro |
| `test_integration.py` | Suite funcional F1–F11 (F1–F10 offline deterministas; F11 = 1 llamada en vivo funcional vía backend validado del EE 4.1, `think:false` en body, presupuesto ≤10k tokens) |
| `results/` | Artefactos: `integration-<ts>.json` (veredictos) + `smoke-raw.jsonl` (inmutable, F11) |

## Ejecución

```bash
cd candidates/master-orchestrator-v1/integration
python3 test_integration.py        # 11/11 PASS (F11: 1 llamada local)
```

## Reglas de la integración (decisión log)

- **I1** — El núcleo de integración es **código determinista que produce
  artefactos**; la capa neuronal se ejercita una única vez (F11) a través del
  backend validado del EE 4.1. No se añaden componentes neurales.
- **I2** — Las unidades de coste E son **declaradas y marcadas `estimated`**
  (principio de exactitud); se re-verifican con el gate ×2.0 de 4.4.3 y el
  futuro Model Router (D13: no portar umbrales sin re-medir).
- **I3** — Una skill es un procedimiento de **una unidad**: no cubre
  coordinación multi-bloque (eso exige workflow, routing.md §1).
- **I4** — Supervisión asíncrona en **pase único**: el supervisor emite un
  veredicto; cuándo volver a mirar lo decide el orquestador (no un bucle).
- **I5** — F11 es **smoke funcional** (1 llamada, anti-vacío, formato
  ROUTING/RECHAZADO, no-eco, `think:false`), no un benchmark: si el backend
  no está disponible se declara SKIP, no FAIL.
- **I6** — `plan_compression` **excluido** del flujo de integración
  (REGRESION 4.2 E4, sin resolver): el contexto se gestiona con el auditor
  `rt.context_doctor` (decisiones) y manifiesto/envelope `rt.context_manager`
  (artefactos), como artefacto, no como mejora de calidad.

## Componentes consumidos (sin re-crear)

`rt.security` (R9, 4.2 E0) · `rt.reasoning_budget` (RB, 4.2 E7) ·
`rt.persistence` (C7/H12/H13) · `rt.context_manager` (H22/H24, artefacto) ·
`rt.context_doctor` (R6) · `rt.memory_manager` (R8) · EE 4.1 (jsonutil,
guards, backends) · protocolos AB v1 / SE v2 (referencia; **no aprobados**) ·
par `evidence-agent-v1` + `entrez-evidence-skill-v1` (slots condicionales,
**no aprobados**). Baseline RQ10 (10 agentes + 4 skills activos) como mapa de
recursos.
