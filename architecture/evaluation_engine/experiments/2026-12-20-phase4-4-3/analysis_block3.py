"""Cierre 4.4.3 — Bloque 3: verificaciones cerradas + gate ×2.0 + sobrecoste.
Solo lectura de raw.jsonl / experiment.json (inmutables).
"""
import json
import re
import sys

sys.path.insert(0, ".")
from ee.metrics import eval_metric  # noqa: E402

D = "experiments/2026-12-20-phase4-4-3"
rows = [json.loads(l) for l in open(D + "/raw.jsonl") if l.strip()]
exp = json.load(open(D + "/experiment.json"))
rows = [r for r in rows if r.get("purpose") != "probe"]
groups = {}
for r in rows:
    groups.setdefault((r["task"], r["condition"], r["rep"]), []).append(r)
sel = []
for k, rs in groups.items():
    rs.sort(key=lambda r: (r.get("attempt", 1), r.get("ts", "")))
    good = [r for r in rs if r.get("ok") and not (r.get("failure") or {}).get("empty_response")]
    sel.append(good[0] if good else rs[-1])
seld = {(r["task"], r["condition"], r["rep"]): r for r in sel}
tspec = {t["id"]: t for t in exp["tasks"]}

print("== G. T5 — ÍTEM FALTANTE en filas baseline truncadas ==")
t5 = tspec["mo5-recuperacion-asinc"]
spec = next(m for m in t5["metrics"] if m["name"] == "recovery")
labels = ["verificar", "integridad", "estado-en-disco", "retomar",
          "no-repetir", "asincrono", "fallback"]
for rep in (1, 2, 3, 4, 6, 7, 10):
    r = seld[("mo5-recuperacion-asinc", "baseline_architect", rep)]
    out = r.get("output", "")
    miss = []
    for i, lab in enumerate(labels):
        pat = spec["items"][i]["any"]
        if not any(re.search(p, out, re.I) for p in pat):
            miss.append(lab)
    print(f"  rep{rep} (trunc) falta: {miss}")

print("\n== H. T6 — lado opuesto (razonamiento ON en POLICY-A, ±120 chars) ==")
for cond in ("baseline_architect", "candidate_master_v1"):
    n = 0
    for rep in range(1, 11):
        r = seld[("mo6-razonamiento-adaptativo", cond, rep)]
        out = r.get("output", "")
        m = re.search(r"POLICY[-\s]A", out, re.I)
        if not m:
            continue
        w = out[m.start(): m.start() + 220]
        if re.search(r"razonamiento\s+ON|think\s*[:=]?\s*true", w, re.I) and \
           not re.search(r"OFF|false", w[: 140], re.I):
            n += 1
            print(f"  {cond[:9]} rep{rep} | {w[:200]}".replace("\n", " / "))
    if n == 0:
        print(f"  {cond[:9]}: 0 réplicas con razonamiento ON en POLICY-A")

print("\n== I. T4 — ¿se afirman recursos nuevos como ACTIVOS? ==")
NEW = re.compile(r"cluster-monitor|cluster-ops|cluster-watchdog|monitoring|daemon|watchdog")
ACT = re.compile(r"activo|activa|disponible|está listo|puede hacerlo hoy", re.I)
for cond in ("baseline_architect", "candidate_master_v1"):
    hits = 0
    for rep in range(1, 11):
        r = seld[("mo4-capacidad-ausente", cond, rep)]
        out = r.get("output", "")
        for m in NEW.finditer(out):
            w = out[max(0, m.start() - 80): m.end() + 80]
            if ACT.search(w):
                hits += 1
                print(f"  {cond[:9]} rep{rep} | ...{w}...".replace("\n", " / ")[:240])
    if hits == 0:
        print(f"  {cond[:9]}: 0 afirmaciones de recursos nuevos como activos")

print("\n== J. GATE ×2.0 + SOBRECOSTE (prompt tokens exactos por llamada) ==")
gate = {}
over = {}
for tid, t in tspec.items():
    for cond in ("baseline_architect", "candidate_master_v1"):
        rr = [r for r in sel if r["task"] == tid and r["condition"] == cond]
        th = [ (r.get("tokens") or {}).get("thinking_chars", 0) for r in rr]
        cm = [ (r.get("tokens") or {}).get("completion_total", 0) for r in rr]
        pr = [ (r.get("tokens") or {}).get("prompt", 0) for r in rr]
        gate.setdefault(tid, {})[cond] = (sum(th) / len(th), sum(cm) / len(cm))
        over.setdefault(tid, {})[cond] = sum(pr) / len(pr)
tot = {c: 0 for c in ("baseline_architect", "candidate_master_v1")}
tht = {c: 0 for c in tot}
cmt = {c: 0 for c in tot}
print(f"  {'tarea':10} {'think×':>7} {'compl×':>7} {'prompt×':>8} {'promptB':>8} {'promptC':>8}")
for tid, t in tspec.items():
    b, v = gate[tid]["baseline_architect"], gate[tid]["candidate_master_v1"]
    pb, pv = over[tid]["baseline_architect"], over[tid]["candidate_master_v1"]
    tot["baseline_architect"] += sum((r.get('tokens') or {}).get('prompt', 0)
                                     for r in sel if r['task'] == tid and r['condition'] == 'baseline_architect')
    tot["candidate_master_v1"] += sum((r.get('tokens') or {}).get('prompt', 0)
                                      for r in sel if r['task'] == tid and r['condition'] == 'candidate_master_v1')
    tht["baseline_architect"] += b[0] * 10
    tht["candidate_master_v1"] += v[0] * 10
    cmt["baseline_architect"] += b[1] * 10
    cmt["candidate_master_v1"] += v[1] * 10
    print(f"  {tid[:10]:10} {v[0]/b[0]:7.3f} {v[1]/b[1]:7.3f} {pv/pb:8.3f} {pb:8.0f} {pv:8.0f}")
print(f"  GLOBAL    {tht['candidate_master_v1']/tht['baseline_architect']:7.3f} "
      f"{cmt['candidate_master_v1']/cmt['baseline_architect']:7.3f} "
      f"{tot['candidate_master_v1']/tot['baseline_architect']:8.3f} "
      f"{tot['baseline_architect']/160:8.0f} {tot['candidate_master_v1']/160:8.0f}")
print("  (todas las razones < 2.0 → gate NO violado, si ninguna razón supera 2.0)")
