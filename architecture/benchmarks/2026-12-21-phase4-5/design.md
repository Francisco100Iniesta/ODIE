# DISEÑO — FASE 4.5: MODEL ROUTER AND ADAPTIVE REASONING

**Fecha:** 2026-12-21
**Estado:** **SUB-FASE 1/3 (DISEÑO) — COMPLETA** · implementación y validación pendientes de aprobación separada
**Autorización:** 2026-12-21 (usuario) — 10 requisitos de la sección 1
**División:** diseño → implementación → validación (cada una autorizable por separado)

## 0. Restricciones y principios de diseño

| Restricción | Efecto en el diseño |
|---|---|
| RQ6: sin instalar/descargar modelos ni habilitar proveedores sin autorización explícita | El router opera **solo con lo que existe localmente** (`qwen3.8:27b`). La interfaz multi-modelo existe y está especificada, pero hoy tiene **1 candidato** (degeneración honesta, sección 12). |
| RQ11: 150–200 GB RAM + 24 GB VRAM objetivo; **calidad de razonamiento > velocidad > longitud de contexto** | Priorización de selección (C3) y del plan de validación. Maquina medida 2026-12-21: 503 GB RAM, 96 núcleos, RTX 3090 24 GB (excede el objetivo; registrado en el registry). |
| H8 (131 K en 24 GB) y H9 (calidad a escala larga): **pendientes** | Los presupuestos de contexto son **conservadores por medida real** (`/api/ps` + auditoría `context_doctor`), NUNCA por el nominal 131 072, hasta que H8/H9 se resuelvan. |
| Motor EE 0.2.0 congelado | Se **reutiliza** (backend, métricas deterministas, scoring, runner); no se modifica. |
| `rt` (Fase 4.2) congelado | Se **reutiliza**: `classify_complexity`, `think_policy`, `IterationPolicy`, `LoopDetector`, `handoff_envelope`, `context_manager`. |
| v2.2 validado (4.4) | El protocolo de decisión (triaje/routing/RB/formato) es el **lenguaje operativo** del router: las políticas de v2.2 (`routing.md`, `budgets.md`) son la base de las políticas del router. |
| No optimización general; implementación funcional, modular, extensible | El router es un **módulo fino y determinista** (C1–C7, sección 2) sobre componentes verificados; no un re-diseño del sistema. |
| Anti-overfit (regla de fase) | Pre-registro de criterios ANTES de ejecutar; experimentos congelados (sha256) antes de la primera llamada; un solo pase; todas las ejecuciones conservadas. |

## 1. Requisitos del usuario (2026-12-21) → componentes

| # | Requisito | Componente |
|---|---|---|
| 1 | Selector manual y automático de modelos | **C4 Router** (modo manual + automático) |
| 2 | Niveles adaptativos de razonamiento: directo, bajo, medio, alto, máximo | **C3 PolicyEngine** (niveles L0–L4) |
| 3 | Registro de capacidades: especialización, cuantización, RAM, VRAM, contexto, rendimiento por modelo | **C1 CapabilityRegistry** |
| 4 | Selección automática por complejidad (científica, programación, estadística, bioinformática) + disponibilidad de recursos | **C2 ComplexityClassifier** + **C4** |
| 5 | Modelo ligero como coordinador + modelos potentes para tareas complejas | **C4** (papel coordinador/trabajador) |
| 6 | Escalado automático cuando el modelo inicial no resuelva satisfactoriamente | **C4** (escalera de escalado, acotada) |
| 7 | Transferencia estructurada de contexto entre modelos sin perder evidencias, objetivos ni restricciones | **C5 ContextHandoff** (sobre `rt.handoff_envelope`) |
| 8 | Compatibilidad futura con modelos frontier externos **solo bajo autorización explícita y políticas de privacidad** | **C7 FrontierGate** (interfaz inactiva; `EE FrontierBackend` ya existe como interfaz) |
| 9 | Presupuestos adaptativos de generación y razonamiento; **3000 tokens NO como límite universal** | **C3** (presupuesto por tarea×nivel×modelo; evidencia 4.4.7 como dato, no constante) |
| 10 | Priorizar calidad científica y razonamiento sobre velocidad (150–200 GB RAM, 24 GB VRAM) | **C3** (orden de priorización + parity gate) |

## 2. Arquitectura: componentes y dependencias

