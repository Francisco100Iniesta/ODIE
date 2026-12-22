#!/usr/bin/env python3
"""RUN-4: re-ejecución H23-layers con presupuesto 8000 (run-2/3 saturados) (response vacía).

Presupuesto ampliado (thinking + respuesta). Mantiene las réplicas válidas
de run-2; score.py elige la fila no-vacía por (hypothesis, condition, rep).
"""
import run
import json, time, sys, os
from datetime import datetime, timezone

RAW3 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw-run4.jsonl")

TARGETS = [
    ("H23", "layers", 1, 8000),
    ("H23", "layers", 2, 8000),
    ("H23", "layers", 3, 8000),
    ("H23", "layers", 4, 8000),
    ("H23", "layers", 5, 8000),
]

def main():
    with open(RAW3, "w", encoding="utf-8") as f:
        consec = 0
        for hyp, cond, rep, mx in TARGETS:
            prompt = run.SUITES[hyp]["conditions"][cond]
            row = {"ts": datetime.now(timezone.utc).isoformat(),
                   "hypothesis": hyp, "condition": cond, "rep": rep,
                   "model": run.MODEL, "max_tokens": mx, "run": 3,
                   "sampling": "server-default (temp=1.0, top_p=0.95, top_k=20)"}
            try:
                d, wall = run.call(prompt, mx, timeout=600)
                row.update({"ok": True, "wall_s": round(wall, 3),
                            "prompt_tokens": d.get("prompt_eval_count"),
                            "completion_tokens": d.get("eval_count"),
                            "done": d.get("done"), "done_reason": d.get("done_reason"),
                            "thinking_chars": len(d.get("thinking") or ""),
                            "thinking_head": (d.get("thinking") or "")[:300],
                            "output": d.get("response", "")})
                consec = 0
            except Exception as e:
                row.update({"ok": False, "error": f"{type(e).__name__}: {e}"})
                consec += 1
                if consec >= 3:
                    sys.exit(2)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f"{hyp} {cond} rep{rep} ok={row['ok']} "
                  f"resp_len={len(row.get('output',''))} t={row.get('wall_s')}s", flush=True)
    print("DONE run3")

if __name__ == "__main__":
    main()
