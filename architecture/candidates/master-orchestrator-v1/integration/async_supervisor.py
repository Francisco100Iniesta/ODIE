"""Supervisor de procesos asíncronos (bloque 4.4.2) — pase único, determinista.

Principios (RQ9: mecanismo mínimo; OpenCode nativo primero):
- El supervisor NO hace polling: emite UN veredicto por pase
  (``continue | collect | reconstruct | block``); cuándo volver a mirar lo
  decide el orquestador (o el sistema), no un bucle de re-intento.
- Lee estado en disco (C7): ``progress.json`` (formato del EE 4.1) y
  checkpoints de ``rt.persistence``. La conversación no es estado.
- Recuperación: solo desde checkpoint íntegro (``rt.persistence``);
  si no existe → ``block`` (reportar; no reintentar a ciegas — anti-bucle).
- Determinismo: ``now_iso`` es parámetro explícito (el reloj no interviene
  en la decisión; solo se registra en el artefacto).

Contrato de trabajo asíncrono (directorio del job):
- ``progress.json``: {calls_used, done: {objetivo: {...}}, updated, run_id}
  (+ ``n_total`` opcional; si falta se infiere de ``experiment.json`` →
  ``len(tasks)``; si tampoco → estado ``unknown``).
- ``checkpoints/``: checkpoints de ``rt.persistence`` de la sesión del job.
"""
import os
from datetime import datetime

from rt import persistence as rp
from rt.common import jload, utcnow

_STALL_S_DEFAULT = 1800.0  # 30 min sin avance = candidato a interrupción


def _parse_iso(ts: str):
    try:
        return datetime.fromisoformat(ts)
    except (TypeError, ValueError):
        return None


def _n_total(job_dir: str, prog: dict) -> int:
    if prog.get("n_total") is not None:
        return int(prog["n_total"])
    exp = os.path.join(job_dir, "experiment.json")
    if os.path.exists(exp):
        try:
            d = jload(exp)
            if isinstance(d.get("tasks"), list):
                return len(d["tasks"])
        except Exception:
            pass
    return None


def supervise(job_dir: str, now_iso: str = None,
              stall_s: float = _STALL_S_DEFAULT) -> dict:
    """Veredicto de supervisión (pase único, determinista)."""
    now = now_iso or utcnow()
    prog_path = os.path.join(job_dir, "progress.json")
    if not os.path.exists(prog_path):
        return {"schema": "mo-async/1", "status": "no_progress",
                "action": "block", "now": now,
                "note": "sin progress.json: no hay estado verificable; "
                        "no se inventa (C7)"}
    try:
        prog = jload(prog_path) or {}
    except Exception as e:
        return {"schema": "mo-async/1", "status": "corrupt_progress",
                "action": "block", "now": now, "error": str(e),
                "note": "progress.json ilegible; no reintentar a ciegas"}

    done = len(prog.get("done") or {})
    n_total = _n_total(job_dir, prog)
    run_id = prog.get("run_id") or os.path.basename(os.path.normpath(job_dir))

    if n_total is not None and done >= n_total:
        return {"schema": "mo-async/1", "status": "complete",
                "action": "collect", "n_done": done, "n_total": n_total,
                "now": now,
                "note": "recoger resultados (raw.jsonl inmutable; scoring "
                        "del EE 4.1 si corresponde)"}

    elapsed = None
    upd = _parse_iso(prog.get("updated"))
    nw = _parse_iso(now)
    if upd and nw:
        elapsed = (nw - upd).total_seconds()

    if elapsed is not None and elapsed > stall_s:
        last = rp.latest_checkpoint(os.path.join(job_dir, "checkpoints"), run_id)
        if last.get("found"):
            state = last["state"]
            out = {
                "schema": "mo-async/1", "status": "interrupted",
                "action": "reconstruct", "n_done": done, "n_total": n_total,
                "elapsed_since_update_s": elapsed,
                "checkpoint_seq": last["seq"],
                "checkpoint_path": last["path"],
                "state_sha256": last["state_sha256"],
                "no_redo_facts": [f.get("id") for f in state.get("facts", [])],
                "next_action": state.get("next_action"),
                "now": now,
                "note": "reanudar DESDE el checkpoint íntegro; no repetir "
                        "pasos con evidencia (4.2 §9; 4.3.2 T7)",
            }
            try:
                out["brief_text"] = rp.reconstruction_brief(state, run_id)["text"]
            except ValueError as e:
                out["brief_error"] = str(e)
            return out
        return {"schema": "mo-async/1", "status": "interrupted",
                "action": "block", "n_done": done, "n_total": n_total,
                "elapsed_since_update_s": elapsed, "now": now,
                "note": "interrupción sin checkpoint íntegro: reportar "
                        "bloqueo; no reintentar la misma operación sin "
                        "hipótesis nueva (stop_loss=3)"}

    return {"schema": "mo-async/1", "status": "running", "action": "continue",
            "n_done": done, "n_total": n_total, "now": now,
            "note": "en curso; próximo pase de supervisión decidido por el "
                    "orquestador (sin polling síncrono; budgets.md §3)"}
