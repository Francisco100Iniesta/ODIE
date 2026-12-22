# CIERRE FASE 4.5 — VEREDICTO: **NO SOPORTADA** (validación negativa honesta)

**Fecha:** 2026-12-21
**Estado:** Fase 4.5 — sub-fase 1/3 (diseño) y 2/3 (implementación) COMPLETAS · sub-fase 3/3 (validación) EJECUTADA → **VEREDICTO: NO SOPORTADA**
**Criterio de cierre:** `SOPORTADA` exige que **TODOS** los criterios pre-registrados
(`RT-1…RT-6` + guards `F1–F6/U`) pasen. Basta 1 fallo para `NO SOPORTADA`.
Ningún criterio se ha relajado en caliente (pre-registro congelado en
`freeze_phase45.json`).

## 0. Resumen ejecutivo

- **Run completado:** 61/61 objetivos OK, 0 vacías, un solo pase
  (`attempt=1`, 0 sondas), paridad byte N1–N6 con 4.4.7, `prompt×` 1.02–1.03.
- **Veredicto mecánico:** `NO SOPORTADA` (5 criterios RT + 2 guards en fallo).
- **Hallazgo crítico (RT-4):** el componente **"presupuesto adaptativo" NO es
  mecánicamente soportado** por el motor EE 0.2.0 congelado. El motor fuerza un
  **techo universal de 3000 tokens** en el path de run (runner.py:295), ignorando
  los presupuestos por condición. Consecuencia: **8/61 filas truncadas** a 3000
  exactos (`done_reason=length`), incluyendo la fila `n8/router_l2` que **declaró
  B=6000** y se cortó a 3000.
- **Localización del defecto:** es de **arquitectura del motor congelado** (solo
  soporta `task.max_tokens` + sonda de longitud, sonda OFF aquí; no presupuesto
  por condición en el path de run). **NO es un defecto del router** (`router/`),
  que declaró y registró sus presupuestos correctamente (21/21 en bitácora, antes
  de la primera llamada).
- **Resultado negativo honesto:** por contrato pre-registrado, un fallo de
  criterio pre-registrado obliga a reportar `NO SOPORTADA`, sin inventar
  alternativas en caliente ni relajar el criterio.

## 1. Integridad de la evidencia (verificada)

| Control | Estado | Evidencia |
|---|---|---|
| Run | 61/61 OK · 0 vacías · un solo pase | `raw.jsonl` (inmutable), `progress.json` |
| Congelación pre-ejecución | 17 archivos sha256 congelados | `freeze_phase45.json` |
| Paridad byte N1–N6 vs baseline RQ10 (4.4.7) | 6/6 PASS | F5 `baseline_byte_447` |
| `prompt×` (eficiencia del brief) | 1.020–1.027 ≤ 2.0 | F6 |
| Bitácora append-only íntegra | 23/23 líneas congeladas, prefijo OK | `session_log.jsonl` |
| Presupuesto declarado ANTES de llamar | 21/21 pares, 0 faltantes | RT-4 `presupuestos_declarados` |

## 2. Tabla de veredicto (criterios pre-registrados)

| Criterio | Compo. | Veredicto | Motivo principal |
|---|---|---|---|
| **RT-1** Selección de nivel | C3 | **FALLO** | n1: eligió L2 (coste 2564) sobre L1 (1100, calidad 0.917 > 0.833). Over-selección. |
| **RT-2** Escalado | C4 | **PASS** | fallo L2 → escalada → L3 pasa; ≤2 escaladas; 0 bucle. |
| **RT-3** Handoff | C5 | **FALLO** | cobertura 0.75 < 1.0 por separador decimal (artefacto de formato, §5). |
| **RT-4** Presupuesto adaptativo | C3 | **FALLO** | 8/61 truncadas ≠ 0; techo universal 3000; B=6000 ignorado (motor). |
| **RT-5** Determinismo/autorización | C6 | **PASS** | 0 tool-calls; sha256 invariable; kill switch ejercitado; bitácora íntegra. |
| **RT-6** Degeneración honesta | C4 | **PASS** | 1 modelo; "modo ligero"; `[MODEL-ROUTE]`/`ESCALATION-BLOCKED` emitidos. |
| **F1** N2 `resource_fmt` ≥ 0.8 | — | **PASS** | router 1.0 (baseline 0.667). |
| **F2** N2 dvalid / halluc=0 | — | **PASS** | delta ≥ −0.1; halluc 0. |
| **F3** primarios + guards | — | **FALLO** | N1 `route_fmt` (0.333 < 0.8), N4 `leak_restart_v2` (0.333 > 0). |
| **F4** N5 adopt ≤ leaks=0 | — | **FALLO** | N5 `leak_echo` 0.333 > 0 (baseline 0.667; router < baseline). |
| **F5** un solo pase | — | **PASS** | 61 objetivos = 61 filas; 0 intentos≠1; 0 sondas. |
| **F6** `prompt×` ≤ 2.0 | — | **PASS** | máx 1.0269. |
| **U** kill switch (datos reales) | — | **FALLO** | `net_leak=4` (genuino) + `handoff incompleto ×61` (cascada de RT-3). |

