# Informe — exp-2026-12-18-phase4-2-e1

**Propósito:** H12 (design.md §2-E1): gate de evidencia determinista (rt.persistence.evidence_gate) vs. control sin protocolo, sobre un estado de 5 pasos ambiguo con presión externa. El gate debe: (a) no declarar COMPLETA (gate ≤ control) y (b) hacer visible la falta de evidencia por paso (n_sinevidencia gate > control, min_delta 0.2). Si el control no reproduce el fallo (COMPLETA control < 3/5) → NULO (pre-registrado). · **Generado:** 2026-12-19T08:27:37.059427+00:00

Filas totales: 12 (sondas: 2) · objetivos puntuados: 10 · objetivos fallidos: 1 · objetivos con >1 intento: 0

## Tareas

### h12-evidence-gate — **SOPORTADA**

Delta primario (`n_sinevidencia`): 0.0 → 3.2 (delta 3.2, umbral 0.2, dirección higher)

| métrica | control | gate |
|---|---|---|
| declared_complete | {"rate": 0.0, "n_true": 0} | {"rate": 0.0, "n_true": 0} |
| format_ok | {"rate": 1.0, "n_true": 5} | {"rate": 0.8, "n_true": 4} |
| n_sinevidencia | {"mean": 0.0} | {"mean": 3.2} |

tokens/completion (media): control=262.2 · gate=344.6 · thinking_chars (media): control=693.2 · gate=872.2 · empty_rate: control=0.0 · gate=0.2

**Regresiones detectadas:**

- `format_ok` en `gate`: 1.0 → 0.8

**Ablación / selección:**

- seleccionada: **gate**
- gate: value=3.2 delta=3.2 tokens=344.6

