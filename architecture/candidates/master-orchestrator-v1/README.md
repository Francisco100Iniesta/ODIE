# master-orchestrator-v1 (candidato, NO activado)

**Bloque 4.4.1 — Master Orchestrator (RQ2).** Agente maestro que interpreta
objetivos complejos, selecciona dinámicamente recursos (agente, skill,
herramienta, workflow) y coordina su ejecución, manteniendo la
independencia modelo neuronal ↔ arquitectura agéntica (RQ1).

**Diseño:** núcleo de 30 líneas (contrato AB v1) con triaje, routing
nativo-primero, presupuesto/anti-bucle, seguridad zona-consciente y estado
en disco; más 4 políticas de **carga progresiva** que se leen solo cuando la
decisión las requiere (D2, evita el sobrecoste de razonamiento de 4.3.1).

| Archivo | Contenido |
|---|---|
| `DESIGN.md` | decisiones D1–D14, lo-no-hecho, mapeo 14/14 capacidades, limitaciones, criterios de aceptación 4.4.1 |
| `agent.md` | núcleo (30 líneas no vacías) |
| `policies/routing.md` | nivel de decisión, coste E=Performance/(comms+overhead), mapa de agentes/skills activos + slots condicionales, brief, anti-bucle |
| `policies/budgets.md` | contexto (131K medido), RB (4.2 E7), tiempo, llamadas, anti-sobreplanificación, clases de fallo de presupuesto |
| `policies/roadmap.md` | goal + success-criteria (H11), ≤3 bloques, reanudación, veredictos, revisión independiente |
| `policies/interfaces.md` | slots MODEL-ROUTE (RQ6/RQ11) y LIBRARIAN (RQ7), separación de capas RQ8, multi-modelo (RQ1) |
| `integration/orchestrator_core.py` | (4.4.2) núcleo de integración funcional: routing + E (T19), carga progresiva, brief/envelope, construcción AB/SE, presupuestos RB, roadmap H11, recuperación, seguridad R9 + memoria R8, contexto R6 + objetivo 60k, slots MR/Librarian |
| `integration/async_supervisor.py` | (4.4.2) supervisión asíncrona en pase único (sin polling) + recuperación desde checkpoint íntegro |
| `integration/test_integration.py` | (4.4.2) suite funcional F1–F11 (**11/11 PASS**, 2026-12-20) |
| `integration/README.md` | (4.4.2) reglas I1–I6, componentes consumidos, exclusión `plan_compression` |

**Componentes que consume (validados, sin re-crear):** EE 4.1 (motor,
scoring, baseline, guards) · `rt.security` (R9) · `rt.reasoning_budget` (RB)
· `rt.persistence` (C7/H12/H13) · `rt.context_manager` (artefactos H22–H24).
Slots condicionales (solo si se aprueba): par `evidence-agent-v1` +
`entrez-evidence-skill-v1` (4.3.3 §8).

**Estado:** candidato en `candidates/`. **NO activado**: la configuración
activa (`~/.config/opencode/`) permanece intacta (baseline RQ10, check
PASS). Validación funcional: **bloque 4.4.2 COMPLETADO (2026-12-20)** —
suite funcional `integration/test_integration.py` 11/11 PASS (F1–F10
deterministas + F11 en vivo vía backend EE, `think:false`).
Validación experimental contra baseline (EE 4.1): bloque 4.4.3 (pendiente
de autorización).

**Changelog**
- v1.1 (2026-12-20): bloque 4.4.2 — integración funcional sobre los
  componentes validados (`rt.*` + EE 4.1 + protocolos AB v1/SE v2 como
  referencia + slots condicionales 4.3.3): `integration/` (núcleo +
  supervisor asíncrono + suite F1–F11, **11/11 PASS**); exclusión de
  `plan_compression` (REGRESION 4.2 E4); reglas I1–I6; sin activaciones,
  sin dependencias, baseline intacto.
- v1 (2026-12-20): primera versión — núcleo 30 líneas + 4 políticas de
  carga progresiva + diseño con 14 capacidades mapeadas (DESIGN §3);
  interfaces Model Router/Librarian como slots (sin implementación).
