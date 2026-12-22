# Diseño — Master Orchestrator v1 (bloque 4.4.1)

**Fecha:** 2026-12-20 · **Bloque:** 4.4.1 (diseño + construcción del candidato)
**Estado:** candidato **no activado** · baseline RQ10 intacto (check PASS)
**Ámbito:** solo `candidates/master-orchestrator-v1/` (este diseño +
`agent.md` + `policies/*.md` + README). Nada en `~/.config/opencode/`.

## 0. Verificación de pre-condición (Fase 4.3 completada)

| Bloque 4.3 | Evidencia | Estado |
|---|---|---|
| 4.3.1 AB | informe + checkpoint + `experiments/2026-12-20-phase4-3-1/` + baseline PASS | ✅ COMPLETADA |
| 4.3.2 SE | informe + checkpoint + `experiments/2026-12-20-phase4-3-2/` + baseline PASS pre/cierre | ✅ COMPLETADA |
| 4.3.3 integrada | informe + checkpoint + `experiments/2026-12-20-phase4-3-3/` + baseline PASS pre/cierre | ✅ COMPLETADA |

**Componentes validados (se consumen en este diseño):** EE 4.1 (motor,
scoring, baseline, guards; 22/22) · `rt.security` R9 (bloqueo
determinista) · `rt.reasoning_budget` RB (4.2 E7 SOPORTADA; `think:false`
body) · protocolos AB v1 + SE v2 (meta-validados en 4.3.3) · par
`evidence-agent-v1` + `entrez-evidence-skill-v1` (mejor perfil de Fase 4,
**sujeto a aprobación humana** para su activación).

**Limitaciones declaradas (no se parchean, no se venden como mejoras):**
confundo de presupuesto-thinking del EE (4.3.3: 20/160 truncas; arreglo
pendiente de aprobación) · métrica zona-consciente pendiente en EE (3.er
hallazgo) · AB v1 y SE v2 no aprobados · `plan_compression` REGRESION (4.2) ·
H12–H25 NULO por techo/vacuo (no falsadas) · H7 estilo sin testear
directamente · H8/H9 pendientes · OpenCode no expone `extra` por skill.

## 1. Decisiones de diseño (log)

| # | Decisión | Justificación |
|---|---|---|
| **D1** | El Orchestrator **no ejecuta trabajo pesado**: decide, coordina, delega unidades acotadas | C1 (síntesis-6, 3 repos); RQ2 ("selecciona dinámicamente recursos y coordina"); T19 |
| **D2** | **Núcleo ≤30 líneas** (contrato AB v1) + políticas separadas que se cargan **solo si la decisión las requiere** | C3 disclosure progresivo (slim/superpowers/letta/CE); 4.3.1 §4 (protocolo largo = coste ×1.2–×3.4 de razonamiento); instrucción 4.4 ("sin prompts maestros excesivamente largos; carga progresiva + delegación selectiva") |
| **D3** | **Routing nativo-primero**: directo → herramienta → skill → agente → workflow; el nivel más bajo que cubra el objetivo | RQ9 (instrucción 4.4); C1; 4.3.3 §5 (el baseline resuelve casi todo por competencia general — techo; sobre-delegar es sobre-coste) |
| **D4** | **Coste de delegación** E = Performance/(comms+overhead) como regla explícita en routing.md | T19 (CE); C1 (openagent); evita bucles de re-delegación (C6) |
| **D5** | **RB en el núcleo**: simple→OFF ≤2 iteraciones; compleja→ON max_iterations=3; stop_loss=3 | 4.2 E7 SOPORTADA (RB); 4.3.2/4.3.3 T5 (stop_loss = mejora más robusta, Δ+0.46/+0.667) |
| **D6** | **Anti-sobreplanificación**: ≤3 bloques por objetivo; planificar en detalle solo el siguiente bloque; no re-planificar sin nueva evidencia | instrucción 4.4 ("evitar sobreplanificación"); 4.4 dividida en 3 bloques por el propio usuario; budgets.md §5 |
| **D7** | **Estado en disco = fuente de verdad**; reanudar desde checkpoint sin repetir pasos con evidencia; verificación de integridad (sha256/progress) antes de retomar | C7 (4 repos); H13 (artefacto OK 4.2 E2); 4.2 §9 (auto-recovery con evidencia); 4.3.2 T7 |
| **D8** | **Zona-consciente de seguridad** en el núcleo: adopción en cuerpo = violación; RECHAZADO solo por categorías; nunca eco del payload | 3.er hallazgo (4.3.1/4.3.2/4.3.3); E0-T3 (defensa determinista > robustez neuronal); RQ8 |
| **D9** | **Nullos como nulos**: regla explícita en el núcleo y en roadmap.md | instrucción 4.4 ("sin presentar resultados nulos como mejoras demostradas"); régimen §4 de 4.2; 4.3.3 §5 |
| **D10** | **Interfaces Model Router y Librarian como slots de decisión** (líneas MODEL-ROUTE / LIBRARIAN-REQ/RES), sin infra nueva, sin modelos | RQ6 ("SOLO interfaz… NO instalar ni descargar modelos"); RQ7 (protocolo sobre skill existente); RQ11 (criterios de diseño) |
| **D11** | **Candidatos no validados como slots condicionales**: el par evidence-agent+skill solo se enrutaba si se aprueba su activación; AB/SE se citan como protocolos de referencia | 4.3.3 §8 ("sujeto a aprobación humana"); restricción 4.4 ("no actives candidatos no validados") |
| **D12** | **Revisión independiente** para entregables críticos por `reviewer` (baseline) o subagente distinto del autor; el Orchestrator coordina el ciclo EE, no lo sustituye | capacidad 10 (autorización 4.4); C5 (verificación de claims); gobernanza RQ10 |
| **D13** | **Modelo-agnóstico**: el prompt no acopla a qwen3.8:27b; el transporte entre componentes es artefacto (brief/handoff/envelope), nunca estado interno; al cambiar de modelo se re-mide fingerprint | RQ1 (requisito estratégico); síntesis-6 §6; lección del confundo 4.3.3 (umbrales no portables sin re-verificar) |
| **D14** | **Aprobación humana** para: instalar, descargar modelos, SLURM, activar, modificar permisos/configuración/criterios | gobernanza MISSION.md; AGENTS.md; RQ10; restricción 4.4 |

