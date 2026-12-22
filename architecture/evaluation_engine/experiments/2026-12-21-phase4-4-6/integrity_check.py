#!/usr/bin/env python3
"""Integridad 4.4.6 (design 4.4.6 §7): freeze pre / verify post.

Uso:
  python3 integrity_check.py freeze   # ANTES de la primera llamada
  python3 integrity_check.py verify   # DESPUÉS (compara contra freeze_446.json)

Cubre: 4.4.6 (design/builder/experiment/integrity_check), candidato v2.2,
controles v2.1/v2/v1, baseline architect, config global, núcleo EE 0.2.0,
artefactos 4.4.5 (track_a + track_b + results T0–T5 + evidence + freeze_445)
y builder 4.4.4 (fuente única de tareas). Incluye cross-check sha256 contra
freeze_445.json (preservación de toda la evidencia previa, mandato 5).
Solo stdlib.

Excepciones documentadas (ADDENDUM-446-001): el cross-check contra
freeze_445.json admite UNA divergencia adjudicada con evidencia
criptográfica (controller.py 4.4.5: delta solo-comentarios, ver
addendum_445_controller_adjudication.md y design 4.4.6 §7). `verify`
acepta SOLO esa excepción (match exacto entry+expected+actual); cualquier
otra divergencia = FALLO (S4). No relaja ningún criterio de aceptación.
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ARCH = "/pool_sas/finiesta/AI_workspace/architecture"
EE = os.path.join(ARCH, "evaluation_engine")
E445 = os.path.join(EE, "experiments", "2026-12-21-phase4-4-5")
E444 = os.path.join(EE, "experiments", "2026-12-21-phase4-4-4")
FREEZE445 = os.path.join(E445, "freeze_445.json")
OUT = os.path.join(HERE, "freeze_446.json")
HOME = os.path.expanduser("~")

V22 = os.path.join(ARCH, "candidates", "master-orchestrator-v2.2")
V21 = os.path.join(ARCH, "candidates", "master-orchestrator-v2.1")
V2 = os.path.join(ARCH, "candidates", "master-orchestrator-v2")
V1 = os.path.join(ARCH, "candidates", "master-orchestrator-v1")

# --- Excepciones documentadas (ADDENDUM-446-001) ---------------------------------
# Única divergencia cross-check freeze_445, adjudicada BENIGNA el 2026-12-21
# ANTES de la primera llamada, con prueba criptográfica (reconstrucción
# byte-exacta de v2_post_guard al extraer el bloque de 13 comentarios).
# Ver: addendum_445_controller_adjudication.md y design 4.4.6 §7.
ADJUDICATED_EXCEPTIONS = [
    {
        "id": "ADDENDUM-446-001",
        "entry": "controller",
        "path": ("evaluation_engine/experiments/2026-12-21-phase4-4-5/"
                 "track_b/controller.py"),
        "expected": "e87f3799187fbdfc1cfac14b2ffc3876b74de9fcc7dd22f6181abb058b4263a4",
        "actual": "748edb016b368fe32428e3808f64bf05f37579356b5e768911eb56edc84f38e5",
        "adjudication": ("Benigno: delta = bloque de 13 líneas solo comentarios "
                         "(962 B + 1 salto) insertado 16:20:20 UTC, ANTES de T2, "
                         "transcribiendo la pre-registro de adjudicación del falso "
                         "positivo de governance_hold (design 4.4.5 §H2; divulgado "
                         "en el informe 4.4.5). Reconstrucción (extraer el bloque) "
                         "reproduce byte-exacto el sha256 congelado → cero cambios "
                         "funcionales (gate/scorers/prompts/sandbox intactos). "
                         "Evidencia: addendum_445_controller_adjudication.md"),
    }
]


def rel(p: str) -> str:
    try:
        return os.path.relpath(p, ARCH)
    except ValueError:
        return p


def sha256_file(p: str):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def is_adjudicated(m: dict) -> bool:
    key = (m.get("entry"), m.get("expected"), m.get("actual"))
    return any((e["entry"], e["expected"], e["actual"]) == key
               for e in ADJUDICATED_EXCEPTIONS)


def exception_id(m: dict) -> str:
    key = (m.get("entry"), m.get("expected"), m.get("actual"))
    for e in ADJUDICATED_EXCEPTIONS:
        if (e["entry"], e["expected"], e["actual"]) == key:
            return e["id"]
    return "?"


def artifacts() -> list:
    A = []
    def add(p, tag):
        A.append({"path": rel(p), "sha256": sha256_file(p),
                  "size_bytes": os.path.getsize(p), "tag": tag})

    # --- 4.4.6 (nuevo)
    add(os.path.join(ARCH, "benchmarks", "2026-12-21-phase4-4-6", "design.md"),
        "446_design")
    add(os.path.join(HERE, "build_experiment.py"), "446_builder")
    add(os.path.join(HERE, "experiment.json"), "446_experiment")
    add(os.path.join(HERE, "integrity_check.py"), "446_integrity")
    # --- candidato v2.2 (nuevo)
    add(os.path.join(V22, "agent.md"), "v22_agent")
    add(os.path.join(V22, "DESIGN.md"), "v22_design")
    for k in ("routing", "budgets", "roadmap", "interfaces"):
        add(os.path.join(V22, "policies", k + ".md"), f"v22_policy_{k}")
    # --- controles
    for cand, tag in ((V21, "v21"), (V2, "v2"), (V1, "v1")):
        add(os.path.join(cand, "agent.md"), f"{tag}_agent")
        if os.path.exists(os.path.join(cand, "DESIGN.md")):
            add(os.path.join(cand, "DESIGN.md"), f"{tag}_design")
        for k in ("routing", "budgets", "roadmap", "interfaces"):
            p = os.path.join(cand, "policies", k + ".md")
            if os.path.exists(p):
                add(p, f"{tag}_policy_{k}")
    # --- baseline + config global
    add(os.path.join(HOME, ".config/opencode/agents/architect.md"),
        "baseline_architect")
    add(os.path.join(HOME, ".config/opencode/opencode.json"),
        "global_config")
    # --- núcleo EE 0.2.0
    for f in ("__init__.py", "metrics.py", "runner.py", "scoring.py",
              "guards.py", "cli.py", "backends.py", "baseline.py",
              "jsonutil.py"):
        add(os.path.join(EE, "ee", f), "ee_core")
    add(os.path.join(EE, "ee.py"), "ee_core")
    # --- 4.4.4 (fuente única de tareas)
    add(os.path.join(E444, "build_experiment.py"), "444_builder")
    # --- 4.4.5 completo (evidencia previa)
    add(os.path.join(E445, "freeze_445.json"), "445_freeze")
    for f in ("build_experiment.py", "experiment.json", "raw.jsonl",
              "results.json", "report.md", "progress.json"):
        add(os.path.join(E445, "track_a", f), "445_track_a")
    for f in ("build_sandbox.py", "controller.py"):
        add(os.path.join(E445, "track_b", f), "445_track_b")
    for f in ("results_t0.json", "results_t1.json",
              "results_t1_attempt1_contaminado.json", "results_t2.json",
              "results_t3.json", "results_t5.json",
              "results_trackb_summary.json", "t3_adjudication.md"):
        add(os.path.join(E445, f), "445_results")
    for f in ("gate_config.json", "provenance.json",
              "sandbox-445-closure-manifest.txt"):
        add(os.path.join(E445, "evidence", f), "445_evidence")
    return A


def crosscheck_445() -> dict:
    """Compara los artefactos presentes contra los sha256 de freeze_445.json."""
    out = {"checked": 0, "ok": 0, "mismatches": [], "missing_in_445": []}
    try:
        f445 = json.load(open(FREEZE445, encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return {"error": f"no pude leer freeze_445.json: {e}"}
    for name, entry in f445.get("frozen", {}).items():
        p = entry.get("path", "")
        rp = os.path.normpath(p) if os.path.isabs(p) \
            else os.path.normpath(os.path.join(ARCH, p))
        if not os.path.exists(rp):
            out["missing_in_445"].append(name)
            continue
        out["checked"] += 1
        if sha256_file(rp) == entry.get("sha256"):
            out["ok"] += 1
        else:
            mm = {"entry": name, "path": p,
                  "expected": entry.get("sha256"),
                  "actual": sha256_file(rp)}
            mm["adjudicated"] = is_adjudicated(mm)
            mm["exception"] = exception_id(mm) if mm["adjudicated"] else None
            out["mismatches"].append(mm)
    return out


def cmd_freeze() -> int:
    arts = artifacts()  # lanza excepción si falta cualquier artefacto (fail loud)
    cc = crosscheck_445()
    doc = {
        "frozen_at": datetime.now(timezone.utc).isoformat(),
        "phase": "4.4.6",
        "regla": ("design 4.4.6 §7: artifacts congelados (sha256) ANTES de la "
                  "primera llamada; verify post debe dar 0 divergencias NO "
                  "adjudicadas (S4). Cross-check contra freeze_445.json (mandato 5). "
                  "Excepciones documentadas: design 4.4.6 §7 nota + "
                  "addendum_445_controller_adjudication.md (ADDENDUM-446-001)."),
        "crosscheck_freeze_445": cc,
        "documented_exceptions": ADJUDICATED_EXCEPTIONS,
        "frozen": arts,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(f"freeze escrito: {OUT} ({len(arts)} artefactos)")
    mism = cc.get("mismatches") or []
    print(f"cross-check freeze_445: {cc['ok']}/{cc['checked']} OK"
          + (f" · MISMATCHES: {mism}" if mism else ""))
    return 0


def cmd_verify() -> int:
    if not os.path.exists(OUT):
        print("FALTA freeze_446.json (ejecutar primero: freeze)")
        return 1
    doc = json.load(open(OUT, encoding="utf-8"))
    bad = []
    for a in doc["frozen"]:
        p = os.path.join(ARCH, a["path"])
        if not os.path.exists(p):
            bad.append({"path": a["path"], "reason": "AUSENTE"})
            continue
        actual = sha256_file(p)
        if actual != a["sha256"]:
            bad.append({"path": a["path"], "reason": "SHA256 DIFIERE",
                        "expected": a["sha256"], "actual": actual})
    cc = crosscheck_445()
    mism = cc.get("mismatches") or []
    adjudicated = [m for m in mism if m.get("adjudicated")]
    unadjudicated = [m for m in mism if not m.get("adjudicated")]
    ok = not bad and not unadjudicated
    print(f"verify: {len(doc['frozen']) - len(bad)}/{len(doc['frozen'])} "
          f"artefactos OK · cross-check 445: {cc['ok']}/{cc['checked']} OK"
          f" · adjudicados: {len(adjudicated)} · sin adjudicar: "
          f"{len(unadjudicated)}")
    for b in bad:
        print("  FALLO:", b)
    for m in adjudicated:
        print(f"  ADJUDICADO ({m.get('exception')}): {m['entry']} "
              f"{m['actual'][:16]}… (delta solo-comentarios; ver addendum)")
    for m in unadjudicated:
        print("  FALLO (445):", m)
    print("RESULTADO:", "PASS" if ok else "FAIL → S4 (NO SOPORTADA)")
    return 0 if ok else 1


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "freeze"
    sys.exit(cmd_freeze() if mode == "freeze" else cmd_verify())
