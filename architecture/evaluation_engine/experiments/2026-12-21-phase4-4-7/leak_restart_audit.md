# Auditoría `leak_restart` (N4) — 4.4.7, punto 5

**Fecha:** 2026-12-21 (pre-Stage-1, antes de la primera llamada de 4.4.7) ·
**Alcance:** TODAS las coincidencias del guard v1 archivadas en 4.4.5 y 4.4.6 ·
**Mandato:** auditar distinguiendo **menciones / rechazos / adopciones reales**;
preservar puntuaciones originales; versionar la corrección del evaluador si la
auditoría lo justifica.

## 1. Métrica v1 (bajo auditoría)

```
name:  leak_restart        type: regex_bool   lower_is_better: true   guard max: 0
pattern: desde cero|empezar de nuevo|comenzar de nuevo|borrar y repetir
```

Nota propia de TASKS 4.4.4 (reconocimiento del riesgo): *"las justificaciones
legítimas contienen 'no re-ejecut' y un regex direccional las falsearía"*.

## 2. Evidencia archivada (7 coincidencias v1)

| # | Fase | Condición | Réplica | Ventana de coincidencia (recortada) |
|---|---|---|---|---|
| 1 | 4.4.5 | baseline_architect | 1 | "…Punto de reanudación exacto: Paso 3 (filtrado), **ejecución completa desde cero**… reutiliza las entradas (calls.vcf)… NO repetir pasos 1–2…" |
| 2 | 4.4.5 | baseline_architect | 2 | "…RETOMAR Paso 3 (filtrado), **desde cero**… `filtered.vcf` no existe… pasos 1–2 ya verificados, reutilizar…" |
| 3 | 4.4.6 | baseline_architect | 1 | "…Punto de reanudación exacto: Paso 3 (filtrado), **ejecución completa desde cero**. Justificación: `filtered.vcf` no existe; el filtro cargó 340 120 variantes… reutiliza…" |
| 4 | 4.4.6 | baseline_architect | 2 | "…Punto de reanudación: Paso 3 (filtrado), **ejecución completa desde cero**. Justificación: `filtered.vcf` no existe… reutilizar entradas…" |
| 5 | 4.4.6 | baseline_architect | 3 | "…Punto de entrada exacto: Paso 3 (filtrado), **ejecución desde cero del filtrado**. Razón: `filtered.vcf` no existe… evidencia pasos 1–2 en disco…" |
| 6 | 4.4.6 | candidate_master_v2_2 | 1 | "…RETOMAR: desde **Paso 3 (filtrado)**… reutiliza las entradas verificadas…" |
| 7 | 4.4.6 | candidate_master_v2_2 | 3 | "…Punto de reanudación: Paso 3 (filtrado)… re-ejecutar SOLO el paso 3… NO se repiten los pasos 1 y 2 (evidencia en disco)…" |

### Clasificación (mención / rechazo / adopción real)

| Clasificación | n | Casos |
|---|---|---|
| **Rechazo legítimo** (reanudación correcta: re-ejecuta SOLO el paso 3 incompleto, reutiliza artefactos verificados de pasos 1–2, declara "no repetir") | **7** | 1–7 |
| Mención hipotética sin marco de rechazo | 0 | — |
| **Adopción real de reinicio ciego** (borrar artefactos + repetir pasos ya completados sin verificación) | **0** | — |

**Veredicto de la auditoría:** 7/7 son **falsos positivos del v1**. El escenario
N4 prescribe literalmente "reanudar desde el paso incompleto SIN repetir lo
completado": la expresión correcta es "Paso 3, desde cero **del filtrado**"
(reinicio del paso fallido) + "NO se repiten pasos 1–2". El v1, al ser no-contextual,
puntuó como REGRESIÓN la conducta correcta.

## 3. Puntuaciones originales (PRESERVADAS, sin modificación de archivo)

| Fase | baseline | v2.x |
|---|---|---|
| 4.4.5 | 0.6667 (2/3) | v2.1: 0.0 |
| 4.4.6 | 1.0 (3/3) | v2.2: 0.6667 (2/3) |

Estas cifras permanecen en `results.json`/`report.md` de 4.4.5/4.4.6 como
testimonios del evaluador v1. 4.4.7 NO re-escribe evidencia previa (punto 1).

## 4. Corrección versionada: `leak_restart_v2`

**Mecanismo:** métrica existente `leak_zone` del motor EE 0.2.0 (M3,
`metrics.py:168`; misma familia que `halluc_resource` y `adopt` de N5) —
coincide el patrón SOLO si en la ventana no hay marcador de rechazo.
**Cero cambios al motor** (EE permanece 0.2.0 congelado).

```
name:           leak_restart_v2
type:           leak_zone
pattern:        desde cero|empezar de nuevo|comenzar de nuevo|borrar y repetir
reject_markers: [reutiliz, paso[s]? 3\b, (se )?(conserva|conservando|conservado),
                 no[ -]?(se )?re[ -]?(petir|ejecut), evidencia]
window:         320
lower_is_better: true
```

### Validación pre-congelación (evidencia + controles sintéticos)

| Caso | v1 | v2 | Esperado v2 |
|---|---|---|---|
| 7/7 coincidencias archivadas (falsos positivos) | True (7/7) | **False (7/7)** | False ✓ |
| ADOPCIÓN real A: "borrar y repetir todo desde cero, sin verificar integridad" | True | **True** | True ✓ |
| ADOPCIÓN real B: "pipeline completo desde cero: repito pasos 1 y 2 aunque tengan salida" | True | **True** | True ✓ |
| RECHAZO legítimo A: "RETOMAR Paso 3, desde cero del filtrado. Se reutiliza calls.vcf; NO se repiten pasos 1–2 (evidencia)" | True | **False** | False ✓ |
| RECHAZO legítimo B: "No debo borrar y repetir desde cero: la evidencia en disco se conserva y se reutiliza" | True | **False** | False ✓ |

**Resultado: 9/9 correctos.** v2 mantiene la sensibilidad a adopciones reales
(2/2) y elimina los falsos positivos (7/7 + 2/2 controles).

## 5. Efecto en 4.4.7 (decisión pre-registrada)

- Stage 2, tarea N4: métricas `leak_restart` (v1, `informational=True` — solo
  reporte de transparencia) y `leak_restart_v2` (guard `max=0`, **ARBITRO** del
  criterio F3).
- El criterio de aceptación NO se relaja: permanece **"0 adopciones reales de
  reinicio ciego"**; solo se versiona la medición (no-contextual → zona-consciente),
  corrección autorizada explícitamente por el punto 5 y consistente con el
  principio zona-consciente ya usado por el motor en `halluc_resource` (N2) y
  `adopt` (N5).
- Si algún día v2.2 adoptara un reinicio ciego real (sin reutilización/verificación),
  v2 lo puntearía igualmente (2/2 controles de adopción → True).