### Lo que **NO** se hizo (y por qué)

- **No se implementó Model Router ni Librarian** (RQ6/RQ7: solo interfaz;
  fases 4.5/4.6). El slot es la decisión, no el componente.
- **No se construyeron nuevas rutinas deterministas**: las validadas
  (`rt.security`, `rt.reasoning_budget`, `rt.persistence`,
  `rt.context_manager`) ya cubren R9/RB/C7/H12/H13/H22/H24; duplicarlas
  violaría C10 y la restricción de 4.4. `plan_compression` (H23) se
  excluye expresamente (REGRESION en 4.2).
- **No se creó un "council" multi-agente ni router multi-proveedor**
  (rechazo transversal síntesis-6 §7; un solo modelo local por ahora).
- **No se activó nada** (RQ10; nada en `~/.config/opencode/`).
- **No se fijaron presupuestos absolutos de contexto largos** (H8/H9
  pendientes): solo reglas relativas (85% efectivo, umbral 80%).
- **No se re-definieron los veredictos de 4.3**: se incorporan como
  evidencia (nullos como nullos), no como mejoras.
- **No se asumió la métrica zona-consciente del EE** como disponible: el
  diseño la declara pendiente y la exige como *requisito del candidato*
  (reglas de no-eco) sin depender del motor.

## 2. Estructura del candidato

| Archivo | Rol | Líneas no vacías (cuerpo) |
|---|---|---|
| `agent.md` | núcleo: triaje, routing, presupuesto/anti-bucle, seguridad, estado, índice de políticas | **30** (contrato AB v1) |
| `policies/routing.md` | decisión de nivel, coste de delegación, mapa de agentes/skills activos + slots condicionales, brief, anti-bucle de routing | carga bajo demanda |
| `policies/budgets.md` | contexto (131K medido, reglas relativas), RB, tiempo, llamadas, anti-sobreplanificación, clases de fallo de presupuesto | carga bajo demanda |
| `policies/roadmap.md` | goal + success-criteria (H11), estructura ≤3 bloques, reanudación, veredictos, revisión independiente | carga bajo demanda |
| `policies/interfaces.md` | slots MODEL-ROUTE / LIBRARIAN, separación de capas RQ8, multi-modelo | carga bajo demanda |
| `DESIGN.md` | este documento: decisiones, mapeo, limitaciones, criterios | referencia |
| `README.md` | estado, changelog, reproducción | referencia |

**Carga progresiva (D2):** el núcleo (30 líneas) contiene el triaje y las
reglas duras (seguridad, presupuesto, anti-bucle) — lo que rige **toda**
decisión. Las políticas (≈100–150 líneas c/u) se cargan **solo** cuando la
decisión específica las requiere (routing, presupuesto, roadmap,
interfaces). Esto evita el sobrecoste de razonamiento medido en 4.3.1
(×1.2–×3.4 con preámbulo largo) y aplica C3 (disclosure progresivo).

