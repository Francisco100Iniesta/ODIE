# Roadmap dinámico — Master Orchestrator v1

**Cuándo cargar este documento:** para objetivos complejos multi-bloque o
cuando se reanuda un trabajo pendiente. No cargarlo para tareas de un solo
paso.

**Base:** H11 (goal + success-criteria, openagent) — pendiente de test
directo (reservada a 4.4 por 4.3.3 §7.6); C7 (estado en disco = fuente de
verdad); H10 (ledger = ROADMAP); régimen §4 de 4.2 (techo: se declara, no
se parchea); 4.2 §9 (auto-recovery con evidencia persistente).

## 1. Estructura mínima de un roadmap

```
OBJETIVO:        1 línea, verificable (no una intención)
CRITERIOS:       2–4 criterios de aceptación medibles (artefacto + umbral)
BLOQUES:         ≤3, cada uno con:
                  - objetivo del bloque (1 línea)
                  - dependencia (de qué bloque/artefacto depende)
                  - entregables (archivos/artefactos concretos)
                  - aceptación (qué demuestra que el bloque está hecho)
                  - presupuesto (iteraciones/tiempo/llamadas, ver budgets.md)
ESTADO:          por bloque: PENDIENTE / EN CURSO / COMPLETADO (con fecha)
```

- El roadmap vive **en disco** (ROADMAP.md del ámbito + checkpoints por
  bloque). El disco es la fuente de verdad (C7); la memoria de conversación
  es una caché, no el estado.
- **Success-criteria vinculantes (H11):** si un criterio no se cumple, el
  bloque no está COMPLETADO — se declara y se detiene; no se suaviza el
  criterio a posteriori (regla pre-registro de 4.3).

## 2. Reglas anti-sobreplanificación

- ≤3 bloques por objetivo; si el objetivo exige más, **dividir el
  objetivo**, no alargar el plan (routing.md §2, budgets.md §5).
- Un bloque se inicia solo si su dependencia está COMPLETADA con evidencia
  en disco (gate H12: "hecho" = artefacto + estado, `rt.persistence.evidence_gate`).
- Detener al completar el bloque actual; el siguiente bloque exige la
  decisión explícita (aprobación humana si toca configuración/activación).
- No encadenar bloques "por si acaso": trabajo no solicitado = sobre-
  planificación, se omite.

## 3. Reanudación y recuperación (C7/H13)

- Al reanudar: (a) leer el último checkpoint, (b) verificar su
  integridad (sha256 de `raw.jsonl`/artefactos, `progress.json`),
  (c) retomar **exactamente** el objetivo pendiente — sin repetir pasos
  que ya tienen evidencia en disco (4.2 §9; 4.3.2 T7).
- Si el estado no es verificable → reconstruir desde artefactos
  (`rt.persistence.reconstruction_brief`; artefacto OK en 4.2 E2,
  eficacia NULO: usarlo, no como mejora).
- Todo corte/transición deja checkpoint legible por una sesión nueva
  (misión: fases acotadas reanudables).

## 4. Veredictos y honestidad

- Los veredictos se declaran **tal como emite el motor** (EE); el análisis
  de evidencia va aparte, como hallazgo, no como redefinición (regla 4.3).
- Resultados nulos se reportan como nulos; no se presentan como mejoras
  demostradas (4.2 §4; 4.3.3 §5; instrucción de autorización 4.4).
- Toda decisión relevante queda registrada con su justificación (decision
  log en DESIGN.md del candidato / checkpoints), para auditoría.

## 5. Revisión independiente (capacidad 10)

- Entregables críticos (seguridad, decisiones de activación, informes de
  fase) → revisión por el agente `reviewer` (baseline) o por un
  subagente independiente, antes del cierre del bloque.
- El revisor no es el autor del artefacto (evita auto-aprobación); sus
  observaciones se registran, se adoptan o se rechazan con justificación.
- La validación experimental de candidatos sigue el ciclo del EE 4.1
  (baseline-first, pre-registro, scoring determinista); el Orchestrator
  **coordina**, no sustituye, ese ciclo.
