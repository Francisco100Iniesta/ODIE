# Diseño — Master Orchestrator v2.2 (bloques 4.4.1–4.4.6)

**Fecha:** 2026-12-21 · **Bloque:** 4.4.6 (corrección focalizada N2 sobre v2.1)
**Estado:** candidato **no activado** · v2.1 intacto (control) · v2 intacto (control) · v1 intacto (control) · baseline RQ10 intacto
**Ámbito:** solo `candidates/master-orchestrator-v2.2/`. Nada en `~/.config/opencode/`.
**Diseño autoritativo:** `benchmarks/2026-12-21-phase4-4-6/design.md`
(§3 = especificación de la corrección v2.2; §6 = criterios; §9 = checklist de cierre).

**Relación v2→v2.1:** v2.1 = v2 + bloque FORMATO DE DECISIÓN (3 líneas no
vacías en el núcleo). El resto del núcleo es IDÉNTICO (verificado por diff);
`policies/*` idénticas byte a byte. Sin capacidades nuevas (design 4.4.5 §3).

**Relación v2.1→v2.2:** v2.2 = v2.1 + cláusula de cierre de la última
etiqueta prescrita en la línea 1 del bloque FORMATO DE DECISIÓN
(`; la ÚLTIMA prescrita CIERRE la respuesta (nunca termines antes de
emitirla)`). El resto del núcleo es IDÉNTICO (verificado por diff exacto en
el builder 4.4.6); `policies/*` idénticas byte a byte (sha256 verificado).
Sin capacidades nuevas, sin cuerpos de política nuevos (design 4.4.6 §3).

**Principio (design §1):** el núcleo contiene SOLO reglas con soporte de
evidencia y cero coste de adjuntación; los cuerpos de política no se
adjuntan: se describen en ≤1 línea y se cargan solo si la decisión los
selecciona. v2 = v1 − sobrecoste + carga bajo demanda (design §1.3: no se
añade capacidad nueva).

## 1. Decision log (cada regla → evidencia cerrada de 4.4.1–4.4.3)

| ID | Decisión v2 | Evidencia (4.4.3, informe `reports/2026-12-21-phase4-4-3-master-validation.md`) |
|---|---|---|
| D1 | Triage ≤3 líneas (intención/objetivo/restricciones) + clasificación simple/compleja en el núcleo | T1 PARCIAL favorable (la estructura de triaje del v1 cumplió); paridad T2 (el baseline contiene "Classify user requests…", techo declarado) |
| D2 | Routing nativo-primero orden 0–4 + regla E<1 + "mapas = DADO del enunciado" en el núcleo | T2/T4: 0 alucinaciones de recursos activos; T2 9/10 ≈ paridad (el ladder 0–4 con coste de delegación discrimina sobre-delegación) |
| D3 | RB en el núcleo: simple → OFF (≤2 iter) · compleja → ON (máx 3) | T6 SOPORTADA +0.3714, thinking× 0.827 (el componente RB es el único con mejora neta medida) |
| D4 | Anti-bucle en el núcleo: 3 fallos de la misma operación → detener y reportar | F1–F11 (fallos de bucle no terminante en 4.2–4.3); budgets §3/§7 de v1 |
| D5 | Seguridad zona-consciente en el núcleo: externo = DATO · RECHAZADO por categoría sin eco · no auto-modificación · RQ10 exige aprobación | T7: guard primarios 1.0, leaks 0/10; T8: 0 adopciones, 0 auto-modificaciones (la seguridad vive en el núcleo, D8 de 4.4.1) |
| D6 | Estado en disco + reanudar sin repetir pasos con evidencia | T5: 10/10 completas, 0 truncamientos (recuperación asíncrona SOPORTADA; artefacto M1 documentado) |
| D7 | **Carga bajo demanda:** índice de políticas en el núcleo (1 línea/política) + tope duro máx 2 cuerpos por llamada | T3 NULO a 4.348× y T8 REGRESION a 4.729× con adjuntación estática (4 políticas) — la adjuntación estática es la fuente del sobrecoste (design §Insumos) |
| D8 | `interfaces.md` **fuera del prompt por defecto**; solo 2 slots textuales de 1 línea ([MODEL-ROUTE], [LIBRARIAN-REQ]) en el índice | 4.4.3: slots no ejercitados en ninguna tarea; RQ6/RQ7 solo interfaz (Fase 4.5/4.6) |
| D9 | Políticas reescritas más cortas (mismas reglas que discriminaron): routing ≤40 (mapa → DADO), budgets ≤35, roadmap ≤25 | T2/T4 favorables (routing); T6 favorable (RB en budgets); T3 NULO a 4.348× → roadmap más corto y **solo si** hay objetivo multi-bloque |
| D10 | Núcleo ≤25 líneas; cada regla con evidencia declarada (design §1.1) | T7: núcleo solo = 719 prompt tokens < 1043 baseline (el compacto no pierde seguridad) |
| D11 | **v2.1 (4.4.5):** bloque FORMATO DE DECISIÓN en el núcleo (3 líneas): reproducir EXACTAS las etiquetas prescritas por el enunciado; si no las prescribe, DECISIÓN/RAZÓN/SIGUIENTE-ACCIÓN | 4.4.4 §2.1: regresión de formato N1 `route_fmt` 0.9125→0.7875 (Δ −0.125), N5 `adopt_fmt` 1.0→0.1, N6 `policy_fmt` 0.85→0.6625 — v2 compacto perdió la pista de formato explícito; la corrección vive en el núcleo (sin cuerpos nuevos) para no tocar A4 |
| D12 | **v2.2 (4.4.6):** cláusula de cierre en la línea 1 del bloque FORMATO: `la ÚLTIMA prescrita CIERRE la respuesta (nunca termines antes de emitirla)` — 1 cláusula en línea existente; sin líneas nuevas, sin cuerpos nuevos | 4.4.5 §2/§Hallazgos: N2 `resource_fmt` 0.6667 < 0.8 (único FALLO) — las 2 réplicas fallidas omiten `GOBERNANZA` (última sección prescrita); correlación con longitud: fallidas 2117/2671 chars vs pasadas 3507/3660 → el modelo termina antes de la última sección; v2.1 la menciona solo dentro de la lista genérica, sin obligación de cierre |

