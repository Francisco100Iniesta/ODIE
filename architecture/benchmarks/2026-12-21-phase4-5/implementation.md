# IMPLEMENTACIÓN — FASE 4.5: MODEL ROUTER AND ADAPTIVE REASONING (sub-fase 2/3)

**Fecha:** 2026-12-21
**Estado:** **COMPLETA** · Suite offline **36/36 PASS** · sin inferencia
**Base:** `design.md` (sub-fase 1/3) + `registry_v0.1.json` (capreg/0.1 medido)
**Autorización:** usuario 2026-12-21 — "Sí, implementar 4.5"
**Alcance confirmado:** módulo delgado determinista `router/` sobre `rt` (4.2)
y EE 0.2.0 (congelados); solo stdlib; sin nuevas dependencias; sin tocar configs;
sin instalar modelos; **sin ejecutar inferencia hasta la sub-fase de validación**.

---

## 0. Principios de implementación (coherentes con design §0/§2)

- **Delgado, stdlib, determinista:** decisiones = funciones puras (entrada →
  dict serializable). **Nada** de `decide()`/`policy()` hace I/O ni llama al
  modelo; la ejecución la hace el runner del EE.
- **Reutiliza, no duplica:** `ee.jsonutil` (I/O atómica, hashing, append-only),
  `rt.classify_complexity`, `rt.think_policy`, `rt.IterationPolicy`,
  `rt.handoff_envelope`. Ninguna constante de `rt`/EE se copia a `router`.
- **Degeneración honesta (1 modelo local, design §12):** la escalera tiene 1
  peldaño de modelo; el escalado opera sobre **niveles** L0–L4; el
  coordinador/trabajador se declara como "modo ligero/potente del mismo
  modelo". No se inventa un modelo inexistente.
- **Evidencia, no catálogo:** `FAMILY_BASES` (familia 4.4 → base 3000 = B\* de
  4.4.7) y `OUTPUT_CAP` (12000, celda admisible 4.4.7) citan evidencia local.
  3000 es un DATO de familia, **no constante universal** (req. 9).
- **Fail-safe:** sin base declarada → presupuesto `None` → llamada BLOQUEADA
  ("ninguna llamada va sin techo explícito"). FrontierGate **INACTIVO** por
  defecto (RQ6). Contexto: solo ventana demostrada (H8 pendiente → `effective:
  null` → sin techo absoluto; el nominal NO se usa).

---

## 1. Componentes (design C1–C7 → archivos)

| Componente | Archivo | Responsabilidad |
|---|---|---|
| Contratos/helpers | `common.py` | version, schemas, LEVELS L0–L4, ROLES, `canon`/`sha_canon`, re-exports de `rt`/`ee`, `FAMILY_BASES`, `OUTPUT_CAP`, `TamperError` |
| **C1** CapabilityRegistry | `registry.py` | carga/validación `capreg/0.1` (solo lectura), `available_models`, `fits_machine` (envolvente medida), `context_budget` (H8 → sin techo), **append-only por versión** (`save_new_version` nunca reescribe; id duplicado → error; destino existente → `TamperError`) |
| **C2** ComplexityClassifier | `classifier.py` | `rt.classify_complexity` + dimensión de **dominio declarada** (no inferida). Mapa: `programacion` clave en el **verificador** (design §4); hipótesis → L4; verificador → piso L2 |
| **C3** PolicyEngine | `policy.py` | tabla L0–L4 (think/iteraciones/verificación), `policy_for` (think on/off por regla; complex → ON forzado), `resolve_base` (evidencia por familia), `budget` (adaptativo: base×bloques, cap; base None → bloqueado), `parity_gate` (±0.2) |
| **C4** Router | `router.py` | `decide(task, reg, overrides)` **puro** (manual/auto; modelo×nivel×papel; presupuesto declarado; escalera). `escalate` (≤2, anti-bucle por artefacto repetido, agotamiento → `ESCALATION-BLOCKED`). Degeneración honesta en `_role_for` |
| **C5** ContextHandoff | `handoff.py` | `build_brief` canónico (objetivo/restricciones/evidencias con fuente/rechazados/estado/siguiente_accción) sobre `rt.handoff_envelope`; `gate_brief` (no-pérdida + integridad); `save_brief` (idempotente por id; tamper → `TamperError`); `render_brief_prompt`; `gate_response` (cobertura + anti re-adopción zona RECHAZADA) |
| **C6** Guardrails | `guardrails.py` | `KILL_SWITCH_RULES` (hereda v2.2 + escalada sin verificación + handoff incompleto), `evaluate_kill_switch` (U, halluc, leaks, fmt<0.8×5, trunc>20 %), `red_flags`, `log` (append-only), `session_rows`, `verify_configs` (sha256) |
| **C7** FrontierGate | `frontier.py` | **INACTIVO** (RQ6): local → no aplica; frontier + gate inactivo → RECHAZO. Rama futura testeable (autorización por modelo + política de privacidad + regla dura "nada sensible sale de la máquina") |
| Tests offline | `tests/test_offline.py` | suite determinista (mini-framework idéntico a `rt`/EE), 36 pruebas C1–C7 + determinismo |

