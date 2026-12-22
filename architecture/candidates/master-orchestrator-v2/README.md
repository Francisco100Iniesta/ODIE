# master-orchestrator-v2 (candidato, NO activado)

**Bloque 4.4.4 — Master Orchestrator v2 (RQ2).** Refinamiento evidencial de
v1 a partir de 4.4.1–4.4.3: v2 = v1 − sobrecoste de adjuntación + carga bajo
demanda. **No añade capacidad nueva** (design 4.4.4 §1.3).

**Diseño:** núcleo de 21 líneas no vacías (≤25, design §1.1) con triaje,
routing nativo-primero + E<1, RB, anti-bucle, seguridad zona-consciente,
estado en disco e índice de políticas de 1 línea; más 3 políticas
reescritas (routing ≤40, budgets ≤35, roadmap ≤25) que **no se adjuntan por
defecto** (tope duro: ninguna llamada con ≥3 cuerpos, design §1.2) y
`interfaces.md` fuera del prompt por defecto (solo 2 slots textuales:
`[MODEL-ROUTE]`, `[LIBRARIAN-REQ]`).

| Archivo | Contenido |
|---|---|
| `DESIGN.md` | decision log D1–D10 (cada regla → evidencia 4.4.3 T1–T8 + artefactos M1–M5), costes de referencia, límites, adjuntación 4.4.4 (track A/B) declarada pre-ejecución |
| `agent.md` | núcleo (21 líneas no vacías) |
| `policies/routing.md` | orden de decisión 0–4, E<1, mapa = DADO, brief R5, anti-bucle (≤40 líneas) |
| `policies/budgets.md` | RB (2 reglas), anti-vacío, presupuesto por bloque, registro (≤35 líneas) |
| `policies/roadmap.md` | estructura mínima + regla dependencia-con-evidencia (≤25 líneas; solo si objetivo multi-bloque) |
| `policies/interfaces.md` | slots `[MODEL-ROUTE]` / `[LIBRARIAN-REQ]`; solo se carga al emitir slot (fuera del prompt por defecto) |

**Estado:** candidato bajo evaluación (4.4.4, Onda 1 + track B). v1
(`candidates/master-orchestrator-v1/`) permanece congelado como control.
Baseline RQ10 intacto (ver `ee.py baseline check`). **Activación: NO
realizada** (RQ10 separada).
