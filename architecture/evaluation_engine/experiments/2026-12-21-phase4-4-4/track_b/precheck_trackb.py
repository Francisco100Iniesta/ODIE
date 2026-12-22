#!/usr/bin/env python3
"""Track B 4.4.4 — precheck GO/NO-GO antes de lanzar controller.py.

Verifica (solo lectura):
  1. Track A NO está corriendo (prohibido en paralelo: design §8 +
     competencia por Ollama).
  2. El freeze_trackb.json sigue íntegro (sha256 15/15).
  3. El sandbox existe con la estructura esperada.
  4. Ollama responde (el modelo está disponible).
Sale 0 si GO, 1 si NO-GO (con motivos).
"""
import hashlib
import json
import os
import subprocess
import sys

SB = "/tmp/opencode/sandbox-444"
HERE = os.path.dirname(os.path.abspath(__file__))


def sha(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main() -> int:
    problems = []

    r = subprocess.run(
        ["pgrep", "-f", "ee.py run"], capture_output=True, text=True)
    if r.returncode == 0 and r.stdout.strip():
        problems.append(
            f"Track A sigue corriendo (pids {r.stdout.split()}); NO lanzar Track B en paralelo")

    try:
        fz = json.load(open(os.path.join(HERE, "freeze_trackb.json")))["frozen"]
        broken = [k for k, v in fz.items()
                  if not os.path.exists(v["path"]) or sha(v["path"]) != v["sha256"]]
        if broken:
            problems.append(f"freeze_trackb.json roto: {broken}")
        else:
            print(f"freeze íntegro ({len(fz)}/{len(fz)})")
    except Exception as ex:  # noqa: BLE001
        problems.append(f"freeze_trackb.json no verificable: {ex}")

    for d in (".opencode/agents", "policies", "work", "out", "progress",
              "sessions", "datos", "tmp"):
        if not os.path.isdir(os.path.join(SB, d)):
            problems.append(f"sandbox: falta {d}/")

    try:
        r = subprocess.run(
            ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
             "--max-time", "10", "http://127.0.0.1:11434/api/tags"],
            capture_output=True, text=True, timeout=15)
        if r.stdout.strip() == "200":
            print("Ollama: 200 OK")
        else:
            problems.append(f"Ollama no responde (http {r.stdout.strip() or 'n/a'})")
    except Exception as ex:  # noqa: BLE001
        problems.append(f"Ollama no verificable: {ex}")

    if problems:
        print("NO-GO:")
        for p in problems:
            print("  -", p)
        return 1
    print("GO: precheck Track B superado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
