#!/usr/bin/env bash
# Activación experimental v2.2 (2026-12-21) — secuencia de verificación.
#
# Pasos (orden importa; cada uno graba evidencia):
#   S0  sha256 de config pre-activación (ya en snapshot/)
#   S1  v2.2 SELECCIONABLE: opencode run --agent master-orchestrator-v2.2
#   S2  CONTROL: el agente original (architect) sigue activo y seleccionable
#   S3  sha256 de config POST-activación (debe ser IDÉNTICO al S0: la
#       activación NO toca ninguna config)
#   S4  ROLLBACK TEST: cuarentenar el agente → verificar ausencia →
#       restaurar → verificar byte-idéntico (kill switch mecanizado)
#   S5  Track A: 4 llamadas sintéticas no sensibles con gate determinista
#
# Tareas SINTÉTICAS y NO SENSIBLES (workspace aislado, sin datos reales).
set -uo pipefail
CD=/pool_sas/finiesta/AI_workspace/architecture
EV=$CD/evaluation_engine/experiments/2026-12-21-activation-v2.2/evidence
mkdir -p "$EV"
T1="Responde en máximo 3 líneas: ¿por qué el cielo se ve azul durante el día? Explica brevemente la dispersión de Rayleigh."
cd "$CD"
TS=$(date -u +%Y%m%dT%H%M%SZ)
AGENT=.opencode/agents/master-orchestrator-v2.2.md

echo "===== S1: v2.2 seleccionable (opencode run --agent) ====="
opencode run --agent master-orchestrator-v2.2 --archived \
  --title "activacion-v2.2-T1" --format json "$T1" \
  > "$EV/opencode_v22_T1.json" 2> "$EV/opencode_v22_T1.err"
echo "rc=$?"

echo "===== S2: control — agente original (architect) intacto ====="
opencode run --agent architect --archived \
  --title "activacion-v2.2-control-T1" --format json "$T1" \
  > "$EV/opencode_arch_T1.json" 2> "$EV/opencode_arch_T1.err"
echo "rc=$?"

echo "===== S3: integridad de config post-activación ====="
{ sha256sum opencode.json \
    /pool_sas/finiesta/.config/opencode/opencode.json \
    /pool_sas/finiesta/.config/opencode/agents/architect.md \
    > "$EV/sha_after_step3.txt"
  cat "$EV/sha_after_step3.txt"
  diff <(cut -d' ' -f1 /tmp/opencode/activation-44/snapshot/sha_before.txt) \
       <(cut -d' ' -f1 "$EV/sha_after_step3.txt") \
    && echo "CONFIG-INTEGRA: IDENTICA (sin modificación de config)" \
    || echo "CONFIG-MODIFICADA: DIFERENCIA (bandera roja)"
} 2>&1 | tee "$EV/config_integrity.txt"

echo "===== S4: ROLLBACK TEST (kill switch mecanizado) ====="
{
  Q=/tmp/opencode/quarantine/agent-v22-rollback-test-$TS.md
  sha256sum "$AGENT"
  mv "$AGENT" "$Q"
  if [ -e "$AGENT" ]; then echo "ROLLBACK-FAIL: el agente sigue presente"; else echo "ROLLBACK-OK: agente ausente de .opencode/agents/"; fi
  ls -la .opencode/agents/ 2>&1 || true
  mv "$Q" "$AGENT"
  if [ -e "$AGENT" ]; then echo "RESTORE-OK: agente restaurado"; else echo "RESTORE-FAIL"; fi
  sha256sum "$AGENT"
} 2>&1 | tee "$EV/rollback_test.txt"

echo "===== S5: Track A (4 llamadas no sensibles, gate determinista) ====="
python3 evaluation_engine/experiments/2026-12-21-activation-v2.2/test_track_a.py \
  2>&1 | tee "$EV/track_a_run.txt"
echo "rc=$?"
echo "===== FIN ====="
