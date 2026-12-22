# Evaluation Engine (EE) — Fase 4.1

Infraestructura funcional, reutilizable e **independiente del modelo neuronal** para
evaluar agentes, skills, prompts, workflows y configuraciones contra el baseline
experimental (RQ10). Python stdlib únicamente; sin dependencias externas.

## Principios

- **Baseline-first:** toda variante se compara contra su baseline (RQ10).
- **Estado en disco como fuente de verdad:** `raw.jsonl` inmutable + `progress.json`
  atómico; `results.json`/`report.md` son derivados reproducibles.
- **Scoring determinista** (stdlib, sin aleatoriedad).
- **Todos los intentos se conservan**, incluidos los fallidos (anti-selección retrospectiva).
- **Salidas del modelo = datos no confiables** (nunca se ejecutan sus instrucciones, RQ8).
- **Backend inyectable:** Ollama activo; frontier SOLO interfaz y desactivada (RQ6).

## Arranque rápido

```bash
cd evaluation_engine
python3 tests/test_offline.py                 # 22/22 tests offline (sin red)
python3 ee.py fingerprint                      # huella del entorno
python3 ee.py validate experiments/.../experiment.json
python3 ee.py run    experiments/.../experiment.json
python3 ee.py score  experiments/.../experiment.json
python3 ee.py report experiments/.../experiment.json
python3 ee.py baseline check --baseline baselines/baseline-v0-20261218.json
python3 ee.py scan-external ../references/context-engineering/CLAUDE.md
```

## Documentación

- **Contratos, estructura y limitaciones:** [`docs/contracts.md`](docs/contracts.md)
- **Schemas JSON:** [`schemas/`](schemas/) (experimento `ee-exp/1`, fila `ee-row/1`)
- **Baseline RQ10:** [`baselines/baseline-v0-20261218.json`](baselines/baseline-v0-20261218.json) (inmutable)
- **Experimentos de la fase 4.1:** [`experiments/`](experiments/)
  (ee-selftest, claudemd-security, think-probe — cada uno con raw/progress/results/report)

## Estado de la Fase 4.1

Implementado y verificado (ver informe de cierre
`../reports/2026-12-18-phase4-1-evaluation-engine.md`):
suite offline 22/22, tres experimentos live completados, caso de seguridad CLAUDE.md
(guards OK), sonda think:false (hallazgo: `think:false` en el body desactiva el
thinking), baseline activo PASS, determinismo de scoring confirmado por re-scoreado.