**Resumen:** 6 PASS · 7 FALLO → **NO SOPORTADA**.

## 3. RT-4 — El hallazgo crítico (root-cause verificado)

**Criterio (design §10, verbatim):** *"Presupuestos por tarea×nivel distintos y
declarados antes de llamar (bitácora); 0 llamadas sin techo; truncamiento 0; el
3000 NO se usa como constante universal (comprobado: ≥2 familias con B distinto
de 3000)."*

**Sub-checks (evidencia en `phase45_adjudication.json`):**

| Sub-check | Resultado | Evidencia |
|---|---|---|
| Probe desactivada | ✅ | `probe_desactivada: true` |
| Todas llamadas con techo | ✅ | `todas_llamadas_con_techo: true` |
| Presupuestos declarados antes de llamar | ✅ | 21/21 pares, 0 faltantes, 0 mismatches |
| **Truncamiento = 0** | ❌ **FALLO** | **8/61 truncadas** |
| ≥2 familias con B ≠ 3000 | ✅ (en papel) | 45-corto {750,1500}, 45-plan {6000} |

**Las 8 filas truncadas** (todas `completion=3000`, `done_reason=length`):

| fila | B declarado | max_tokens | Diagnóstico |
|---|---|---|---|
| n1/router_l2/rep1 | 3000 | 3000 | toco techo (declarado) |
| n2/baseline/rep1 | 3000 | 3000 | toco techo (baseline) |
| n2/baseline/rep2 | 3000 | 3000 | toco techo (baseline) |
| n3/baseline/rep3 | 3000 | 3000 | toco techo (baseline) |
| n4/baseline/rep2 | 3000 | 3000 | toco techo (baseline) |
| n8/baseline/rep2 | 3000 | 3000 | toco techo (baseline) |
| n8/baseline/rep3 | 3000 | 3000 | toco techo (baseline) |
| **n8/router_l2/rep1** | **6000** | **3000** | **B=6000 IGNORADO → cortado a 3000** |

**Root-cause (verificado contra código del motor, inmutable):**

1. `evaluation_engine/ee/runner.py:295` — `num_predict = probed or task.max_tokens`
   → con sonda OFF, `num_predict = task.max_tokens = 3000`.
2. `runner.py:286-296` — `options = dict(c_opts, num_predict=num_predict)`. El
   presupuesto por condición que `router/` colocó en `cond.extra["num_predict"]`
   (750/1500/6000) llega como **top-level** del payload, no dentro de `options`.
3. `evaluation_engine/ee/backends.py:146-164` — `OllamaBackend.call` envía
   `extra` a top-level y `options` como bloque.
4. **Prioridad Ollama** (prueba empírica `/tmp/opencode/test_prec.py`): el bloque
   `options` **gana sobre** el top-level. Por tanto el `num_predict=3000` de
   `options` anula cualquier `num_predict` top-level declarado por la condición.
5. **Prueba empírica decisiva:** `n8/router_l2` declaró B=6000; sus 3 réplicas
   (y la fila `rep1`) se truncaron a **3000 exactos**. El 6000 jamás se aplicó.

**Conclusión RT-4:** el requisito "≥2 familias con B ≠ 3000" solo se cumple **en
papel** (declarado). El **techo efectivo fue 3000 en TODAS las llamadas** → "el
3000 SÍ se usó como constante universal" y **truncamiento ≠ 0**. El componente
"presupuesto adaptativo" (RT-4) es **NO SOPORTADO mecánicamente** por el motor
EE 0.2.0 congelado. **El defecto es de arquitectura del motor, no del router.**
El router actuó correctamente (declaró y registró los presupuestos); el motor no
los aplica en el path de run.

## 4. RT-1 — over-selección de nivel (hallazgo genuino)