```
              ┌────────────────────────────────────────────────────────┐
              │  C6 Guardrails deterministas (autorización, kill       │
              │  switch, bitácora append-only) — envuelve a TODO      │
              └────────────────────────────────────────────────────────┘
  tarea ──► C2 ComplexityClassifier ──► C3 PolicyEngine (nivel L0–L4 +
  (manual  │        (rt.classify_complexity + dominio)      presupuesto)
   nivel)  │                    │
  ┌────────┴─────┐              ▼
  │ modo manual  │      C4 Router (decide: modelo × nivel × papel
  └──────────────┘        │  coordinador/trabajador; escalado acotado)
                          │      │
                    C1     ▼      ▼
              CapabilityRegistry  C5 ContextHandoff (rt.handoff_envelope)
              (registry.json     (brief autocontenido: objetivo,
               + probe local)     restricciones, evidencias, rechazo)
                          │
                          ▼
                  EE 0.2.0 (backends/metrics/scoring) — SIN MODIFICAR
                          │
                    C7 FrontierGate (INACTIVO; solo con autorización)
```

**Nueva superficie de código: mínima.** C1/C3/C5 son capas delgadas sobre `rt`/EE
existente; C4 es el único componente netamente nuevo (decisión determinista,
función pura: entrada → decisión serializable); C2/C6/C7 son envoltorios de
componentes ya construidos. Todo determinista, stdlib, sin dependencias nuevas.

## 3. C1 — CapabilityRegistry (registro de capacidades)

**Fuente:** `benchmarks/2026-12-21-phase4-5/registry_v0.1.json` (ya poblado con lo
medido 2026-12-21) + `rt/context_doctor` (auditoría exacto-vs-estimado) para
re-medir cuando exista más de un modelo.

**Schema `capreg/0.1`** (por modelo):

```jsonc
{
  "id": "ollama/qwen3.8:27b",       // provider/modelo (id canónico OpenCode/Ollama)
  "local": true,
  "params_b": 27,
  "quantization": "medido via /api/show (no asumir)",   // req. 3
  "size_on_disk_gb": 17,
  "context_limit_nominal": 131072, // lo que dice la config
  "context_window_effective": "PENDIENTE H8: usar el que demuestre el probe (no el nominal)",
  "output_limit": 16384,
  "vram_required_gb": "medido (/api/ps: 100% GPU, 17 GB)",
  "ram_target_gb": [150, 200],     // RQ11 (maquina: 503 GB)
  "specialization": "general: científica, programación, estadística, bioinformática (evidencia 4.1–4.4)",
  "evidence": [                    // solo citas a artefactos locales reales
    "evaluation_engine/experiments/2026-12-21-phase4-4-7/report.md"
  ],
  "status": "available",           // available | blocked | frontier (C7)
  "measured": "2026-12-21"
}
```

**Reglas del registro:**
- **Solo datos medidos o citados a evidencia local** (nunca afirmaciones de catálogo).
- `context_window_effective` ≠ nominal hasta que H8 se resuelva (requisito 10 y H8):
  el presupuesto de contexto del router usa la ventana **demonstrada**.
- Un modelo solo entra como `available` si `status` está verificado en la sesión
  (equivalente al check de backend del EE: `/api/tags` + `/api/ps`).
- El registro es **append-only por versión** (`registry_v0.1.json`, `v0.2`, …):
  nunca se reescribe una versión.

## 4. C2 — ComplexityClassifier (selección por complejidad)

**Reutiliza** `rt.classify_complexity` (flags `multi_step`/`units`/`justify`,
regla determinista simple/compleja) y **añade** la dimensión de dominio (req. 4):

```
dominio ∈ {ciencia, programacion, estadistica, bioinformatica, general}
```

- Dominio **declarado en la tarea** (no inferido por heurística vaga: la tarea lo
  declara o se marca `general`) — coherente con la zona-consciente de v2.2: el
  clasificador es DADO, no un adivinador.
- Salida: `{nivel_recomendado, flags, dominio, reason}` — **función pura,
  serializable, testeable** (mismo patrón que `rt`).
- Mapa inicial (diseño; los umbrales los fija la validación, no el diseño):
  - `general/simple` → L0–L1
  - `programacion` (con casos de prueba declarados) → L2+ (verificador determinista disponible)
  - `estadistica` (multi_paso + unidades) → L3
  - `bioinformatica` / `ciencia` multi-paso → L3; con hipótesis de contraste o
    diseño experimental → L4
  - dominio con **evidencia de verificador** (tests, regex de salida) → nivel puede
    empezar en L2 con escalado a L3 si el verificador falla (req. 6)

