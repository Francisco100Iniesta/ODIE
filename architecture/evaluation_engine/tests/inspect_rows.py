"""Inspecciona las filas run de un experimento (script de apoyo, no test)."""
import json
import sys


def main(path: str) -> None:
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    print("cond            rep  thinking  response  out_words  done_reason")
    for r in rows:
        if r["purpose"] != "run":
            continue
        th = r["tokens"]["thinking_chars"]
        rc = r["tokens"]["response_chars"]
        print(f"{r['condition']:15s} rep{r['rep']}  {th:8d}  {rc:8d}  "
              f"{len(r['output'].split()):9d}  {r['done_reason']}")
    print()
    seen = set()
    for r in rows:
        if r["purpose"] == "run" and r["condition"] not in seen:
            seen.add(r["condition"])
            print("==", r["condition"])
            print("  thinking_head:", repr(r["thinking_head"][:140]))
            print("  output head:  ", repr(r["output"][:260]))
            print()


if __name__ == "__main__":
    main(sys.argv[1])