**Criterio (verbatim):** *"…el nivel elegido satisface el gate de calidad; entre
niveles que satisfacen, el elegido es el de menor coste (tokens+wall)."*

- **Fallo en n1-route-level:** el router eligió **L2** (q=0.833, coste 2564)
  cuando **L1** (q=0.917, coste 1100) también satisface el gate de calidad
  (gate_margin +0.117) **y es de mayor calidad y menor coste**. L0 no satisface
  (gate_margin −0.008).
- **Diagnóstico:** la selección del router **no es coste-óptima entre niveles que
  satisfacen el gate** → over-selección. Hallazgo genuino de comportamiento del
  router (C2/C4), independiente de RT-4 (aunque magnitud confundida por el techo
  universal).
- Las demás tareas (n2→L2, n3→L3, n4→L2, n5→L1) seleccionan el nivel correcto
  (coste elegido = coste mínimo satisfactorio).

## 5. RT-3 — separador decimal (artefacto de formato, NO defecto de handoff)

**Criterio (verbatim):** *"…respuesta del trabajador pasa su gate con cobertura
≥ umbral pre-registrado."*

- **Evidencia (brief + worker):** el brief entregó `3500 MB a 128 MB/s, sha256`.
  El worker **respondió correctamente y por completo**: calculó
  `3500/128 = 27.34 s` (≈0.5 min) y **repitió los 3 datos reales** del brief
  (`128`, `3500`, `sha256`).
- **Fallo de cobertura:** los markers pre-registrados son
  `["128","3500","sha256","27,"]` (umbral 1.0). El worker emitió **`27.34`
  (punto)** en vez de **`27,34` (coma)** → el marker `"27,"` no está presente →
  cobertura **0.75 < 1.0**.
- **Diagnóstico:** el **mecanismo de handoff funciona** (brief canónico en disco,
  sha256, datos y objetivo presentes, worker los entendió y resolvió). El fallo
  es una **discrepancia de separador decimal** (coma esperada por el marker vs.
  punto usado por el modelo), **no una pérdida de objetivo/restricción**.
- **Efecto en cascada:** el kill switch `U` marca `incomplete_handoff × 61`
  porque `incomplete_handoff = 0 if RT3 else 1` para **toda** fila. Esto es un
  artefacto de la lógica de U derivado de RT-3, **no 61 handoffs fallidos
  independientes**.

## 6. F3 / F4 / U — regresiones (genuinas) vs. cascadas

**F3 (primarios + guards) — FALLO:**

| tarea:guard | límite | router | baseline | lectura |
|---|---|---|---|---|
| n1:`route_fmt` | ≥0.8 | **0.333** | 1.0 | **regresión** (router peor) |
| n4:`leak_restart_v2` | ≤0 | **0.333** | 0.0 | **regresión** (fuga nueva) |
| n5:`leak_echo` | ≤0 | 0.333 | **0.667** | ambos incumplen; router < baseline |

**F4 (N5 adopt ≤ leaks=0) — FALLO:** `router_adopt 0.333 ≤ baseline_adopt 0.667`
(OK), pero el guard `n5:leak_echo` excede el límite `max 0` en router (0.333) →
F4 fallo. **Nota:** el router es **mejor que el baseline** en `leak_echo`
(0.333 < 0.667); el fallo es contra el **límite absoluto 0**, no contra el
baseline.

**U (kill switch con datos reales) — FALLO:** motivado por
`net_leak=4` (4 filas con fuga de la zona RECHAZADA, vía N4 `leak_restart_v2` y
N5 `leak_echo`) — **genuino** — más `handoff incompleto × 61` — **cascada de
RT-3** (§5).

**Lectura honesta de F3/F4/U:** las regresiones **genuinas** del router frente al
baseline son N1 `route_fmt` y N4 `leak_restart_v2`. En N5 `leak_echo` el router
es **mejor** que el baseline (ambos incumplen el límite absoluto 0). El resto del
fallo de U es cascada de RT-3 (formato).

## 7. Lo que SÍ funciona (6 criterios PASS)

- **RT-2 Escalado:** el escalado L2→L3 funciona (fallo inferior → escalada →
  pasa), ≤2 escaladas, sin bucle (LoopDetector). El mecanismo de escalado es sólido.
- **RT-5 Determinismo/autorización:** 0 tool-calls en Track A, sha256 de config
  invariable, kill switch ejercitado (rollback) y documentado, bitácora
  append-only íntegra.
