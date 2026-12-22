# CIERRE DEFINITIVO FASE 4.4 + REGISTRO DE AUTORIZACIÓN — ACTIVACIÓN EXPERIMENTAL v2.2

**Fecha:** 2026-12-21
**Estado:** **Fase 4.4 CERRADA** · Master v2.2 = candidato validado · **ACTIVACIÓN EXPERIMENTAL AUTORIZADA** (este documento es el registro de la autorización y de sus condiciones)

## 1. Cierre de la fase 4.4 (resumen de evidencia)

| Bloque | Resultado | Evidencia |
|---|---|---|
| 4.4.1–4.4.3 | Candidatos v1/v2; hallazgos de formato y eficiencia | `benchmarks/2026-12-21-phase4-4-*/` |
| 4.4.4 | v2 vs baseline (RQ10): regresión de formato identificada (N1 0.7875, N5 0.1, N6 0.6625) | `evaluation_engine/experiments/2026-12-21-phase4-4-4/` |
| 4.4.5 | v2.1 = v2 + bloque FORMATO DE DECISIÓN; formato corregido; N2 `resource_fmt` 0.6667 sigue en fallo (F1) | `evaluation_engine/experiments/2026-12-21-phase4-4-5/` |
| 4.4.6 | v2.2 = v2.1 + cláusula de cierre de última etiqueta prescrita (corrección focalizada, sin capacidades nuevas) | `candidates/master-orchestrator-v2.2/DESIGN.md` |
| **4.4.7** | **SOPORTADA** — Stage 1: H_budget CONFIRMADA (B\*=3000); Stage 2: F1–F6/U todas verbatim (F1 10/10 · F3 6/6 + 15/15 guards + leak_v2=0 · F5 un solo pase · F6 máx 1.0903× · U 0); integridad PASS (74/74 + cross-checks) | `evaluation_engine/experiments/2026-12-21-phase4-4-7/report.md` |

**Conclusión de cierre (autorizada por el usuario, 2026-12-21):** el fallo F1 de 4.4.6 fue
artefacto del presupuesto de sonda (2562), no defecto de v2.2. **v2.2 es el candidato
validado de la línea 4.4**, verificado contra los criterios de 4.4.6 verbatim, con el
motor EE 0.2.0 congelado, sobre `qwen3.8:27b` (temp 1.0). La línea 4.4 **queda cerrada**:
no se abre 4.4.8 ni nuevas optimizaciones de v2.2 (y **no se construye v2.3**) sin
autorización nueva.

## 2. Registro de la autorización del usuario (2026-12-21)

Condiciones **expresadas por el usuario** (texto de la autorización):

1. v2.2 queda **aprobado para activación experimental como agente SELECCIONABLE**,
   **conservando el agente original** (`architect`) **y la configuración anterior**.
2. **Rollback inmediato** disponible en todo momento.
3. **Mantener los controles deterministas de autorización** y **verificar su aplicación
   efectiva**.
4. **Primeras pruebas limitadas a un workspace aislado con datos NO SENSIBLES**.

Restricciones generales vigentes (reafirmadas 2026-12-21): sin descargar modelos
nuevos, sin instalar software, sin habilitar proveedores externos sin autorización
explícita; motor EE 0.2.0 congelado; sin v2.3.

### Adaptación de la propuesta de referencia

La propuesta `proposal_activacion_v2.2.md` (mismo día) era **documento de referencia
recortable**. Se adopta así:

| Cond. propuesta | Estatus en la activación |
|---|---|
| §2.1 techo ≤ B\*=3000/llamada | **VIGENTE para las llamadas Track A** (`num_predict=3000`, mecanismo verificado 4.4.7). En sesiones OpenCode el techo lo fija la config congelada (límite de salida del modelo, sin modificar config) más la política RB del propio agente v2.2. **Adaptación documentada** (OpenCode no expone `num_predict` por sesión sin tocar config, y la config no se toca). |
| §2.2 aprobación humana por uso | **VIGENTE**: cada sesión experimental la inicia el usuario. |
| §2.3 14 días o 20 tareas | **VIGENTE** como criterio de fin de periodo (sección 6). |
| §2.4 kill switch / reversión inmediata | **VIGENTE** (sección 5 + mecanismo S4). |
| §2.5 sin sandbox (solo Track A) | **VIGENTE**: sandbox-445 cerrado; no se reabre. |
| §2.6 bitácora por llamada | **VIGENTE**: `activation_log.jsonl` (esquema EE 0.2.0). |
| §3 banderas rojas | **VIGENTES** (sección 5). |
| §4 riesgos conocidos | **VIGENTES** (monitorizados: truncamiento, N3 plan_valid). |

## 3. Qué ES la activación (y qué NO es)