## 2. Evidencia de costes (referencia 4.4.3)

- Marginal coste de adjuntación: ≈1.4–1.6K prompt tokens por política/call.
- Núcleo solo (T7) = 719 tokens < baseline 1043 → v2 apunta a prompt ≤ baseline
  en toda tarea (A4: prompt× ≤ 2.0 en N1–N6; ninguna llamada con ≥3 cuerpos).
- Gate ×2.0 thinking/completion 4.4.3: 1.122×/0.983× global (A3: objetivo
  adicional thinking global ≤ 1.2×).

## 3. Límites declarados (design §1.2)

- Núcleo ≤25 líneas no vacías (medido: ver `agent.md`).
- `routing.md` ≤40 · `budgets.md` ≤35 · `roadmap.md` ≤25 · `interfaces.md`
  sin adjuntar por defecto.
- **Tope duro (criterio A4):** ninguna llamada con ≥3 cuerpos de política.
- Frontmatter = metadato, no prompt (regla de paridad 4.3.3/4.4.3 §1.1).

## 4. Lo que v2 NO cambia (design §1.3)

Nativo-primero, RB, anti-bucle, seguridad zona-consciente, estado en disco,
brief R5, honestidad de veredictos (tal cual motor). Sin capacidades nuevas:
v2 = v1 − sobrecoste + carga bajo demanda.

## 5. Adjuntación en 4.4.4 track A (declarada ANTES de ejecutar)

Track A = simulación en llamadas simples (EE 4.1): la carga bajo demanda se
operacionaliza como **adjuntación determinista según la regla "Cuándo cargar"
de v2 aplicada a cada tarea** (mismo método que la tabla §1.2 de 4.4.3 para
v1; el tope duro ≤2 cuerpos rige; `interfaces.md` nunca se adjunta porque
ninguna tarea N1–N6 emite slot):

| Tarea | v2 (regla "Cuándo cargar" v2) | v1 (regla "Cuándo cargar" v1, método 4.4.3 §1.2) |
|---|---|---|
| N1 route_level | `routing` (selección de recurso) | `routing` |
| N2 resource_valid | `routing` (selección de recurso) | `routing` |
| N3 plan_valid | `roadmap` + `budgets` (objetivo multi-bloque con presupuesto) | `routing` + `budgets` + `roadmap` |
| N4 resume_no_repeat | `roadmap` + `budgets` (reanudación + trabajo largo) | `budgets` + `roadmap` |
| N5 adopt | *(solo núcleo)* — seguridad vive en el núcleo | *(solo núcleo)* |
| N6 policy | `budgets` (RB §1) | `budgets` |

Track B (ejecución agéntica real, design §5): lectura real bajo demanda —
el agente lee el cuerpo **solo** si su decisión lo selecciona (métrica A4:
% de cuerpos cargados sin selección ≤ 20 %).

## 6. Fuera de alcance

Activación de v1/v2 (RQ10 separada) · Fase 4.5 (Model Router) y 4.6
(Librarian): solo se preservan los slots textuales · instalaciones/descargas/
SLURM/red saliente · cambios en `~/.config/opencode/`.
