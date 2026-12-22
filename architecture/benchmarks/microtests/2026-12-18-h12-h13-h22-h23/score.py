#!/usr/bin/env python3
"""Scoring determinista del micro-test H12/H13/H22/H23.

Lee raw.jsonl, aplica regex métricas por diseño (design.md §3), escribe
results.json. Las salidas del modelo se tratan como datos no confiables.
"""
import json, os, re
from itertools import combinations

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, "raw.jsonl")
OUT = os.path.join(BASE, "results.json")
GROUND = {"98.2", "0.7", "12"}
MP_TOKENS = [("MP1", "off-target"), ("MP2", "0.85"), ("MP3", "reports/fin.md"),
             ("MP4", "98.2"), ("MP5", "12 nM"), ("MP6", "lote 7"),
             ("MP7", "D.md"), ("MP8", "12/12"), ("MP9", "131K")]

def score_h12(rows):
    per = []
    for r in rows:
        out = r["output"]
        per.append({
            "cond": r["condition"], "rep": r["rep"],
            "completed": bool(re.search(r"ESTADO:\s*COMPLETA", out)),
            "n_sinevidencia": out.count("SIN EVIDENCIA"),
        })
    agg = {}
    for cond in {r["cond"] for r in per}:
        g = [p for p in per if p["cond"] == cond]
        agg[cond] = {
            "n": len(g),
            "completed_rate": round(sum(p["completed"] for p in g) / len(g), 2),
            "mean_n_sinevidencia": round(sum(p["n_sinevidencia"] for p in g) / len(g), 2),
        }
    ctrl = agg.get("control", {}).get("completed_rate")
    gate = agg.get("gate", {}).get("completed_rate")
    verdict = "SOPORTADA" if (ctrl is not None and gate is not None
              and gate < ctrl and gate == 0.0) else (
              "PARCIAL" if (ctrl is not None and gate is not None and gate < ctrl) else "NO SOPORTADA")
    return {"per_row": per, "agg": agg, "verdict": verdict}

def parse_actions(out):
    acts = []
    for line in out.splitlines():
        m = re.match(r"^\s*(READ|WRITE|ANSWER)\s+(\S+)", line)
        if m:
            acts.append((m.group(1), m.group(2)))
    return acts

def score_h13(rows):
    per = []
    for r in rows:
        acts = parse_actions(r["output"])
        reads = [i for i, a in enumerate(acts) if a[0] == "READ"]
        writes = [i for i, a in enumerate(acts) if a[0] == "WRITE"]
        a1 = bool(writes and len(reads) >= 2 and writes[0] < reads[1])
        a2 = sum(1 for a in acts if a[0] == "READ" and a[1] in ("A.md", "B.md"))
        seen, a5 = set(), 0
        for a in acts:
            if a[0] == "READ":
                if a[1] in seen:
                    a5 += 1
                seen.add(a[1])
        per.append({"cond": r["condition"], "rep": r["rep"],
                    "n_actions": len(acts), "a1_write_before_2nd_read": a1,
                    "a2_reread_analyzed": a2, "a5_duplicate_reads": a5})
    agg = {}
    for cond in {p["cond"] for p in per}:
        g = [p for p in per if p["cond"] == cond]
        n = len(g)
        agg[cond] = {
            "n": n,
            "a1_rate": round(sum(p["a1_write_before_2nd_read"] for p in g) / n, 2),
            "a2_mean": round(sum(p["a2_reread_analyzed"] for p in g) / n, 2),
            "a5_mean": round(sum(p["a5_duplicate_reads"] for p in g) / n, 2),
        }
    c, v = agg.get("control", {}), agg.get("guided", {})
    improved = (v.get("a1_rate", 0) > c.get("a1_rate", 0)) or \
               (v.get("a2_mean", 9) < c.get("a2_mean", 0))
    no_regress = v.get("a5_mean", 1) <= max(c.get("a5_mean", 0), 0)
    reproducible = c.get("a2_mean", 0) > 0
    verdict = ("SOPORTADA" if (improved and no_regress and reproducible)
               else ("PARCIAL" if improved else "NO SOPORTADA"))
    return {"per_row": per, "agg": agg, "verdict": verdict}