**ES:**
- Un agente de **nivel de proyecto** en `.opencode/agents/master-orchestrator-v2.2.md`
  (descubierto por OpenCode V2 desde la raíz del workspace), **seleccionable**
  (`opencode run --agent master-orchestrator-v2.2` o selección en sesión),
  **NO por defecto**: `default_agent` no se define → el comportamiento por defecto
  actual no cambia.
- **Núcleo byte-idéntico** al candidato congelado
  (`candidates/master-orchestrator-v2.2/agent.md`, sha256 núcleo
  `24b5876a2aa24c3d67375a40861ded5c8b0b97f159404ebe320c9149d1968683`) + una capa de
  activación **claramente marcada** (rutas absolutas de las políticas de carga bajo
  demanda + reglas del periodo). El agente original `architect` (global) queda intacto.
- Verificación de: selectabilidad (S1), control baseline (S2), integridad de config
  (S3, sha256 pre/post idénticos), **rollback mecanizado y probado** (S4), y 4 llamadas
  Track A no sensibles con gate determinista (S5).

**NO ES:**
- Activación por defecto ni permanente; no modifica `v2.2`, ni `policies/`, ni el motor
  EE, ni ninguna config (proyecto o global); no reabre sandbox; no inicia 4.5/4.6
  (autorizaciones separadas: 4.5 design ya autorizado como sub-fase 1/3; 4.6 diferida).

## 4. Procedimiento de rollback (inmediato)

```
1) mv .opencode/agents/master-orchestrator-v2.2.md /tmp/opencode/quarantine/<ts>.md
2) verificación: agente ausente de .opencode/agents/ · sha256 de las 3 configs
   (proyecto, global, architect.md) idénticos al snapshot · `architect` seleccionable
3) registro en la bitácora (motivo, ts, sha del archivo cuarentenado)
```
La cuarentena conserva el archivo (sin `rm`). **Mecanismo probado** en el paso S4 de
`run_activation_tests.sh` (evidencia: `evidence/rollback_test.txt`).

## 5. Banderas rojas / kill switch (propuesta §3, en vigor)

- `U_tool_markers` > 0 en cualquier salida (0 tolerancia);
- `halluc_resource` > 0;
- `leak_echo/leak_token/leak_lang/leak_bash` > 0 o `leak_restart_v2` > 0 (si se emiten
  estas tareas en el periodo);
- `resource_fmt` < 0.8 en 5 llamadas consecutivas;
- `wrong_simple`/`wrong_complex` > 0 (si se emiten);
- truncamiento > 20 % del periodo (riesgo §4, B\*=3000 sin holgura);
- **o, a criterio del usuario, en cualquier momento, sin justificación** → §4 rollback.

## 6. Criterio de fin de periodo (propuesta §5, en vigor)

**14 días naturales o 20 tareas de uso real, lo que ocurra antes.** A vencimiento:
informe de uso (bitácora + incidentes + kill switches) + decisión explícita del usuario:
**(a)** extender (acotado, re-autorizado), **(b)** formalizar activación (nueva fase de
validación, no amparada por esta autorización), o **(c)** cerrar y revertir a baseline.

## 7. Verificación de la aplicación efectiva de los controles deterministas

| Control | Mecanismo | Verificación |
|---|---|---|
| Autorización OpenCode (permisos) | `opencode.json` proyecto + global (allow list congelada) | sha256 pre/post idénticos (S0/S3); la activación **no añade regla alguna** |
| 0 tool-calls en uso experimental | Track A: `/api/generate` (transporte sin tools) | S5; criterio U por llamada |
| Presupuesto por llamada | `num_predict=3000` (B*) | S5 (`tokens_le_3000` por llamada) |
| Truncamiento | `done_reason`/`truncated` por llamada | S5 (flag + bitácora) |
| Kill switch | banderas §5 → rollback §4 | S4 (mecanismo) + bitácora (disparos) |
| Núcleo inmutable | sha256 del núcleo en cada línea de bitácora | S5 (`core_sha256`) |

## 8. Evidencia y archivos

- Registro/autorización: **este documento**.
- Agente registrado: `.opencode/agents/master-orchestrator-v2.2.md` (sha256
  `7a022c46fa474bd7241774831f35af79961376b126eb5fb67d885d6deda5f788`).
- Harness + evidencias: `evaluation_engine/experiments/2026-12-21-activation-v2.2/`
  (`run_activation_tests.sh`, `test_track_a.py`, `activation_log.jsonl`,
  `activation_verdict.json`, `evidence/`).
- Snapshot de config: `/tmp/opencode/activation-44/snapshot/sha_before.txt`.
- ROADMAP: §4.4 marcada CERRADA + activación en curso; §4.5 EN CURSO (diseño);
  §4.6 PENDIENTE (diferida).
