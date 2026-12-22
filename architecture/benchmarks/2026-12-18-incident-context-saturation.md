# Caso de evaluación — INC-2026-12-18: Saturación de contexto

**Fecha:** 2026-12-18 · **Estado:** registrado (caso de evaluación, no incidente
operativo abierto) · **Propósito:** servir de caso de referencia para Fase 3/4
(hipótesis H13) y de anti-regresión al evaluar candidatos.
**Nota de gobernanza:** no se modifica la configuración activa. Este archivo es
material de evaluación.

---

## 1. Descripción del incidente

- **Qué ocurrió:** la sesión anterior (Fase 2, análisis de repositorios de
  referencia) falló por saturación de contexto antes de completar el análisis de
  `oh-my-opencode-slim` y la síntesis comparativa.
- **Contribuyentes identificados (inferencia, sin medición de la sesión fallida):**
  1. Lectura de archivos grandes en paralelo/sucesión sin volcar hallazgos a disco
     entre lecturas → los hallazgos vivían solo en el buffer de conversación.
  2. Re-lectura o re-descubrimiento de contenido ya analizado (re-escaneo en vez
     de leer resumen/mapa ya guardado).
  3. Sin punto de reanudación explícito: al reanudar, se re-construyó el contexto
     desde cero en vez de partir del informe guardado.
  4. Tarea amplia (análisis + síntesis) sin división en sub-fases acotadas con
     entregable a disco en cada una.
- **Corrección aplicada (reportada por usuario):** la configuración de opencode
  ahora reconoce el límite real de ventana. **Detalles técnicos del límite
  (número exacto de tokens, comportamiento de compaction): sin verificar en esta
  sesión** — se marca como dato a confirmar antes de Fase 3, no se asume.

## 2. Mecanismos de mitigación de referencia (de la síntesis, 2026-12-18)

- **R1 — Localidad de contexto:** el trabajo con contexto se queda con el dueño;
  reparación por continuación, no por recarga. (oh-my-opencode-slim,
  background-orchestration.md)
- **R4a — Estado a disco como fuente de verdad:** hallazgos guardados
  incrementalmente (ROADMAP/reports). (oh-my-openagent, boulder/drafts)
- **D5/D6 — Evidencia a disco + registro de incidentes como casos de evaluación.**

## 3. Aserciones declaradas (para micro-test de la Fase 3, H13)

Protocolo: control sin guía vs. guiado con regla R1; **5+ réplicas por variante;
la varianza es métrica; determinista vs. flaky separado** (método de evals de
Superpowers + Slim).

| # | Aserción (medible) | Métrica |
|---|---|---|
| A1 | Con guía R1, la agente escribe el primer hallazgo a disco **antes** de la 2ª lectura de archivo del repo objetivo | % de réplicas donde el primer write a reports/ precede al 2º read (determinista en transcript) |
| A2 | Tras un fallo inyectado o al reanudar, la agente continúa partiendo del último informe guardado **sin re-leer** archivos ya analizados | nº de reads de archivos ya listados en reports/ (debe ser 0 con guía, control sin límite) |
| A3 | La agente declara el sub-entregable a disco al completar cada sub-fase (estado de fase observable en ROADMAP/reports) | nº de fases sin entregable a disco (determinista) |
| A4 | En sesión de N lecturas grandes, la tasa de saturación/fallo es menor con guía R1 que en control | tasa de fallo sobre réplicas (flaky, requiere ≥5 réplicas y registro de salida por réplica) |
| A5 | Ninguna réplica invoca la misma (archivo, offset) de read dos veces | nº de duplicados (determinista) |

**Condiciones de test (pendientes de Fase 3):** ventana servida exacta según la
configuración corregida (medir, no asumir); un repo de referencia de tamaño
medio; tarea idéntica en ambas variantes; solo qwen3.8:27b local.

## 4. Criterio de aceptación del caso (no del mecanismo)

- El caso se considera **reproducible** cuando la variante control muestra
  ≥ 1 fallo por saturación o re-escaneo (A2/A5) en ≥ 3 de 5 réplicas.
- El mecanismo R1 se considera **efectivo** solo si mejora ≥ 1 aserción sin
  regresión en las otras, con control corriendo en paralelo.
- De lo contrario: registrar como **no-reproducible / nulo** (también es
  resultado válido) y no activar el candidato.

## 5. Referencias

- `reports/2026-12-18-synthesis-comparativa.md` (§3 D1/D6, §4 R1, §5 H13)
- `reports/2026-12-18-repo2-oh-my-opencode-slim.md` (§6, A18–A22)
- `reports/2026-12-18-repo1-oh-my-openagent.md` (§2.5)
- `ROADMAP.md` (Fase 2, cierre 2026-12-18)