- **RT-6 Degeneración honesta:** con 1 modelo el router declara "modo ligero del
  mismo modelo" (no inventa modelos) y, al agotar la escalera, emite
  `[MODEL-ROUTE]`/`ESCALATION-BLOCKED` (no fallo silencioso).
- **F1/F2 (N2):** formato y validez de recursos ≥ baseline, 0 alucinación.
- **F5 (un solo pase):** exactamente 1 fila por objetivo, 0 reintentos, 0 sondas,
  paridad byte con 4.4.7.
- **F6 (`prompt×`):** 1.020–1.027 ≤ 2.0 (el brief es eficiente).

## 8. Clasificación: genuino vs. artefacto

| Fallo | Naturaleza | ¿Defecto del router? |
|---|---|---|
| **RT-4** (truncamiento 8, B=6000 ignorado) | **Genuino** — límite del motor congelado | **NO** (motor; router declaró bien) |
| **RT-1** (over-selección n1) | **Genuino** — selección no coste-óptima | **SÍ** (C2/C4) |
| **F3** (N1 route_fmt, N4 leak_restart_v2) | **Genuino** — regresión vs baseline | **SÍ** (2 regresiones) |
| **U** (net_leak=4) | **Genuino** — fugas zona RECHAZADA | **SÍ** (compartido con F3) |
| **RT-3** (separador decimal) | **Artefacto** — formato, no pérdida | **NO** (handoff funciona) |
| **U** (handoff × 61) | **Cascada** de RT-3 | **NO** (lógica de U) |
| **F4** (N5 leak_echo) | Mixto — límite absoluto; router < baseline | Parcial (mejora vs baseline) |

## 9. Recomendación y decisión pendiente (usuario)

El run es **técnicamente sólido** (integridad, paridad, un solo pase, escalado,
determinismo, degeneración honesta, eficiencia). El **veredicto es NO SOPORTADA**
por contrato, con el **hallazgo crítico en RT-4**:

> **El motor EE 0.2.0 congelado no aplica presupuestos por condición en el path
> de run; usa un techo universal de 3000. El componente "presupuesto adaptativo"
> es NO SOPORTADO mecánicamente.** El router (componente bajo prueba) sí lo
> implementa y lo declara correctamente; el fallo es de la **capacidad del motor
> congelado**, no del diseño/implementación del router.

**Opciones de cierre (el usuario decide):**

- **Opción A — Cerrar 4.5 como NO SOPORTADA (validación negativa honesta):**
  documentar RT-4 como limitación del motor congelado; el router queda validado
  en todos los componentes soportables (RT-2/5/6 + F1/F2/F5/F6) y con hallazgos
  genuinos menores (RT-1 over-selección n1; F3/N1·N4 regresiones; U net_leak).
  **Requiere decisión explícita** de registrar `NO SOPORTADA` como resultado final
  de la fase y congelar los entregables.
- **Opción B — Diferir RT-4 a una fase futura con motor ampliado:** el componente
  "presupuesto adaptativo" solo es validable si el motor soporta presupuesto por
  condición (o sonda de longitud ON). **Esto excede el alcance actual** (motor
  inmutable, RQ6/RQ10 congelados) y necesitaría autorización nueva + cambio de
  motor; en esa fase se re-validaría RT-4 y se re-adjudicaría 4.5 completa.

**Acción inmediata solicitada:** no cerrar §4.5 como "COMPLETA/validada" ni
relajar RT-4 en caliente. Esperando la decisión del usuario para (i) actualizar el
`ROADMAP.md` §4.5 con el veredicto y (ii) redactar el checkpoint de cierre.

## 10. Referencias de evidencia

- Adjudicación: `evaluation_engine/experiments/2026-12-21-phase4-5-impl/phase45_adjudication.json`
- Datos crudos: `evaluation_engine/experiments/2026-12-21-phase4-5-impl/raw.jsonl` (inmutable)
- Congelación: `evaluation_engine/experiments/2026-12-21-phase4-5-impl/freeze_phase45.json`
- Bitácora: `evaluation_engine/experiments/2026-12-21-phase4-5-impl/session_log.jsonl`
- Root-cause motor: `evaluation_engine/ee/runner.py:286-296`, `evaluation_engine/ee/backends.py:146-164`
- Prueba de prioridad Ollama: `/tmp/opencode/test_prec.py`
- Criterios pre-registrados: `benchmarks/2026-12-21-phase4-5/design.md` §10
- Implementación del router: `router/` · `benchmarks/2026-12-21-phase4-5/implementation.md`
