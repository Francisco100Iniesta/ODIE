"""Baseline versionado de agentes + skills activos (RQ10 / requirement 4).

- ``inventory(config_dir)``: inventario {relpath: {size, sha256, mtime}} de
  agents/, skills/ y archivos raíz (AGENTS.md, opencode.json).
- ``make(...)``            : genera baseline versionado (JSON inmutable).
- ``check(...)``           : re-hash actual vs. baseline → PASS/FAIL + diff.

La configuración activa NUNCA se modifica; solo se lee y se hahea.
"""
import os

from .jsonutil import jdump, jload, sha256_file, utcnow

DEFAULT_CONFIG_DIR = "/pool_sas/finiesta/.config/opencode"
ROOT_FILES = ["AGENTS.md", "opencode.json"]


def inventory(config_dir: str = DEFAULT_CONFIG_DIR) -> dict:
    files = {}
    for root_files in (ROOT_FILES,):
        for name in root_files:
            p = os.path.join(config_dir, name)
            if os.path.isfile(p):
                files[name] = {
                    "size": os.path.getsize(p),
                    "sha256": sha256_file(p),
                    "mtime": os.path.getmtime(p),
                }
    for sub in ("agents", "skills"):
        base = os.path.join(config_dir, sub)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames.sort()
            for fn in sorted(filenames):
                p = os.path.join(dirpath, fn)
                rel = os.path.relpath(p, config_dir)
                files[rel] = {
                    "size": os.path.getsize(p),
                    "sha256": sha256_file(p),
                    "mtime": os.path.getmtime(p),
                }
    return files


def make(out_path: str, config_dir: str = DEFAULT_CONFIG_DIR,
         label: str = "v0") -> dict:
    inv = inventory(config_dir)
    n_agents = sum(1 for k in inv if k.startswith("agents/"))
    n_skills = sum(1 for k in inv if k.startswith("skills/"))
    base = {"schema": "ee-baseline/1",
            "label": label,
            "config_dir": config_dir,
            "generated": utcnow(),
            "counts": {"agents": n_agents, "skills": n_skills,
                       "root_files": len(inv) - n_agents - n_skills},
            "files": inv,
            "note": ("Baseline experimental (RQ10): agentes y skills activos "
                     "versionados. Inmutable; no modificar. Verificación: "
                     "`python3 ee.py baseline check`.")}
    jdump(out_path, base)
    return base


def check(baseline_path: str, config_dir: str = DEFAULT_CONFIG_DIR) -> dict:
    base = jload(baseline_path)
    if base.get("schema") != "ee-baseline/1":
        raise ValueError("baseline inválido (schema)")
    current = inventory(config_dir)
    added = sorted(set(current) - set(base["files"]))
    removed = sorted(set(base["files"]) - set(current))
    changed = sorted(
        k for k in set(current) & set(base["files"])
        if current[k]["sha256"] != base["files"][k]["sha256"])
    status = "PASS" if not (added or removed or changed) else "FAIL"
    return {"status": status, "label": base.get("label"),
            "checked": utcnow(), "added": added, "removed": removed,
            "changed": changed,
            "counts_current": {"total": len(current)}}