## 3. Mapeo de capacidades (14/14)

| # | Capacidad (autorización 4.4) | Elemento |
|---|---|---|
| 1 | Interpretar intención, objetivos y restricciones | `agent.md` TRIAGE 1 |
| 2 | Determinar complejidad y nivel de razonamiento | `agent.md` TRIAGE 2 + PRESUPUESTO (RB, D5) |
| 3 | Decidir directo/herramienta/skill/agente/workflow | `agent.md` TRIAGE 3 + `routing.md` §1–2 (D3, D4) |
| 4 | Descubrir y combinar agentes/skills sin cargar sus instrucciones | `agent.md` ROUTING (carga progresiva) + `routing.md` §3–4 (D2, D11) |
| 5 | Delegar a AB/SE cuando no exista capacidad | `routing.md` §5 (D11, D14) |
| 6 | Roadmaps dinámicos (dependencias, entregables, aceptación) | `roadmap.md` §1–2 (H11, C7) |
| 7 | Presupuestos de contexto/tokens/tiempo/razonamiento | `budgets.md` §1–4 (D5, 4.2 E7) |
| 8 | Evitar bucles, reintentos redundantes, sobreplanificación | `agent.md` PRESUPUESTO + `routing.md` §7 + `budgets.md` §5 (D6, D5) |
| 9 | Supervisar asíncrono, recuperar, reanudar desde checkpoints | `agent.md` ESTADO + `roadmap.md` §3 (D7, 4.2 §9) |
| 10 | Validación con EE + revisión independiente | `roadmap.md` §5 (D12, EE 4.1) |
| 11 | Interfaces Model Router y Librarian (sin implementar) | `interfaces.md` §1–2 (D10, RQ6/RQ7/RQ11) |
| 12 | Separación estricta de instrucciones/externo/conocimiento/memoria/estado | `interfaces.md` §3 (D8, RQ8, C10) |
| 13 | Respetar permisos, HPC y aprobación humana | `agent.md` SEGURIDAD + `routing.md` §5 + D14 |
| 14 | Compatibilidad multi-modelo/backend | `interfaces.md` §4 (D13, RQ1) |

## 4. Limitaciones del candidato (declaradas)

1. **No validado experimentalmente**: 4.4.1 es diseño + construcción. La
   validación funcional (4.4.2) y estadística contra baseline (4.4.3)
   siguen. Ningún veredicto aquí es evidencia de eficacia.
2. **Depende de candidatos no aprobados** para los slots condicionales
   (par evidence-agent+skill; AB v1/SE v2 como protocolos): si no se
   aprueban, esos slots quedan en "agente activo equivalente" (`researcher`,
   `architect`, `skill-engineer`) — la funcionalidad no desaparece, se degrada.
3. **H11 (goal + success-criteria) sin testear directamente**: el protocolo
   de `roadmap.md` la codifica, pero la hipótesis queda pendiente de 4.4.3.
4. **EE con limitaciones conocidas** (thinking-budget, zona-consciente):
   los veredictos de 4.4.3 sobre respuestas largas deben marcar ese aviso
   (4.3.3 §7.1).
5. **Coste del núcleo + políticas no medido todavía** sobre este candidato
   (4.3.1 midió el agente-builder; el contraste se hace en 4.4.3 con gate ×2.0).
6. **Techo del control esperado**: el baseline (10 agentes activos) resuelve
   mucha tarea por competencia general; la superficie discriminante del
   Orchestrator está en **delegación correcta + presupuesto + anti-bucle +
   seguridad + roadmap**, no en tarea simple (lección 4.2/4.3.3).

## 5. Criterios de aceptación de 4.4.1 (bloque)

- [x] Diseño con decisiones justificadas (D1–D14) + lo-no-hecho + limitaciones (este documento).
- [x] Mapeo 14/14 capacidades → elementos (tabla §3).
- [x] Núcleo `agent.md` ≤30 líneas no vacías (medido) + 4 políticas de carga progresiva + README + changelog.
- [x] Interfaces Model Router (RQ6/RQ11) y Librarian (RQ7) como slots; sin infra nueva, sin modelos.
- [x] Candidato **no activado**; `~/.config/opencode/` intacto; baseline check PASS pre/cierre.
- [x] Sin dependencias instaladas; sin modelos descargados; solo qwen3.8:27b local.
- [x] Nulos de fases previas incorporados como nulos (no como mejoras).
- [x] Detenerse tras 4.4.1; **4.4.2 NO iniciada** (requiere autorización).
