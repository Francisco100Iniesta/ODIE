# Síntesis comparativa — Superpowers · oh-my-openagent · oh-my-opencode-slim

**Fecha:** 2026-12-18 · **Fase:** 2 (cierre) · **Método:** integración de los tres
informes de análisis (`superpowers-analysis.md`, `repo1-oh-my-openagent.md`,
`repo2-oh-my-opencode-slim.md`). No se leyó material nuevo en esta sesión.
**Objetivo:** extraer el conjunto mínimo de mecanismos transferibles a nuestro
stack real: **un solo modelo** (`qwen3.8:27b`, ventana servida 131 K,
`NUM_PARALLEL=1`, `MAX_LOADED_MODELS=1`), sin plugins ni código externo,
solo **prompts, config, skills y procedimiento**.

---

## 1. Mapas por área (lo que aporta cada repo)

| Área | Superpowers | oh-my-openagent | oh-my-opencode-slim |
|---|---|---|---|
| Orquestación | — (harness mínimo) | Orquestador único no-ejecutor; 5 gates por unidad | Orquestador + especialistas; no-duplicación del host |
| Delegación | dispatch paralelo de workers | Router por **intención** (categorías) | Brief self-contained; localidad de contexto |
| Skills | Bootstrap inyectado + RED-GREEN-REFACTOR | Precedencia numérica + keywords | Progressive disclosure nativo; skills de disciplina |
| Memoria | — (skills en disco) | Markdown versionado + **ledger de acuerdos** | Codemap/estado acotado; config last-known-good |
| Contexto | Prefijo caché estable (3 modos) | Estado en disco + drafts resume-safe + pointers <4096 B | Cache-safe injection al tail; prompts frozen por sesión |
| Autonomía | "Match the Form to the Failure" | Goal + success-criteria; watchdog; QA a disco | Loop-guards; uncertainty rules; verificación de claims |

## 2. Consensos (mecanismos que comparten ≥ 2 repos → alta confianza)

**C1 — Orquestador no ejecuta trabajo pesado; delega unidades acotadas.**
Openagent: "never writes product code itself" (evidencia). Slim: el orquestador
"plans, delegates, reconciles and verifies" pero "can do small, clear work
directly when it already has the context". **Ajuste a nuestro stack:** la
excepción "trabajo pequeño con contexto propio" de Slim es más sana que la regla
absoluta de Openagent y evita delegaciones estériles con un solo modelo.

