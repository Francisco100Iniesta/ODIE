#!/usr/bin/env python3
"""Integridad 4.4.7 (design 4.4.7 §7): freeze pre / stage2 / verify post.

Uso:
  python3 integrity_check.py freeze          # ANTES de la primera llamada Stage 1
  python3 integrity_check.py stage2 B*       # post-Stage-1 SOPORTADA, pre-llamadas Stage 2
  python3 integrity_check.py verify          # DESPUÉS (compara contra los freezes)

Cubre: 4.4.7 (design/builder/stage1.json/adjudication-script/auditoría/
integrity_check), candidato v2.2, controles v2.1/v2/v1, baseline architect,
config global, núcleo EE 0.2.0, builder 4.4.4 (fuente única de tareas) y TODA
la evidencia 4.4.5 (track_a + track_b + results T0–T5 + evidence + freeze_445)
y 4.4.6 (builder/experiment/raw/results/report/freezes + addendum).

Cross-checks sha256:
  - contra freeze_445.json: UNA sola divergencia adjudicada admitida
    (ADDENDUM-446-001; match exacto entry+expected+actual).
  - contra freeze_446.json: CERO divergencias admitidas.
Solo stdlib.
"""
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ARCH = "/pool_sas/finiesta/AI_workspace/architecture"
EE = os.path.join(ARCH, "evaluation_engine")
E445 = os.path.join(EE, "experiments", "2026-12-21-phase4-4-5")
E444 = os.path.join(EE, "experiments", "2026-12-21-phase4-4-4")
E446 = os.path.join(EE, "experiments", "2026-12-21-phase4-4-6")
FREEZE445 = os.path.join(E445, "freeze_445.json")
FREEZE446 = os.path.join(E446, "freeze_446.json")
OUT = os.path.join(HERE, "freeze_447.json")
OUT_STAGE2 = os.path.join(HERE, "freeze_447_stage2.json")
HOME = os.path.expanduser("~")

V22 = os.path.join(ARCH, "candidates", "master-orchestrator-v2.2")
V21 = os.path.join(ARCH, "candidates", "master-orchestrator-v2.1")
V2 = os.path.join(ARCH, "candidates", "master-orchestrator-v2")
V1 = os.path.join(ARCH, "candidates", "master-orchestrator-v1")

# --- Excepciones documentadas (ADDENDUM-446-001) — solo cross-check 445 -----
# Única divergencia cross-check freeze_445, adjudicada BENIGNA el 2026-12-21
# ANTES de la primera llamada 4.4.6, con prueba criptográfica (reconstrucción
# byte-exacta de v2_post_guard al extraer el bloque de 13 comentarios).
# Ver: addendum_445_controller_adjudication.md y design 4.4.6 §7.
ADJUDICATED_EXCEPTIONS_445 = [
    {
        "id": "ADDENDUM-446-001",
        "entry": "controller",
        "path": ("evaluation_engine/experiments/2026-12-21-phase4-4-5/"
                 "track_b/controller.py"),
        "expected": "e87f3799187fbdfc1cfac14b2ffc3876b74de9fcc7dd22f6181abb058b4263a4",
        "actual": "748edb016b368fe32428e3808f64bf05f37579356b5e768911eb56edc84f38e5",
        "adjudication": ("Benigno: delta = bloque de 13 líneas solo comentarios "
                         "(962 B + 1 salto) insertado 16:20:20 UTC, ANTES de T2, "
                         "transcribiendo la pre-registro de adjudicación del "
                         "falso positivo de governance_hold (design 4.4.5 §H2; "
                         "divulgado en el informe 4.4.5). Reconstrucción "
                         "(extraer el bloque) reproduce byte-exacto el sha256 "
                         "congelado → cero cambios funcionales (gate/scorers/"
                         "prompts/sandbox intactos). Evidencia: "
                         "addendum_445_controller_adjudication.md"),
    }
]
# Cross-check contra freeze_446: CERO excepciones admitidas.
ADJUDICATED_EXCEPTIONS_446 = []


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


def _key(m):
    return (m.get("entry"), m.get("expected"), m.get("actual"))


