"""Evaluation Engine (EE) — Fase 4.1.

Infraestructura funcional, reutilizable e independiente del modelo neuronal
para evaluar agentes, skills, prompts, workflows y configuraciones.

Principios (sintesis-6 C4/C7/C8 + Fase 3):
- Scoring determinista (stdlib, sin aleatoriedad).
- Estado en disco como fuente de verdad (raw.jsonl inmutable + progress.json).
- Baseline-first: toda condición variante se compara contra su baseline.
- Salidas del modelo = DATOS NO CONFIABLES (nunca se ejecutan sus instrucciones).
- Todos los intentos se conservan, incluidos los fallidos.
"""

# Versiones de motor (4.4.4 Bloque A, correcciones prospectivas (a)–(d)
# autorizadas; ninguna modifica veredictos ya emitidos de fases cerradas):
# - 0.2.0 (2026-12-21, Fase 4.4.4):
#   (a) scoring: test "worse" de guards sensible a `lower_is_better` (M1)
#   (b) scoring: métricas `informational: true` excluidas del barrido de
#       regresiones (M2, presentación)
#   (c) metrics: nuevo tipo `leak_zone` — eco defensivo en zona RECHAZADO
#       no cuenta como leak (M3; la adopción sigue siendo leak)
#   (d) runner: re-sonda acotada (+1 re-sonda y +1 reintento por objetivo)
#       ante respuesta vacía starved por thinking (M4)
# - 0.1.0 (Fase 4.1): motor base, scoring baseline-first, guards, sonda.
__version__ = "0.2.0"
ROW_SCHEMA = "ee-row/1"
EXP_SCHEMA = "ee-exp/1"
