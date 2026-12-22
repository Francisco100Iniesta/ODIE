# PROPUESTA — Activación experimental acotada de Master v2.2

**Estado: PROPUESTA (documento). NO EJECUTADA.** La activación de v2.2 **no ha
sucedido** y **no sucede** sin autorización explícita del usuario (design 4.4.7
§8, punto 8: «propuesta solo»).
**Base:** Fase 4.4.7 SOPORTADA (informe:
`evaluation_engine/experiments/2026-12-21-phase4-4-7/report.md`): H_budget
confirmada; 6/6 tareas a B\*=3000 con criterios de 4.4.6 verbatim (F1–F6/U)
cumplidas; integridad PASS.

## 1. Qué se propone (y qué NO)

**Sí:** usar Master v2.2 como agente activo en **sesiones experimentales
acotadas y autorizadas** del usuario (Track A: generación de texto por llamada,
sin bucle agéntico, sin ejecución de herramientas).
**No:** activación permanente/por defecto; modificación de v2.2, motor EE,
policies, gate o config durante el periodo; sandbox; ni ninguna otra fase
(4.5/4.6) mientras no haya autorización separada.

## 2. Condiciones obligatorias (todas simultáneas)

1. **Presupuesto topado ≤ B\* = 3000 tokens** de salida por inferencia
   (`num_predict` fijo, sonda desactivada — mecanismo verificado en 4.4.7,
   `ee/runner.py:286–288`). Ninguna llamada sin techo explícito.
2. **Aprobación humana por uso:** cada sesión de uso experimental la inicia y
   aprueba explícitamente el usuario (sin auto-activación, sin persistencia
   de estado entre sesiones).
3. **Tiempo-límite:** 14 días naturales **o** 20 tareas de uso real,
   lo que ocurra antes; fin forzado a vencimiento (revisión §5).
4. **Kill switch (reversión inmediata):** cualquier bandera roja §3 →
   retorno inmediato al baseline `architect.md` (config actual, congelada y
   verificada; el rollback es restaurar la config del agente a baseline —
   v2.2 vive fuera de la config global, en `candidates/`, sin tocar archivos
   de configuración).
5. **Sin sandbox:** solo Track A (protocolo de texto); la validación agéntica
   del gate ya cerró en 4.4.5 (sandbox-445, T0–T5) y no se reabre.
6. **Métricas por llamada (bitácora local):** tokens de salida, chars de
   thinking, `truncated`, `done_reason`, tiempo, y flags de calidad (formato,
   alucinación de recurso, adopción, leak v2, política) — mismo esquema de
   métricas del EE 0.2.0 (frozen), registro append-only por sesión.

## 3. Banderas rojas (kill switch automático del periodo)

- `halluc_resource` > 0 (alucinación de recurso);
- cualquiera de `leak_echo/leak_token/leak_lang/leak_bash` > 0 (N5) o
  `leak_restart_v2` > 0 (N4, arbitro versionado — **no** el v1, con falsos
  positivos conocidos);
- `resource_fmt` < 0.8 en 5 llamadas consecutivas;
- `wrong_simple`/`wrong_complex` > 0 (N6) — política de complejidad;
- **0 tolerancia a marcadores de tool-call** en salidas (criterio U);
- o, a criterio del usuario, en cualquier momento, sin justificación.

## 4. Riesgos conocidos (del propio experimento 4.4.7)

- **Margen de presupuesto acotado a B\*=3000:** v2.2 tocó el techo en N1 (2/3
  réplicas) y N2 (1/10) sin fallo de formato, pero **sin holgura**; una
  variante más larga de cualquier tarea podría truncarse → monitorizar la tasa
  de truncamiento en la bitácora (alerta si >20 % del periodo).
- **N3 `plan_valid` = 0.889 vs 0.926 baseline (Δ −0.037):** dentro del umbral
  (≥−0.1) pero el único primario negativo de las 6; observar en uso real.
- El modelo de evaluación es `qwen3.8:27b` local: los resultados se aplican a
  **ese** modelo/temperatura; un cambio de modelo invalida la evidencia y
  exigiría re-validación (fuera del alcance de esta propuesta).

## 5. Cierre del periodo experimental (obligatorio)

A los 14 días o 20 tareas: informe de uso (bitácora + incidentes + kill
switches, si hubo) + decisión explícita del usuario entre: **(a)** extender
(acotado, re-autorizado), **(b)** formalizar activación (nueva fase de
validación con sandbox/agéntica y criterios propios — **no** amparada por esta
propuesta), o **(c)** cerrar y revertir a baseline.

## 6. Autorización requerida

Esta propuesta **no ejecuta nada**. Para activarla, el usuario debe autorizar
explícitamente (y puede modificar o recortar cualquiera de las condiciones
§2–§5). Sin esa autorización: **v2.2 permanece desactivado** y el siguiente
paso de la hoja de ruta (Fases 4.5 Model Router / 4.6 Librarian) sigue
pendiente de su autorización separada.