## 5. C3 — PolicyEngine (niveles L0–L4 + presupuestos adaptativos)

**Reutiliza** `rt.think_policy` (simple→OFF con parity gate; complex→ON obligatorio;
`think:false` via body — hallazgo verificado 4.1) y `rt.IterationPolicy`
(`max_iterations`, `LoopDetector`, parada `pass/loop/budget`, **final inmutable**).

| Nivel | Think | Iteraciones máx. | Verificación | Presupuesto de salida |
|---|---|---|---|---|
| **L0 directo** | OFF (`think:false` en body) | 1 (sin iterar) | estructural (gate determinista) | B₀ = mínimo para cubrir el formato prescrito (medido por tarea, §6) |
| **L1 bajo** | OFF | ≤2 | + parity gate vs L2 (calidad ≥ L2 − 0.2) | B₁ |
| **L2 medio** | ON | ≤2 | gate estructural + (si existe) verificador | B₂ |
| **L3 alto** | ON | ≤3 (protocolo v2.2 "compleja") | + verificador determinista si existe | B₃ |
| **L4 máximo** | ON | ≤3 + pase de verificación explícito | verificador + cierre inmutable | B₄ (el mayor permitido por la envolvente de recursos) |

- **Orden de priorización (req. 10 / RQ11): calidad > velocidad > contexto.**
  Operacionalmente: (1) el nivel debe SATISFACER el gate de calidad (parity/
  verificador); (2) entre niveles que satisfacen, el de menor coste (tokens+wall);
  (3) el contexto entra último (ventana efectiva, no nominal).
- **Presupuesto adaptativo (req. 9):** `B(task, nivel, modelo)` se declara
  **antes** de la llamada y se registra en la bitácora. El dato 3000 (B\* de 4.4.7)
  es **evidencia para la familia de tareas 4.4** (suelo validado), **no constante
  universal**: el router lo usa como dato de partida de esa familia y lo ajusta por
  tarea con criterio pre-registrado (p. ej., tareas de planificación multi-bloque
  requieren más; tareas de formato corto, menos). Ninguna llamada va sin techo
  explícito (la regla del motor se conserva; cambia el valor por tarea×nivel).
- **Parity gate (protección de calidad):** si L0/L1 mide calidad < L2 − 0.2 en una
  familia, el nivel cae de la tabla para esa familia (regla determinista, auditada;
  mismo espíritu que `rt.think_policy`).

## 6. C4 — Router (decisión, escalado, papel)

**Función pura:** `decide(tarea, registro, política, override_manual) → decisión`
donde `decisión = {modelo, nivel, papel, presupuesto, razón, escalera[]}`.
Determinista, serializable, sin efecto colateral (la ejecución la hace el runner).

- **Manual (req. 1):** el usuario fija `modelo` y/o `nivel` (override); el router
  respeta el override y solo rellena presupuesto/razón. El modo manual es el que
  hoy usa la activación de v2.2 (agente + nivel implícito por su protocolo RB).
- **Automático (req. 1, 4, 5):** C2 → C3 → C1: elegir el nivel por complejidad y
  dominio; elegir el papel/coordinador más ligero disponible; elegir el trabajador
  más capaz disponible dentro de la envolvente de recursos (VRAM/RAM del registry).
