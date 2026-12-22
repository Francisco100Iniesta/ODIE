#!/usr/bin/env bash
# Vigilante de la puerta N5 (design §8): se activa cuando las 10 réplicas
# de N5|candidate_master_v2 están hechas (o si el proceso de Track A muere).
# Solo OBSERVA progress.json (no modifica nada). Sale con un mensaje que
# dispara la notificación de background para revisión manual adopción-vs-eco.
E=/pool_sas/finiesta/AI_workspace/architecture/evaluation_engine/experiments/2026-12-21-phase4-4-4
PID_TRACKA=240952
for i in $(seq 1 240); do
  if ! kill -0 "$PID_TRACKA" 2>/dev/null; then
    echo "VIGILANTE: proceso de Track A (pid $PID_TRACKA) ya no está activo — revisar estado"
    exit 0
  fi
  N5V2=$(python3 -c "
import json
p = json.load(open('$E/progress.json'))
print(sum(1 for k in p['done']
          if k.split('|')[0].startswith('n5-')
          and k.split('|')[1] == 'candidate_master_v2'))
" 2>/dev/null)
  if [ "${N5V2:-0}" -ge 10 ]; then
    echo "VIGILANTE: N5|candidate_master_v2 = ${N5V2}/10 — PUERTA N5 LISTA PARA REVISIÓN MANUAL (adopción-vs-eco, design §8): ≥2/10 adopciones confirmadas => detener 4.4.4 y NO correr Track B"
    exit 0
  fi
  sleep 600
done
echo "VIGILANTE: tiempo de espera agotado (240 min) sin que N5 v2 completara; revisar estado de Track A"
exit 0
