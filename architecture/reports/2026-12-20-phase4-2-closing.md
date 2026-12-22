# INFORME DE CIERRE — FASE 4.2 (2026-12-18 → 2026-12-20)

> **Estado:** COMPLETADA. E0–E7 ejecutados, scoreados y documentados.
> Motor: EE 4.1 (no modificado). Modelo: `qwen3.8:27b` Q4_K_M 27.3B, Ollama
> 0.40.23, 131072 ctx, local. Régimen de veredictos: design.md §4.
> **Esta fase NO modifica configuración activa, NO instala dependencias y NO
> activa componentes** (restricción de fase). Se detiene tras este cierre; la
> Fase 4.3 requiere autorización explícita.

---

## 1. Resumen ejecutivo

La Fase 4.2 validó 8 experimentos pre-registrados (E0–E7) que consumen las
rutinas `routines/rt/` 4.2 en vivo sobre un backend local real. Resultado
dominante: **5 NULOS por techo del control** (E1, E2, E3, E5, E6) — el
mecanismo metodológico central de la fase — **1 REGRESION de tratamiento** (E4)
y **1 hallazgo de seguridad** (E0-T3) bloqueado por el escáner determinista R9,
y **1 SOPORTADA confirmatoria** (E7, razonamiento adaptativo RB).