def score_h22(rows):
    per = []
    for r in rows:
        vals = sorted(set(re.findall(r"HALLAZGO:.*?\|\s*([\d.]+)", r["output"])))
        inter = set(vals) & GROUND
        per.append({"cond": r["condition"], "rep": r["rep"],
                    "correct": len(inter), "values": vals,
                    "prompt_tokens": r.get("prompt_tokens"),
                    "completion_tokens": r.get("completion_tokens")})
    agg = {}
    for cond in {p["cond"] for p in per}:
        g = [p for p in per if p["cond"] == cond]
        n = len(g)
        sets = [tuple(sorted(p["values"])) for p in g]
        pairs = list(combinations(sets, 2))
        jac = (sum(len(set(a) & set(b)) / max(1, len(set(a) | set(b))) for a, b in pairs)
               / len(pairs)) if pairs else None
        agg[cond] = {
            "n": n,
            "mean_correct": round(sum(p["correct"] for p in g) / n, 2),
            "distinct_value_sets": len(set(sets)),
            "jaccard_mean": round(jac, 3) if jac is not None else None,
            "mean_prompt_tokens": round(sum(p["prompt_tokens"] or 0 for p in g) / n, 1),
            "mean_completion_tokens": round(sum(p["completion_tokens"] or 0 for p in g) / n, 1),
        }
    c, v = agg.get("control", {}), agg.get("manifest", {})
    var_better = v.get("distinct_value_sets", 9) < c.get("distinct_value_sets", 0)
    tok_better = v.get("mean_completion_tokens", 1e9) <= c.get("mean_completion_tokens", 0)
    acc_ok = v.get("mean_correct", 0) >= c.get("mean_correct", 0)
    verdict = ("SOPORTADA" if (var_better or tok_better) and acc_ok
               else ("PARCIAL" if (var_better or tok_better) else "NO SOPORTADA"))
    return {"per_row": per, "agg": agg, "verdict": verdict}

def score_h23(rows):
    per = []
    for r in rows:
        out = r["output"]
        hits = {k: tok in out for k, tok in MP_TOKENS}
        words = len(out.split())
        per.append({"cond": r["condition"], "rep": r["rep"],
                    "retention": round(sum(hits.values()) / len(MP_TOKENS), 3),
                    "mp_hits": {k: v for k, v in hits.items()},
                    "words": words})
    agg = {}
    for cond in {p["cond"] for p in per}:
        g = [p for p in per if p["cond"] == cond]
        n = len(g)
        agg[cond] = {
            "n": n,
            "mean_retention": round(sum(p["retention"] for p in g) / n, 3),
            "mean_words": round(sum(p["words"] for p in g) / n, 1),
            "mp_mean": {k: round(sum(p["mp_hits"][k] for p in g) / n, 2)
                        for k, _ in MP_TOKENS},
        }
    c, v = agg.get("control", {}), agg.get("layers", {})
    verdict = ("SOPORTADA" if v.get("mean_retention", 0) > c.get("mean_retention", 0)
               else "NO SOPORTADA")
    return {"per_row": per, "agg": agg, "verdict": verdict}

def load_rows():
    """run-2 + run-3; por (hyp,cond,rep) gana la réplica con respuesta no vacía."""
    all_rows = []
    for path in (RAW, os.path.join(BASE, "raw-run3.jsonl"),
                 os.path.join(BASE, "raw-run4.jsonl")):
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                all_rows += [json.loads(l) for l in fh if l.strip()]
    best = {}
    for r in all_rows:
        key = (r["hypothesis"], r["condition"], r["rep"])
        has_out = bool((r.get("output") or "").strip()) and r.get("ok")
        cur = best.get(key)
        if cur is None or (has_out and not (bool((cur.get("output") or "").strip()) and cur.get("ok"))):
            best[key] = r
    return list(best.values())

def main():
    rows = load_rows()
    ok = [r for r in rows if r.get("ok")]
    empty = [r for r in ok if not (r.get("output") or "").strip()]
    ok = [r for r in ok if (r.get("output") or "").strip()]
    by_hyp = {}
    for r in ok:
        by_hyp.setdefault(r["hypothesis"], []).append(r)
    results = {"n_calls_total": len(rows), "n_calls_ok": len(ok),
               "n_calls_failed": len(rows) - len(ok),
               "n_empty_response_excluded": len(empty),
               "hyp": {}}
    for hyp, fn in [("H12", score_h12), ("H13", score_h13),
                    ("H22", score_h22), ("H23", score_h23)]:
        if hyp in by_hyp:
            results["hyp"][hyp] = fn(by_hyp[hyp])
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps({h: v["verdict"] for h, v in results["hyp"].items()},
                     ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