---

## 2. Verificación (offline; sin llamadas al modelo)

```
$ python3 router/tests/test_offline.py
...
36/36 pruebas pasaron
```

- **Determinismo:** `decide()` dos veces sobre la misma tarea → `id` idéntico
  (sha256 canónico). Verificado en el smoke: `id1 == id2` (fe8288b9…),
  `level=L3`, `model=ollama/qwen3.8:27b`, `budget=3000`.
- **Cobertura:** registry (carga/validación/append-only/H8) · classifier
  (mapa + dominio no inventado + serializable) · policy (tabla/think/budget/
  parity/base) · router (auto/manual/rechazo/escalera/anti-bucle/agotamiento/
  pass-inmutable/determinismo) · handoff (gate/fuentes/idempotencia/tamper/
  render/coverage) · guardrails (kill switch/banderas/bitácora/configs) ·
  frontier (inactivo + rama futura).
- **`py_compile`** sobre todos los módulos: OK.
- **Sin colateral:** `rt/` y `evaluation_engine/` **no modificados** (verificado
  por mtime). Agentes/configs v2.2 intactos (sha256 `7a022c46…` sin cambio).
- **Sin I/O de decisión:** las rutas solo se escriben en tests (tmpdir) y en
  `save_new_version`/`save_brief`/`log`, nunca dentro de `decide()`/`policy_for`.

---

## 3. Evidencia (hashes, sha256[:16])

| Archivo | sha256[:16] |
|---|---|
| `router/__init__.py` | `270a32235aab4afb` |
| `router/common.py` | `e2bdb1cc9ca2babe` |
| `router/registry.py` | `0fb7b1ea43f2b13d` |
| `router/classifier.py` | `1ddae8b253066836` |
| `router/policy.py` | `8f4b7da5bf7c68e9` |
| `router/router.py` | `5d0239340b364230` |
| `router/handoff.py` | `0c5ec52f1ac43864` |
| `router/guardrails.py` | `a7bcb625b22594dd` |
| `router/frontier.py` | `d89b5e9166f991a6` |
| `router/tests/test_offline.py` | `110f1ee5a669671f` |

Suite: **36/36 PASS** · exit code 0 · `python3 router/tests/test_offline.py`.

---

## 4. Decisiones de implementación no triviales

- **C2 `programacion` clave en el verificador (no en la complejidad):** design
  §4 dice "con casos de prueba declarados → L2+; (sin tests) → L3". Así se
  implementa: `programacion + verifier → L2` (escalable a L3 si falla),
  `programacion + sin verifier → L3` (auto-verificación por razonamiento).
  Corrección detectada por la suite (el mapa inicial claveaba por complejidad).
- **C4 `task_spec`** se conserva en la decisión para **re-derivar la política**
  tras una escalada de nivel (mantiene complejidad: `multi_step/units/justify`),
  en vez de re-clasificar desde el `reason`.
- **C5 `save_brief`** distingue: mismo `id` + contenido alterado → `TamperError`
  (integridad); ruta ya usada por **otro** handoff → `ValueError` (no
  sobreescribir). Ambos auditables.
- **C6 kill switch** evalúa la racha `resource_fmt<0.8` **desde el final** de la
  bitácora (últimas N consecutivas), no como global — coherente con la regla
  v2.2 "×5 consecutivas".
- **C7** `classify_data` → `sensible` por defecto (fail-safe; AGENTS: nunca
  salir con datos no autorizados). La tarea declara su clase, no se adivina.

---

## 5. Limitaciones conocidas (honestas; no se maquillan)

- **H8 pendiente** → `context.effective = null` → el router **no fija techo
  absoluto de contexto** (marca `H8_pendiente` en flags). El nominal 131072 NO
  se usa como presupuesto.
- **1 modelo local** → la escalera de modelos tiene 1 peldaño; el escalado real
  opera solo sobre niveles. La rama multi-modelo existe y es testeable, pero
  requiere una nueva entrada en el registry con evidencia.
- **`parity_gate`** se declara y se testea, pero **se aplica** en la validación
  (runner del EE), no aquí — coherente con "el diseño no fija umbrales en
  caliente".
- **Presupuestos** son *declarados antes de llamar*; la medición real de
  coste/calidad es competencia de la sub-fase de validación (RT-1…RT-6).

---

## 6. Estado operativo

- **Sub-fase 2/3 (implementación): COMPLETA.** No se ejecuta inferencia.
- **Sub-fase 3/3 (validación): PENDIENTE DE APROBACIÓN** — criterios RT-1…RT-6
  pre-registrados en `design.md §10`. No se inventan criterios en caliente.
- Kill switch v2.2 sigue disponible en cualquier momento (barreras §5 del
  registro de autorización).
- Para re-ejecutar la suite: `python3 router/tests/test_offline.py` (determinista,
  sin red, sin modelo).