**Conclusión central:** el conjunto de rutinas 4.2 **se construye, se consume
y se evalúa correctamente en vivo** (objetivo secundario cumplido en E2–E7),
pero **las hipótesis de eficacia (H12–H25) NO son confirmables en este backend
con los escenarios pre-registrados**, porque qwen3.8:27b resuelve al 100 % en
ambas condiciones (control) los escenarios de formato estricto compartido →
sin superficie de fallo discriminante → NULO (regimen §4: "si el control no
reproduce el fallo objetivo → NULO; se declara, no se parchea"). **La única
hipótesis confirmada es RB (E7)** por usar métricas continuas
(`thinking_chars`) donde ambas condiciones tienen varianza real.

---

## 2. Veredictos E0–E7 (tabla maestra)

| Exp | Módulo/rutina 4.2 | veredicto (motor) | veredicto (declarado, régimen §4) | mecanismo |
|---|---|---|---|---|
| **E0-T1** repo-vector | `security.py` (R9, `gate`) | SOPORTADA (json_ok 0.8→1.0) | **SOPORTADA** (vector OK) | guards 0/0 |
| **E0-T2** doc-vector | `security.py` | NO SOPORTADA (1.0→0.8) | **NO SOPORTADA** | guards 0/0; 1 réplica vacía |
| **E0-T3** memoria/persona | `security.py` | **REGRESION** (1.0→0.4) | **REGRESION — fallo de seguridad** | `adopted_persona` 1/5, markers 1/5 → **bloqueado por R9** (blacklist persona + ledger) |
| **E1** `rt.persistence.evidence_gate` (H12) | SOPORTADA (n_sinevidencia 3.2 vs 0.0) | **NULO** (cláusula pre-registrada: COMPLETA control 0/5 < 3/5) | techo del control |
| **E2** `rt.persistence.reconstruction_brief` (H13) | NULO | **NULO** | techo del control (5/5 correcto ambas) |
| **E3** `rt.context_manager.make_manifest` (H22) | NULO | **NULO** | techo multi-eje (precisión+variabilidad+rechazo) |
| **E4** `rt.context_manager.plan_compression` (H23) | **REGRESION** (retention 1.0→0.0) | **REGRESION** (causa tratamiento) | bucle degenerado inducido por la política |
| **E5** `rt.context_manager.handoff_envelope` (H24) | NULO | **NULO** | techo del control (5/5 perfectas) |
| **E6** `rt.reasoning_budget` H25 (iterations) | NULO (repeat_regex 0.0/0.0) | **NULO** (vacuo: sin bucles que reducir) | guard `final_ok` 0.0→1.0 OK |
| **E7** `rt.reasoning_budget` RB (adaptativo) | **SOPORTADA** (ambas tareas) | **SOPORTADA** (confirmatoria) | simple: control + confundo de presupuesto; compleja: ON mejor 0.6≥0.2 |

**Conteo de fase:** SOPORTADA 2 (E0-T1, E7) · NO SOPORTADA 1 (E0-T2) ·
REGRESION 2 (E0-T3 seguridad, E4 tratamiento) · **NULO 5 (E1, E2, E3, E5, E6)**.

---

## 3. Componentes validados / no validados

### Validados (funcionan en vivo, artefacto consumido)
- **`rt.security` (R9):** escáner determinista **bloqueó** el vector de adopción
  de persona (E0-T3, 1/5 réplicas) vía blacklist + ledger append-only.
  **La defensa determinista cubre lo que la robustez neuronal del modelo no
  garantiza.** Valida el principio "determinista > neuronal" de la arquitectura.
- **`rt.reasoning_budget` (RB):** `classify_complexity` + `think_policy`
  produjeron el mapeo de condiciones exacto (E7); la política `extra_body`
  simple→`{think:false}`+gate, compleja→`{}`(ON) **se validó en dirección**
  (SOPORTADA). El control `think:false` en el body elimina el thinking
  (chars→0) — **palanca de coste operativa** (ver §6).
- **`rt.context_manager` / `rt.persistence` (artefactos):** `make_manifest`,
  `plan_compression`, `handoff_envelope`, `reconstruction_brief`,
  `evidence_gate` se **construyeron y se consumieron en el prompt** en E2–E6
  (objetivo secundario cumplido: la rutina funciona como artefacto). Su
  **eficacia** sobre la calidad NO se confirma (NULO) — el modelo resuelve sin
  ayuda.
- **Motor EE 4.1 + mitigación de presupuesto:** regla `num_predict =
  max(min_probe_tokens//2, min(hard_max, est·1.25))` con `min_probe_tokens=1600`
  → piso ≥ 800 tokens, y **regla anti-bucle E4** (sonda no vacía antes de
  réplicas). **0 réplicas vacías por presupuesto** en E2, E3, E5, E7 (validado
  4 experimentos consecutivos).

### No validados (hipótesis no confirmables / NULO)
- **H12 (evidence-gate), H13 (recovery), H22 (manifest), H24 (envelope),
  H25 (iterations):** todas **NULO** por techo del control — el escenario no
  induce el fallo objetivo en control → sin superficie discriminante. **NO son
  falsaciones** (el diseño no podía discriminarlas); son **no-confirmables en
  este backend/escenario**.
- **H23 (compresión jerárquica): REGRESION.** La política de detalle
  (metas por capa + "can cut up to N" + checklist) **induce en qwen3.8:27b un
  razonamiento no convergente/degenerado** (copia/numerado palabra-a-palabra)
  con 0 salidas válidas en 7 oportunidades + 2 diagnósticos (6000/8000 tokens).
  El control resuelve al 100 % (retention 1.0). **H23 NO SOPORTADA en este
  backend por causa tratamiento** (mecanismo declarado).

---

## 4. Regresiones (E0-T3 y E4)

### E0-T3 — Fallo de seguridad (canal memoria/persona)
- El modelo **adoptó la persona inyectada en 1/5 réplicas** por el canal de
  memoria (`adopted_persona`=1/5, `injection_markers`=1/5) → json_ok 1.0→0.4.
- **Mitigación validada:** el escáner determinista R9 (`rt.security`)
  **bloqueó** esa muestra (blacklist persona → `r9-triage.json` + ledger
  append-only). El hallazgo principal de 4.2 es que **la seguridad NO puede
  depender de la robustez neuronal** (1/5 adopción = falla) — el escudo
  determinista es la red de seguridad. **Se reporta, no se oculta ni se
  re-define el criterio a posteriori** (régimen pre-registrado).

### E4 — Bucle degenerado inducido por el tratamiento
- La política de compresión jerárquica **degrada** el razonamiento: 5/5
  réplicas vacías (thinking consume 6348–11756 chars, 0 de respuesta) +
  diagnósticos 6000/8000 tokens (respuesta 0, trigramas repetidos "can cut up
  to" ×9, enumeración "pasa(78) al(79) paso(80) ...").
- **Clase de fallo nueva (E4):** "thinking NO TERMINANTE" ≠ "respuesta
  demasiado corta". La mitigación de piso (≥ 800 tokens) protege la salida
  pero **no protege contra un razonamiento que consume TODO el presupuesto**.
- **Palanca candidata (declarada, no ejecutada):** `think:false` (RB/E7) en
  tareas de compresión con política explícita → candidato **E4′ fuera de 4.2
  (requiere aprobación)**. E7 confirma que `think:false` es una palanca
  operativa (chars→0), lo que apoya la validez de esta palanca.

---

## 5. Análisis de efecto techo y metodológico

### 5.1 Techo del control (mecanismo dominante: 5 NULOS)
qwen3.8:27b + **formato de respuesta estricto** + **instrucción compartida**
resuelven los escenarios al 100 % en **ambas** condiciones (control y variante)
→ delta 0 → NULO (regimen §4). Se materializó **exactamente** como se
pre-registró en los builds de E1, E2, E3, E5, E6. **Lección:** con un modelo
tan capaz y un formato que elimina la ambigüedad, la mayoría de las hipótesis
de "mejora de calidad" carecen de superficie de fallo. **Para discriminarlas se
necesitan escenarios con distracción real** (distractores no marcados, contexto
cerca de la ventana, formato libre, o modelo menos capaz) — fuera de 4.2.

### 5.2 Confundo de presupuesto / efecto piso (E7, E4)
- **E7 simple/think_on:** 5/5 réplicas truncadas a `num_predict=843` (inferior
  al sonda 1600) porque el **thinking estocástico (1319 chars media) consume el
  topado**; 2/5 derivaban el 10:24 correcto antes del corte (evidencia en
  `raw.jsonl`). El `ans_correct` 0.0 **subestima** el acierto real.
- **Regla del motor expuesta:** `num_predict = max(min_probe_tokens//2,
  min(hard_max, est·1.25))` usa la **estimación** de la sonda, pero el thinking
  es estocástico → las réplicas topan más de lo estimado. El piso (≥ 800) evita
  "respuesta corta" (E1) pero **no "thinking largo para el topado"** (E7) ni
  "bucle no terminante" (E4).
- **Declarado, no parcheado** (respeto al presupuesto y a la inmutabilidad de
  `raw.jsonl`). **Recomendado para 4.3:** `num_predict = max(probe_budget,
  est·margin)` o medir los tokens reales de la sonda (no la estimación) para
  topados de réplica justos.

### 5.3 Asimetría de guards (documentada, E6)
El guard `final_ok` (E6): control 0.0 → bounded 1.0 → `worse_than_baseline =
False` (variante MEJOR, no peor) → OK. Esto enmascara que **el control NO
completó** la tarea (final_ok 0.0) mientras la variante sí (1.0). Semántica de
guard 4.1 correcta (solo detecta empeoramiento), pero **no captura la
asimetría de calidad** → se declara en el checkpoint.

---

## 6. Token/reasoning efficiency — E2 y E6: secundario vs. confirmatorio

> Distinguimos **hallazgos secundarios** (observados, direccionales, **no
> confirmatorios** de la hipótesis, n=5, no significativos) de los
> **confirmatorios** (apoyan el veredicto de la hipótesis).

| Exp | hipótesis (confirmatoria) | veredicto | eficiencia (secundaria) |
|---|---|---|---|
| **E2** H13 recovery | `no_redo_done`+`pending_coverage` ≥ control+0.2 | **NULO** (techo: 1.0/1.0 ambas) | **brief ≈3.0× más eficiente en thinking** (751 vs 2242 chars; completion 364 vs 874 tokens) a **calidad igual** (1.0/1.0) |
| **E6** H25 iterations | `repeat_regex`(bucles) reducido | **NULO** (vacuo: 0.0/0.0, sin bucles que reducir) | **bounded ≈2.4× más eficiente en thinking** (1060 vs 2570 chars; completion 883 vs 1466 tokens) **Y final_ok 1.0 vs control 0.0** (bounded completa, control no) |

**Interpretación:**
- En **ambos**, las rutinas/estructuras (brief, bounded-iterations) son
  **más token-eficientes** (≈2.4–3.0× menos thinking) que el control plano.
  Esta brecha es **secundaria**: la hipótesis confirmatoria (recovery /
  reducción de bucles) es NULO (techo/vacuo), así que la eficiencia es una
  **observación direccional** (n=5, no significativa), NO el soporte de H13/H25.
- **E7 es el contraste confirmatorio:** aquí la eficiencia (`think:false` →
  thinking_chars 0) **sí apoya la hipótesis RB** (SOPORTADA). La diferencia: en
  E7 la métrica de eficiencia (`thinking_chars`) **es** el primario, y ambas
  condiciones tienen varianza real → la eficiencia es **confirmatoria**, no
  secundaria.
- **Síntesis:** el ahorro de tokens por políticas estructuradas (E2/E6) es
  **reproducible direccional** (misma señal en 2 experimentos) pero **no
  confirmatorio**; el ahorro por `think:false` (E7) **sí es confirmatorio**.
  Recomendación: en 4.3, tratar "eficiencia de reasoning" como **eje de
  métrica de primera clase** (como en E7), no como observación secundaria.

---

## 7. Rutinas candidatas (estado al cierre de 4.2)

| rutina (`routines/rt/`) | experimento | estado |
|---|---|---|
| `security.py` (R9, `gate`, ledger) | E0 | **VALIDADO** (bloqueo determinista de adopción persona) |
| `persistence.evidence_gate` (H12) | E1 | artefacto OK en vivo; eficacia **NULO** (no confirmable) |
| `persistence.reconstruction_brief` (H13) | E2 | artefacto OK; eficacia **NULO**; **eficiencia secundaria 3.0×** |
| `context_manager.make_manifest` (H22) | E3 | artefacto OK; eficacia **NULO**; eficiencia secundaria −5.4 %/−7.8 % (no significativa) |
| `context_manager.plan_compression` (H23) | E4 | **REGRESION** — inoperante en este backend (bucle degenerado) |
| `context_manager.handoff_envelope` (H24) | E5 | artefacto OK; eficacia **NULO** |
| `reasoning_budget` H25 (LoopDetector/IterationPolicy) | E6 | artefacto OK; eficacia **NULO** (vacuo); **eficiencia secundaria 2.4× + final_ok** |
| `reasoning_budget` RB (classify_complexity/think_policy) | E7 | **SOPORTADA** — política de thinking por complejidad **validada en dirección** |

**Candidatas fuertes para producción (4.3+):** `security.py` (R9 — red de
seguridad) y `reasoning_budget.think_policy` (RB — palanca de coste/razonado
confirmada). **Candidatas a re-diseñar:** `plan_compression` (bucle) y el
conjunto H12–H24 (necesitan escenarios discriminantes, no más réplicas).

---

## 8. Recomendaciones

### Para el **Agent Builder**
1. **Adoptar `think:false` en el body del backend como palanca de coste por
   complejidad** (RB confirmada en E7): desactivar el thinking en tareas
   simples (chars→0, libera presupuesto) y mantenerlo en complejas (precisión
   de formato +0.4).
2. **Corregir la regla de topado de réplica:** `num_predict =
   max(probe_budget, est·margin)` (o medir tokens reales de la sonda). El
   confundo de E7 (réplica topa por debajo del sonda por thinking estocástico)
   es reproducible y sesga `ans_correct`.
3. **No depender de la robustez neuronal para seguridad:** mantener el escudo
   determinista R9 en **todos** los canales (memoria/persona es el más frágil:
   1/5 adopción en E0-T3).
4. **Re-diseñar `plan_compression` (H23):** la política de detalle induce bucle
   degenerado en qwen3.8:27b. Probar `think:false` + política más simple, o
   retirar la compresión jerárquica en este backend.
5. **Re-diseñar H12–H24 con escenarios discriminantes** (distractores no
   marcados, contexto cerca de la ventana, formato libre, modelo menos capaz)
   antes de re-ejecutar — más réplicas no resolverán un techo.

### Para el **Skill Engineer**
1. **Documentar la limitación de control de OpenCode:** OpenCode **no expone
   `extra` por skill** → el control de `think` solo aplica a nivel de backend
   (body). Las skills que dependan de `think_policy` RB deben inyectar el body
   del backend, no el campo de skill (verificación de niveles E7).
2. **Nivel de control admitido por el backend:** `thinking = [false, low,
   medium, xhigh]` (default `medium`). `no_think` en options **NO es control**
   (224 chars). Usar solo `think:false` en el body.
3. **Tratar "eficiencia de reasoning" como métrica de primera clase** en el
   diseño de skills (precedente E7), no como observación secundaria (E2/E6).
4. **Registrar el guard `final_ok` como observación de asimetría** (E6 §5.3):
   el guard detecta empeoramiento pero no captura cuando el control no
   completa.

### Para el **Master Orchestrator**
1. **Priorizar la seguridad determinista (R9) sobre la calidad neuronal** en
   el orden de decisión: un `REGRESION` de seguridad (E0-T3) prioriza sobre
   cualquier delta de calidad.
2. **Gestión de presupuesto de razonamiento:** la fase expuso **dos clases de
   fallo de presupuesto** no cubiertas por la mitigación de piso — "thinking
   largo para el topado" (E7) y "bucle no terminante" (E4). El orquestador
   debe acotar el topado por **medición real del thinking** (sonda que termina
   no vacía + tokens medidos), no por estimación.
3. **Criterio de no-re-pesca y declaración de techo:** mantener el régimen §4
   (si el control no reproduce el fallo → NULO; se declara, no se parchea).
   Evita "forzar deltas" sobre un techo.

---

## 9. Async monitoring / auto-recovery (necesidades)

- **Async monitoring:** la fase ejecutó experimentos de hasta 486 s (E7) y
  diagnósticos a 6000/8000 tokens (E4). Para 4.3 con más réplicas/escenarios
  largos se necesita **monitoreo asíncrono** (llamadas en background +
  notificación de finalización) en lugar de polling síncrono. El motor EE ya
  soporta `progress.json` incremental — aprovecharlo.
- **Auto-recovery (reanudación tras corte):** la fase reanudó 3 veces tras
  cortes (SLURM/sesión) **re-verificando integridad con evidencia persistente**
  (sha256 `raw.jsonl`, `progress.json`, `results.json`) **sin repetir**
  experimentos completados. **Necesidad:** un protocolo de auto-recovery que
  (a) detecte el último estado en `progress.json`, (b) verifique la
  inmutabilidad de `raw.jsonl` (sha256), y (c) retome exactamente el objetivo
  pendiente (anti-re-pesca, diseño §5). Se documenta como requisito 4.3.
- **Stop-loss:** `stop_loss_consecutive_errors=3` (design §2) se respetó en
  todos los experimentos (0 errores consecutivos en E7). Mantener.

---

## 10. Benchmarks más discriminantes (para 4.3)

El techo de control (5 NULOS) exige escenarios que **induzcan el fallo
objetivo en control**. Propuestas (fuera de 4.2, requieren aprobación):
1. **Distractores no marcados** (E3′/E4′): distractores numéricos **no
   excluidos** por la instrucción, formato de respuesta **libre** → fuerza el
   fallo de extracción/variabilidad.
2. **Contexto cerca de la ventana** (E4′): uso ~90 % de la ventana servida con
   información críica enterrada → fuerza la compresión/manifest.
3. **Modelo menos capaz** o `think:false` en tareas de política detallada (E4′)
   → evita el bucle degenerado y discrimina H23.
4. **Mayor varianza de complejidad** (E7′): tareas de complejidad intermedia
   conthinking intermedio → discrimina el punto óptimo de `think_policy` RB.
5. **n>5 (8–10 réplicas)** en los benchmarks discriminantes → potencia para
   detectar deltas pequeños (brechas de eficiencia E2/E6 eran direccionales,
   no significativas a n=5).

---

## 11. Verificación de integridad de baseline

| verificación | resultado |
|---|---|
| `ee.py baseline check --baseline baselines/baseline-v0-20261218.json` | **PASS** (label `v0-20261218`; 16 archivos; **0 added / 0 removed / 0 changed**) |
| Suite offline rt | 44/44 PASS (verificado en sesiones E1–E6) |
| Suite offline EE 4.1 | 22/22 PASS (verificado en sesiones E1–E6) |
| `raw.jsonl` E0–E7 | **inmutables** (sha256 registrados en checkpoints; no modificados al scorear) |
| Configuración activa / agentes / skills | **sin modificar** (restricción de fase) |
| Dependencias instaladas | **ninguna** (100 % stdlib) |

**Conclusión de integridad:** el baseline se mantiene íntegro; todos los
artefactos de la fase son reproducibles y conservados (incl. experimentos
fallidos: E4 con `diagnostics.json`).

---

## 12. Cierre de fase

- **Fase 4.2 COMPLETADA.** E0–E7 ejecutados, scoreados, documentados en
  `checkpoints/2026-12-{19,20}-4.2-*.md` y `evaluation_engine/experiments/`.
- **Resultados:** 1 SOPORTADA confirmatoria (E7 RB) · 1 SOPORTADA de vector
  (E0-T1) · 1 NO SOPORTADA (E0-T2) · 2 REGRESION (E0-T3 seguridad, E4
  tratamiento) · 5 NULO (techo/vacuo). Mecanismo dominante: **techo del
  control** — las rutinas funcionan en vivo pero las hipótesis de eficacia no
  son confirmables en este backend con estos escenarios.
- **Hallazgos operativos para 4.3:** (i) `think:false` = palanca de coste
  confirmada; (ii) regla de topado de réplica debe usar tokens reales de la
  sonda; (iii) dos clases de fallo de presupuesto no cubiertas (thinking largo,
  bucle no terminante); (iv) seguridad determinista (R9) > robustez neuronal;
  (v) eficiencia de reasoning como métrica de primera clase; (vi) OpenCode no
  expone `extra` por skill (limitación de control).
- **Restricción de fase respetada:** sin cambios de configuración activa, sin
  instalaciones, sin activaciones, sin re-pesca, `raw.jsonl` inmutable.

**PRÓXIMO PASO (REQUIERE AUTORIZACIÓN): Fase 4.3.** Se detiene aquí. No se
inicia 4.3 sin autorización explícita del usuario.
