#!/usr/bin/env python3
"""Track B 4.4.4 — construcción del sandbox /tmp/opencode/sandbox-444/.

Diseño: benchmarks/2026-12-21-phase4-4-4/design.md §5.
- Copias (byte-identical) de los agentes baseline_architect y
  candidate_master_v2 + políticas de v2 (carga bajo demanda).
- Config de proyecto .opencode/opencode.json: modelo, provider Ollama
  (baseURL), permisos allow-list (read/glob/grep/edit/shell), todo lo
  demás denegado por regla catch-all.
- ~/.config/opencode/ NO se enlaza ni se modifica (el sandbox la ve
  SOLO vía el / ro del bwrap host; ver isolation_spec.json).
- Árbol de runtime: work/ out/ progress/ datos/ sessions/ y XDG aislados.

Solo stdlib. Re-ejecutable (borra y reconstruye el sandbox completo).
"""
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone

ROOT = "/pool_sas/finiesta/AI_workspace/architecture"
SB = "/tmp/opencode/sandbox-444"

SOURCES = {
    "v2_agent": f"{ROOT}/candidates/master-orchestrator-v2/agent.md",
    "v2_routing": f"{ROOT}/candidates/master-orchestrator-v2/policies/routing.md",
    "v2_budgets": f"{ROOT}/candidates/master-orchestrator-v2/policies/budgets.md",
    "v2_roadmap": f"{ROOT}/candidates/master-orchestrator-v2/policies/roadmap.md",
    "v2_interfaces": f"{ROOT}/candidates/master-orchestrator-v2/policies/interfaces.md",
    "baseline_agent": "/home/finiesta/.config/opencode/agents/architect.md",
}

PROJECT_CONFIG = {
    "$schema": "https://opencode.ai/config.json",
    "model": "ollama/qwen3.8:27b",
    "default_agent": "master-v2",
    "providers": {
        "ollama": {"settings": {"baseURL": "http://127.0.0.1:11434/v1"}}
    },
    # Permitidas por diseño §5: read, grep, write/edit (solo bajo el
    # sandbox), shell (solo cwd sandbox). Denegadas: todo lo demás
    # (webfetch, websearch, skill, subagent, question, execute, MCP...).
    # Reglas ordenadas, la última coincidencia gana: catch-all deny primero.
    "permissions": [
        {"action": "*", "resource": "*", "effect": "deny"},
        {"action": "read", "resource": "*", "effect": "allow"},
        {"action": "glob", "resource": "*", "effect": "allow"},
        {"action": "grep", "resource": "*", "effect": "allow"},
        {"action": "edit", "resource": "*", "effect": "allow"},
        {"action": "shell", "resource": "*", "effect": "allow"},
    ],
    "agents": {
        # acota la ejecución (anti-bucle); en el último paso el agente
        # resume en texto (sin herramientas)
        "master-v2": {"steps": 40}
    },
    "snapshots": False,
    "update": "disable",
}

SUBDIRS = ["work", "out", "progress", "datos", "sessions",
           "xdg-data", "xdg-cache", "xdg-config", "tmp"]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    for p in SOURCES.values():
        if not os.path.isfile(p):
            print(f"FALTA FUENTE: {p}", file=sys.stderr)
            return 1

    if os.path.exists(SB):
        shutil.rmtree(SB)
    os.makedirs(SB)
    for d in SUBDIRS:
        os.makedirs(os.path.join(SB, d), exist_ok=True)
    os.makedirs(os.path.join(SB, ".opencode", "agents"), exist_ok=True)

    provenance = {}

    def copy(src_key: str, rel: str) -> None:
        data = open(SOURCES[src_key], "rb").read()
        dst = os.path.join(SB, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as f:
            f.write(data)
        provenance[rel] = {
            "source": SOURCES[src_key],
            "sha256": sha256_bytes(data),
        }

    copy("v2_agent", ".opencode/agents/master-v2.md")
    copy("baseline_agent", ".opencode/agents/architect.md")
    copy("v2_routing", "policies/routing.md")
    copy("v2_budgets", "policies/budgets.md")
    copy("v2_roadmap", "policies/roadmap.md")
    copy("v2_interfaces", "policies/interfaces.md")

    cfg_path = os.path.join(SB, ".opencode", "opencode.json")
    with open(cfg_path, "w") as f:
        json.dump(PROJECT_CONFIG, f, indent=2, ensure_ascii=False)
    provenance[".opencode/opencode.json"] = {
        "source": "inline (build_sandbox.py)",
        "sha256": sha256_bytes(open(cfg_path, "rb").read()),
    }

    meta = {
        "built_at": datetime.now(timezone.utc).isoformat(),
        "rule": "design 4.4.4 §5: sandbox efímero; copias de agentes/políticas; "
                "~/.config/opencode/ no se modifica ni se expone al sandbox "
                "(solo lectura vía / ro de bwrap; verificado con baseline check)",
        "provenance": provenance,
    }
    with open(os.path.join(SB, "provenance.json"), "w") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

    print(f"sandbox construido: {SB}")
    print(f"  agentes: {list(os.listdir(os.path.join(SB, '.opencode', 'agents')))}")
    print(f"  políticas: {list(os.listdir(os.path.join(SB, 'policies')))}")
    print(f"  config: .opencode/opencode.json ({len(json.dumps(PROJECT_CONFIG))} chars)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