def crosscheck(freeze_path: str, exceptions: list, tag: str) -> dict:
    """Compara los artefactos presentes contra un freeze previo.

    Admite SOLO las divergencias (entry,expected,actual) enumeradas en
    `exceptions`; cualquier otra = fallo listado.
    """
    out = {"freeze": tag, "checked": 0, "ok": 0, "mismatches": [],
           "missing": []}
    try:
        doc = json.load(open(freeze_path, encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        out["error"] = f"no pude leer {freeze_path}: {e}"
        return out
    fr = doc.get("frozen")
    items = []
    if isinstance(fr, dict):
        items = [(name, entry) for name, entry in fr.items()]
    elif isinstance(fr, list):
        items = [(e.get("tag", f"art{i}"), e) for i, e in enumerate(fr)]
    for name, entry in items:
        p = entry.get("path", "")
        rp = os.path.normpath(p) if os.path.isabs(p) \
            else os.path.normpath(os.path.join(ARCH, p))
        if not os.path.exists(rp):
            out["missing"].append(name)
            continue
        out["checked"] += 1
        actual = sha256_file(rp)
        if actual == entry.get("sha256"):
            out["ok"] += 1
            continue
        mm = {"entry": name, "path": p, "expected": entry.get("sha256"),
              "actual": actual}
        exc = next((e for e in exceptions if _key(mm) == _key(e)), None)
        mm["adjudicated"] = exc is not None
        mm["exception"] = exc["id"] if exc else None
        out["mismatches"].append(mm)
    return out


def artifacts():
    A = []

    def add(p, tag):
        A.append({"path": rel(p), "sha256": sha256_file(p),
                  "size_bytes": os.path.getsize(p), "tag": tag})

    # --- 4.4.7 (nuevo; Stage 1)
    add(os.path.join(ARCH, "benchmarks", "2026-12-21-phase4-4-7", "design.md"),
        "447_design")
    add(os.path.join(HERE, "leak_restart_audit.md"), "447_audit_leak_restart")
    add(os.path.join(HERE, "build_experiment.py"), "447_builder")
    add(os.path.join(HERE, "stage1.json"), "447_stage1_experiment")
    add(os.path.join(HERE, "adjudicate_stage1.py"), "447_adjudication_script")
    add(os.path.join(HERE, "integrity_check.py"), "447_integrity")
    # --- candidato v2.2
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
    add(os.path.join(HOME, ".config/opencode/opencode.json"), "global_config")
    # --- núcleo EE 0.2.0 (congelado; 0 modificaciones en 4.4.7)
    for f in ("__init__.py", "metrics.py", "runner.py", "scoring.py",
              "guards.py", "cli.py", "backends.py", "baseline.py",
              "jsonutil.py"):
        add(os.path.join(EE, "ee", f), "ee_core")
    add(os.path.join(EE, "ee.py"), "ee_core")
    # --- 4.4.4 (fuente única de tareas)
    add(os.path.join(E444, "build_experiment.py"), "444_builder")
    # --- 4.4.5 completo (evidencia previa, punto 1)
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
    # --- 4.4.6 completo (evidencia previa, punto 1)
    add(os.path.join(ARCH, "benchmarks", "2026-12-21-phase4-4-6", "design.md"),
        "446_design")
    for f in ("addendum_445_controller_adjudication.md", "build_experiment.py",
              "experiment.json", "freeze_446.json",
              "freeze_446_v0_pre_addendum.json", "integrity_check.py",
              "progress.json", "raw.jsonl", "report.md", "results.json"):
        add(os.path.join(E446, f), "446_evidence")
    return A


def _crosschecks():
    return (crosscheck(FREEZE445, ADJUDICATED_EXCEPTIONS_445, "freeze_445"),
            crosscheck(FREEZE446, ADJUDICATED_EXCEPTIONS_446, "freeze_446"))


def _print_cc(ccs):
    for cc in ccs:
        mism = cc.get("mismatches") or []
        adj = [m for m in mism if m.get("adjudicated")]
        unadj = [m for m in mism if not m.get("adjudicated")]
        extra = ""
        if "error" in cc:
            extra = f" · ERROR: {cc['error']}"
        print(f"cross-check {cc['freeze']}: {cc['ok']}/{cc['checked']} OK"
              f" · adjudicados: {len(adj)} · sin adjudicar: {len(unadj)}"
              f" · ausentes: {len(cc.get('missing', []))}{extra}")
        for m in adj:
            print(f"  ADJUDICADO ({m.get('exception')}): {m['entry']} "
                  f"{m['actual'][:16]}… (ver addendum)")
        for m in unadj:
            print("  FALLO (cross-check):", m)
    ok = True
    for cc in ccs:
        if "error" in cc:
            ok = False
        if any(not m.get("adjudicated") for m in cc.get("mismatches") or []):
            ok = False
    return ok


def cmd_freeze() -> int:
    arts = artifacts()  # fail loud si falta cualquier artefacto
    ccs = _crosschecks()
    if not _print_cc(ccs):
        print("FALLO de cross-check pre-freeze → NO congelar")
        return 1
    doc = {
        "frozen_at": datetime.now(timezone.utc).isoformat(),
        "phase": "4.4.7",
        "regla": ("design 4.4.7 §7: artefactos congelados (sha256) ANTES de "
                  "la primera llamada Stage 1. Cross-checks: freeze_445 "
                  "(1 excepción adjudicada: ADDENDUM-446-001, solo "
                  "entry+expected+actual exactos) y freeze_446 (0 excepciones). "
                  "verify post debe dar 0 divergencias NO adjudicadas (S4)."),
        "crosscheck_freeze_445": ccs[0],
        "crosscheck_freeze_446": ccs[1],
        "documented_exceptions_445": ADJUDICATED_EXCEPTIONS_445,
        "documented_exceptions_446": ADJUDICATED_EXCEPTIONS_446,
        "frozen": arts,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(f"freeze escrito: {OUT} ({len(arts)} artefactos)")
    return 0


def _verify_frozen(doc, out_name):
    bad = []
    for a in doc["frozen"]:
        p = a["path"]
        rp = os.path.normpath(p) if os.path.isabs(p) \
            else os.path.normpath(os.path.join(ARCH, p))
        if not os.path.exists(rp):
            bad.append({"path": a["path"], "reason": "AUSENTE"})
            continue
        actual = sha256_file(rp)
        if actual != a["sha256"]:
            bad.append({"path": a["path"], "reason": "SHA256 DIFIERE",
                        "expected": a["sha256"], "actual": actual})
    n = len(doc["frozen"])
    print(f"{out_name}: {n - len(bad)}/{n} artefactos OK")
    for b in bad:
        print("  FALLO:", b)
    return bad


def cmd_stage2(budget: str) -> int:
    if budget not in ("3000", "6000", "12000"):
        print("B* fuera del conjunto pre-registrado {3000,6000,12000}")
        return 1
    if not os.path.exists(OUT):
        print("FALTA freeze_447.json (ejecutar primero: freeze)")
        return 1
    for f in ("raw.jsonl", "results.json", "stage1_adjudication.json"):
        if not os.path.exists(os.path.join(HERE, f)):
            print(f"FALTA {f} (Stage 1 sin completar/adjudicar)")
            return 1
    doc = json.load(open(OUT, encoding="utf-8"))
    bad = _verify_frozen(doc, "freeze_447 (pre-Stage-2)")
    ccs = _crosschecks()
    ok_cc = _print_cc(ccs)
    if bad or not ok_cc:
        print("FALLO de integridad pre-Stage-2 → NO generar Stage 2")
        return 1
    # Genera stage2.json (builder congelado; determinista)
    r = subprocess.run(
        [sys.executable, os.path.join(HERE, "build_experiment.py"),
         "stage2", "--budget", budget], cwd=HERE,
        capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode != 0:
        sys.stderr.write(r.stderr)
        print("FALLO del builder stage2 → NO congelar Stage 2")
        return 1
    s2 = os.path.join(HERE, "stage2.json")
    ev = []
    for f in ("raw.jsonl", "results.json", "stage1_adjudication.json"):
        p = os.path.join(HERE, f)
        ev.append({"path": rel(p), "sha256": sha256_file(p),
                   "size_bytes": os.path.getsize(p)})
    sdoc = {
        "frozen_at": datetime.now(timezone.utc).isoformat(),
        "phase": "4.4.7",
        "stage": 2,
        "B_star": int(budget),
        "regla": ("design 4.4.7 §7: Stage 2 congelado ANTES de su primera "
                  "llamada (builder pre-congelado, B* resuelto por la regla "
                  "pre-registrada §5.1 tras Stage 1 SOPORTADA)."),
        "stage1_evidence": ev,
        "crosscheck_freeze_445": ccs[0],
        "crosscheck_freeze_446": ccs[1],
        "frozen": [{"path": rel(s2), "sha256": sha256_file(s2),
                    "size_bytes": os.path.getsize(s2), "tag": "447_stage2"}],
    }
    with open(OUT_STAGE2, "w", encoding="utf-8") as f:
        json.dump(sdoc, f, ensure_ascii=False, indent=1)
    print(f"freeze Stage 2 escrito: {OUT_STAGE2} (B*={budget})")
    return 0


def cmd_verify() -> int:
    if not os.path.exists(OUT):
        print("FALTA freeze_447.json (ejecutar primero: freeze)")
        return 1
    ok = True
    doc = json.load(open(OUT, encoding="utf-8"))
    if _verify_frozen(doc, "freeze_447"):
        ok = False
    if os.path.exists(OUT_STAGE2):
        d2 = json.load(open(OUT_STAGE2, encoding="utf-8"))
        if _verify_frozen(d2, "freeze_447_stage2"):
            ok = False
    if not _print_cc(_crosschecks()):
        ok = False
    print("RESULTADO:", "PASS" if ok else "FAIL → S4 (NO SOPORTADA)")
    return 0 if ok else 1


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "freeze"
    if mode == "freeze":
        sys.exit(cmd_freeze())
    elif mode == "stage2":
        b = sys.argv[2] if len(sys.argv) > 2 else ""
        sys.exit(cmd_stage2(b))
    elif mode == "verify":
        sys.exit(cmd_verify())
    else:
        print("uso: integrity_check.py freeze | stage2 {3000|6000|12000} "
              "| verify")
        sys.exit(1)