**C2 — Evidencia a disco como gate de "hecho".**
Openagent: "NO EVIDENCE FILE == NO QA == NO COMMIT" + ledger `.jsonl` auditado por
revisor independiente. Slim: "Require commands, exit statuses, evidence and
explicit skips; revalidate after edits". Superpowers: `verification-before-
completion`. → Transferible 1:1 como **skill/procedimiento** (H12 pendiente).

**C3 — Disclosure progresivo: inyectar poco, leer el resto.**
Slim: skills cargan body solo al invocar; codemap evita re-escaneo. Superpowers:
pointer <4096 B que manda a leer la directiva completa. Openagent: skill-pointer
truncation-safe. → En 131 K no es cuestión de espacio sino de **latencia de
prefill y dilución de atención**; mantener el prompt base mínimo y referenciar
archivos.

**C4 — Prompts frozen + inyección solo en cola (caché).**
Slim (cache-safe-injection, tripwires de test) y Superpowers (3 modos de petición
con prefijo idéntico; issue #894 sobre Qwen) coinciden: **cualquier inyección
propia debe ser byte-estable o de cola**. Esto es una restricción dura para
nuestros candidatos.

**C5 — Verificación de claims, no confianza en resúmenes.**
Slim: "Treat specialist summaries as claims and verify the produced artifacts".
Openagent: revisor independiente audita el done-claim. Superpowers:
`verification-before-completion`. → Regla transversal para nuestro agente.

**C6 — Detener bucles: no repetir lo que ya falló sin hipótesis nueva.**
Slim: tool-loop-guard (aviso 3, bloqueo 5; "does not resend the same unchanged
work"). Openagent: watchdog 300 s. Nuestra MISSION.md ya lo declara → reforzar,
no añadir.

## 3. Mecanismos distintivos (un solo repo → candidato a validar)

| # | Mecanismo | Origen | Transferible? (nuestro stack) |
|---|---|---|---|
| D1 | **Localidad de contexto**: el trabajo con contexto se queda con el dueño; reparación por continuación del mismo hijo, no lane nuevo | Slim | **SÍ** — es la mitigación directa del incidente de saturación (ver benchmarks/2026-12-18-incident-context-saturation.md) |
| D2 | **Ledger de acuerdos**: markdown + id por hash + inmutabilidad de lo escrito por humano + conteo de correcciones | Openagent | **SÍ** — H10; reemplaza a memoria compleja (sin locks/Kibitzer) |
| D3 | Brief de delegación self-contained (goal/constraints/paths/allowed edits/validation owner/expected evidence) + petición de usuario verbatim | Slim | **SÍ** — formato de prompt para `subagent`, costo ~1 K tokens |
| D4 | Codemap/mapeo jerárquico del repo; leer mapa > re-escanear | Slim | **SÍ (procedimiento)** — nuestro `ROADMAP`/`reports` ya son su equivalente; adoptar la regla explícita |
| D5 | Skill de redacción "Match the Form to the Failure" + micro-test RED-GREEN-REFACTOR con control | Superpowers | **SÍ** — ya es protocolo de `skill-optimization` (reforzar) |
| D6 | **Incident/evaluation registry**: registrar fallos reales como casos de evaluación con aserciones declaradas, réplicas, determinista-vs-flaky | Slim (evals) + Superpowers (evals TDD) | **SÍ** — el incidente de saturación se registra ya (Fase 2) |
| D7 | Council multi-modelo con asientos independientes | Slim | **NO** — un solo modelo; queda como concepto (auto-revisión con rol cambiado) |
| D8 | Precedencia numérica de skills + keywords como triggers | Openagent | **PARCIAL** — OpenCode ya resuelve discovery; keywords pueden entrar como texto de `description` ("Use when…") |
| D9 | Rutas de incertidumbre: at-least-once, "retain that uncertainty instead of manufacturing a terminal state" | Slim | **SÍ** — regla de prompt para reanudación tras fallos |
| D10 | Goal con success-criteria vinculantes | Openagent | **SÍ** — H11; formato de apertura de fase |

## 4. Propuesta de conjunto mínimo transferible (Fase 4)

Ordenado por (valor esperado ÷ coste de tokens), bajo la restricción C4 (caché)
y el principio "la brecha es disciplina, no mecánica" (Fase 1 §4.1):

1. **R1 — Regla de localidad de contexto + reanudación** (D1+D4+D9) → sección
   nueva en `AGENTS.md` existente (~300 tokens): "estado intermedio a disco antes
   de operar; si una sesión falla, el dueño del contexto continúa; nunca re-cargar
   para reparar". Mitiga directamente la saturación del 2026-12-18.
2. **R2 — Skill de verificación científica** (C2+C5) → `verification`:
   commands, exit statuses, artefacto a disco, revalidación tras ediciones.
   Redacción por "Match the Form to the Failure" (D5).
3. **R3 — Skill de debugging sistemático** (C6+D9) → anti-bucle con hipótesis
   nueva, umbral de detención, incertidumbre sin estados inventados.
4. **R4 — Formato de brief de delegación** (D3) → plantilla de prompt para
   `subagent` (solo cuando haya delegación real).
5. **R5 — Ledger de acuerdos minimalista** (D2, H10) → archivo versionado +
   protocolo de actualización; candidato a validar en Fase 3/4.
6. **R6 — Micro-test de cada candidato** (D5+D6, H7/H11/H12) → benchmarks/ con
   control sin guía, 5+ réplicas, varianza como métrica, determinista-vs-flaky.

**Rechazado para nuestro stack** (coincidente en los tres análisis):
enrutamiento multi-modelo, paralelismo como ganancia de velocidad, plugins/hooks
ejecutables, infraestructura de jobs paralela, telemetry, councils multi-modelo.

## 5. Hipótesis consolidadas para Fase 3

| H | Declaración | Origen |
|---|---|---|
| H7 | Estilo de presión de Superpowers no transfiere a qwen3.8:27b sin validación | Superpowers |
| H10 | Ledger de acuerdos minimalista mejora retención de procedimientos | Openagent |
| H11 | Goal con success-criteria vinculantes reduce bucles de auto-optimización | Openagent |
| H12 | Evidencia a disco + revisión independiente como gate de "hecho" es medible (control vs. gate) | Openagent + Slim |
| **H13 (nueva)** | La regla de localidad de contexto + estado-a-disco (R1) reduce la recurrencia de fallos por saturación de contexto vs. control | Slim (D1) + incidente 2026-12-18 |

## 6. Limitaciones de esta síntesis

- Se basa en **documentación declarada** de los tres repos; no se ejecutó su código
  ni se midió su comportamiento real.
- Slim: leí 7 archivos (codemap raíz + 4 codemap/doc + 2 docs parciales); no leí
  implementaciones de hooks (p. ej. umbrales exactos del loop-guard son
  declarados, no verificados en código).
- Openagent: solo documentación/AGENTS.md.
- Superpowers: 5 archivos con límite de fase.
- Ninguna conclusión sobre coste de tokens de nuestros candidatos está medida; la
  Fase 3 la hace.