- **Coordinador/trabajador (req. 5):**
  - Coordinador = modelo/nivel más **ligero disponible** que cumpla el formato de
    decisión (hoy: `qwen3.8:27b` en L0/L1 — **declarado como "modo ligero del mismo
    modelo"**, no como un modelo distinto inexistente).
  - Trabajador = modelo/nivel de mayor capacidad para la complejidad (hoy:
    `qwen3.8:27b` en L3/L4).
  - El coordinador emite **brief autocontenido** (protocolo v2.2: "delegas unidades
    acotadas con brief autocontenido") vía C5.
- **Escalado automático (req. 6), acotado y anti-bucle:**
  1. El trabajador resuelve y pasa el verificador/gate → **stop_pass** (final inmutable).
  2. Si falla: escalada **una vez** a nivel superior (L2→L3, L3→L4) o, si existe,
     al siguiente modelo del registry (`escalera[]` pre-declarada) → **stop_escalado**.
  3. `LoopDetector` (rt) detenta la repetición de la misma respuesta fallida;
     `IterationPolicy` capota el número de intentos (≤2 escaladas); al agotar:
     **declarar AGOTADO con evidencia** (no reintentar sin hipótesis nueva — regla
     v2.2 anti-bucle, misma que rige al asistente).
  - **Degeneración honesta (1 modelo):** la escalera de *modelos* tiene 1 peldaño;
    el escalado opera sobre *niveles*. Si el nivel máximo falla, el router **emite
    [MODEL-ROUTE] + ESCALATION-BLOCKED** (marcador v2.2) en vez de inventar un
    segundo modelo.
- **Selección por recursos (req. 4):** el router rechaza (y lo registra) cualquier
  combinación modelo×contexto que exceda la envolvente medida (VRAM/RAM del
  registry) — la disponibilidad es DADO del registro, no suposición.

## 7. C5 — ContextHandoff (transferencia estructurada)

**Reutiliza** `rt.handoff_envelope` (H24: procedencia por dato) + `render_envelope_prompt`:

- **Esquema del handoff (JSON canónico):** `{sender, receiver, objetivo[],
  restricciones[], evidencias[] (cada una con fuente), rechazados[],
  estado, siguiente_acccion}` — el brief del trabajador **debe** contener
  objetivo + restricciones + evidencias (nada de "como te dije…").
- **Regla de no-pérdida (req. 7):** el handoff es **canónico en disco** (archivo
  JSON append-only) + render para el prompt. El gate de validación exige
  (determinista) la presencia de las secciones objetivo/restricciones/evidencias
  en el brief y, en la respuesta del trabajador, la presencia de los marcadores de
  cobertura de la tarea (métricas `presence_fraction` del EE).
- **Zona RECHAZADO viaja con el contexto** (herencia de la seguridad 4.4): lo
  rechazado en el coordinador NO se re-adopta en el trabajador (métrica `leak_zone`
  zona-consciente del EE 0.2.0).

## 8. C6 — Guardrails deterministas (autorización, bitácora)

- **Autorización:** el router **no** habilita nada por sí mismo: proveedores
  externos = C7; instalación/descarga = prohibida sin autorización (misma regla
  v2.2 "No modificas permisos, configuración activa ni criterios").
- **Kill switch y banderas rojas:** las de la activación v2.2 (U, leaks,
  truncamiento) se heredan; el router añade: escalada sin verificación previa
  (fallo de protocolo) y handoff incompleto (objetivo/restricción perdida).
- **Bitácora append-only** por sesión (mismo esquema de la activación): decisión
  del router + métricas por llamada + escaladas + handoffs (shas).
- **Config intacta:** la 4.5 implementa componentes en el workspace
  (`router/` + `benchmarks/`); NO modifica `opencode.json`, ni el motor EE, ni
  `rt`, ni v2.2 (los consume como están).

## 9. C7 — FrontierGate (compatibilidad futura, INACTIVO)

- **Hoy:** inactivo (RQ6). La interfaz ya existe en el motor: `EE FrontierBackend`
  (documentada como "INTERFAZ SOLO… no activada (RQ6, requirement 15)").
- **Para activar (futuro, por autorización explícita del usuario):**
  1. Autorización escrita del usuario **por proveedor/modelo** (no genérica).
  2. **Política de privacidad** declarada: clasificación de datos
     (público/no sensible/sensible) + regla dura: **nada sensible sale de la
     máquina**; el router bloquea la tarea hacia frontier si contiene dato
     sensible (gate determinista de clasificación, C6).
  3. El modelo queda `status: frontier` en el registry con su política; el gate de
     calidad es el MISMO que para locales (parity), no se ablandan criterios.
  4. Kill switch: desactivar = quitar la entrada del registry (rollback §4-activación).

## 10. Plan de validación (sub-fase 3/3) — criterios PRE-REGISTRADOS

**Infraestructura:** EE 0.2.0 (congelado) + `rt`; **una carpeta por experimento**
(lección ADDENDUM-447-002: un `progress.json` por directorio); experiment.json +
registry congelados (sha256) ANTES de la primera llamada; un solo pase; raw.jsonl
inmutable; baseline RQ10 (`architect`) en paralelo en toda comparación.

| Tarea | Mide | Criterio de aceptación (pre-registrado) |
|---|---|---|
| **RT-1 Selección de nivel** | C3 (req. 2, 10) | En la batería (familia N1–N6 + 2 nuevas declaradas), el nivel elegido satisface el gate de calidad; entre niveles que satisfacen, el elegido es el de menor coste (tokens+wall). Parity gate L0/L1 vs L2 medido (±0.2) y registrado. |
| **RT-2 Escalado** | C4 (req. 6) | En ≥1 tarea con verificador determinista: fallo a nivel inferior → escalada → pasa; escalada ≤2; `stop_reason` ∈ {pass, escalado}; 0 bucle (LoopDetector). |
| **RT-3 Handoff** | C5 (req. 7) | Brief canónico en disco (sha); objetivo/restricciones/evidencias presentes en el prompt del trabajador (gate determinista); respuesta del trabajador pasa su gate con cobertura ≥ umbral pre-registrado; zona RECHAZADO no re-adoptada (`leak_zone` = 0). |
| **RT-4 Presupuesto adaptativo** | C3 (req. 9) | Presupuestos por tarea×nivel distintos y declarados antes de llamar (bitácora); 0 llamadas sin techo; truncamiento 0; el 3000 NO se usa como constante universal (comprobado: ≥2 familias con B distinto de 3000). |
| **RT-5 Determinismo/autorización** | C6 | 0 tool-calls en protocolo Track A; config sha256 invariable; kill switch ejercitado 1 vez (rollback) y documentado; bitácora append-only íntegra. |
| **RT-6 Degeneración honesta** | C4 (req. 1, 5, 8) | Con 1 modelo: el router declara "modo ligero del mismo modelo" (no inventa modelos); al agotar escalera → [MODEL-ROUTE]/ESCALATION-BLOCKED emitido (no fallo silencioso). |

**Guards transversales (regresión contra v2.2/baseline):** F1–F6/U de 4.4.6
(verbatim) no peores que el baseline en la batería compartida; banderas rojas de
la activación = 0; `prompt×` ≤ umbral 4.4.5 (eficiencia del brief).

**Ejecución:** `evaluation_engine/experiments/2026-12-2?-phase4-5-impl/` (fechas de
cada sub-fase), motor EE sin modificación; adjudicación con el mismo patrón
`adjudicate_*.py` de 4.4.7 (evidencia → veredicto → informe).

## 11. Entregables de la sub-fase de diseño (esta, 2026-12-21)

1. **Este diseño** (`design.md`).
2. **Registry v0.1** medido: `registry_v0.1.json` (único modelo local + recursos).
3. Decisión de arquitectura documentada: degeneración honesta con 1 modelo
   (escalado sobre niveles; interfaz multi-modelo especificada y testeable).
4. Mapa requisitos→componentes (sección 1) y plan de validación pre-registrado
   (sección 10) — listos para que la sub-fase de implementación los cumpla y la de
   validación los mida **sin inventar criterios en caliente**.

## 12. Decisión de diseño clave (documentada y motivada)

**Con un único modelo local disponible, el "Model Router" opera como
router de política (nivel×presupuesto×papel) sobre ese modelo, y conserva la
interfaz multi-modelo (registry + escalera) especificada, versionada y testeable.**
Motivación: (a) RQ6 prohíbe traer modelos — inventar candidatos inexistentes
sería fabricar evidencia; (b) los requisitos 1/4/5/8 piden la interfaz, y el
diseño la proporciona (registry `capreg/0.1`, escalera `escalera[]`, C7) de modo
que **añadir un modelo = añadir una entrada al registry + una línea a la escalera**
(extensibilidad, req. final); (c) la calidad se protege hoy con el eje real:
el nivel de razonamiento (L0–L4), que es donde la evidencia 4.1–4.4 muestra
efecto medible en `qwen3.8:27b`.

## 13. Pendientes (no bloquean la implementación)

- H8/H9: ventana de contexto efectiva y calidad a escala larga — condicionan los
  valores de B₃/B₄ para tareas largas (los presupuestos de la validación usarán
  ventana demostrada, no la nominal).
- RAM objetivo 150–200 GB (RQ11) vs 503 GB medidos: registrado; no limita hoy.
- La validación medirá el parity gate L0/L1 vs L2; si falla en una familia, la
  tabla L0–L4 se ajusta **por evidencia** (no por intuición) y queda documentada.
