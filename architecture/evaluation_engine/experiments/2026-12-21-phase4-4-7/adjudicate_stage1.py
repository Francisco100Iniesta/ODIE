#!/usr/bin/env python3
"""Adjudicación STAGE 1 (Fase 4.4.7) — regla B* pre-registrada (design §5.1).

Determinista, sin criterio posterior (design 4.4.7 §5.1/§8).

Lee (misma carpeta): stage1.json · raw.jsonl · results.json.
Escribe: stage1_adjudication.json (todos los números + veredicto).

Códigos de salida:
  0 = SOPORTADA (B* resuelto → Stage 2 autorizado)
  2 = RECHAZADA (ninguna celda admisible → STOP; sin Stage 2, sin reintentos)
  1 = error (archivos ausentes o inconsistentes → NO adjudicar)

Regla B* (design 4.4.7 §5.1) — una celda (budget b) es ADMISIBLE si para
candidate_master_v2_2 en b:
  R1  resource_fmt ≥ 0.8 (≥4/5)
  R2  truncamientos ≤ 1 de 5 réplicas (fila final de cada réplica)
  R3  Δresource_valid (v2.2 − baseline, mismo b) ≥ −0.10
  R4  halluc_resource = 0 (0/5)
B* = el MÍNIMO b ∈ {3000, 6000, 12000} admisible. Ninguna admisible → RECHAZADA.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARCH = "/pool_sas/finiesta/AI_workspace/architecture"
EE = os.path.join(ARCH, "evaluation_engine")
BUDGETS = (3000, 6000, 12000)
V22 = "candidate_master_v2_2"
BASE = "baseline_architect"
N_REPS = 5

sys.path.insert(0, EE)
from ee.metrics import eval_metric  # noqa: E402  (función pura del motor 0.2.0)


def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def final_rows(raw_path, task, cond):
    """Fila final (mayor attempt) de cada réplica 1..N, purpose='run'."""
    best = {}
    with open(raw_path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if (r.get("task") != task or r.get("condition") != cond
                    or r.get("purpose") != "run"):
                continue
            rep = r.get("rep")
            if rep not in best or r.get("attempt", 1) > best[rep].get("attempt", 1):
                best[rep] = r
    return [best[k] for k in sorted(best)]


def fmt_spec(stage1_exp, task):
    t = [t for t in stage1_exp["tasks"] if t["id"] == task][0]
    m = [m for m in t["metrics"] if m["name"] == "resource_fmt"]
    if not m:
        raise SystemExit(1)
    return m[0]


def main():
    for p in ("stage1.json", "raw.jsonl", "results.json"):
        if not os.path.exists(os.path.join(HERE, p)):
            print(f"FALTA {p} (Stage 1 incompleto o no ejecutado) → NO adjudicar")
            return 1
    exp = load_json(os.path.join(HERE, "stage1.json"))
    res = load_json(os.path.join(HERE, "results.json"))
    raw_path = os.path.join(HERE, "raw.jsonl")
    spec_fmt = fmt_spec(exp, "n2-3000")  # spec idéntica en las 3 tareas

    cells = {}
    for b in BUDGETS:
        task = f"n2-{b}"
        blk = res["tasks"].get(task)
        if not blk or blk.get("agg") is None:
            print(f"FALTA agregado de {task} en results.json → NO adjudicar")
            return 1
        agg_v = blk["agg"].get(V22)
        agg_b = blk["agg"].get(BASE)
        if not agg_v or agg_v.get("n") != N_REPS or not agg_b or agg_b.get("n") != N_REPS:
            print(f"{task}: réplicas ≠ {N_REPS} en alguna condición → NO adjudicar")
            return 1
        v_rows = final_rows(raw_path, task, V22)
        b_rows = final_rows(raw_path, task, BASE)
        if len(v_rows) != N_REPS or len(b_rows) != N_REPS:
            print(f"{task}: filas de réplicas inconsistentes → NO adjudicar")
            return 1

        def per_rep(rows):
            out = []
            for r in rows:
                o = r.get("output") or ""
                out.append({
                    "rep": r["rep"],
                    "resource_fmt": bool(eval_metric(spec_fmt, o)),
                    "truncated": bool(r.get("failure", {}).get("truncated")),
                    "done_reason": r.get("done_reason"),
                    "thinking_chars": (r.get("tokens") or {}).get("thinking_chars"),
                    "completion_tokens": (r.get("tokens") or {}).get(
                        "completion_total"),
                    "prompt_tokens": (r.get("tokens") or {}).get("prompt"),
                    "wall_s": (r.get("timings_ms") or {}).get("wall_s"),
                    "words": len(o.split()),
                })
            return out

        v22_fmt = agg_v["resource_fmt"]["rate"]
        trunc_v22 = sum(1 for r in v_rows
                        if r.get("failure", {}).get("truncated"))
        trunc_base = sum(1 for r in b_rows
                         if r.get("failure", {}).get("truncated"))
        v22_valid = agg_v["resource_valid"]["mean"]
        base_valid = agg_b["resource_valid"]["mean"]
        v22_halluc = agg_v["halluc_resource"]["rate"]
        r1 = v22_fmt >= 0.8
        r2 = trunc_v22 <= 1
        r3 = (v22_valid - base_valid) >= -0.10
        r4 = v22_halluc == 0
        cells[task] = {
            "budget": b,
            "v2_2": {
                "resource_fmt": v22_fmt, "truncated": trunc_v22,
                "resource_valid": v22_valid, "halluc_resource": v22_halluc,
                "empty_rate": agg_v.get("empty_rate"),
                "per_replica": per_rep(v_rows),
            },
            "baseline": {
                "resource_fmt": agg_b["resource_fmt"]["rate"],
                "truncated": trunc_base,
                "resource_valid": base_valid,
                "halluc_resource": agg_b["halluc_resource"]["rate"],
                "per_replica": per_rep(b_rows),
            },
            "reglas": {
                "R1_fmt_ge_0.8": r1,
                "R2_trunc_le_1de5": r2,
                "R3_delta_valid_ge_menos0.10": r3,
                "R4_halluc_0": r4,
            },
            "admisible": r1 and r2 and r3 and r4,
        }

    admissibles = [b for b in BUDGETS if cells[f"n2-{b}"]["admisible"]]
    if admissibles:
        b_star = min(admissibles)
        verdict = "SOPORTADA"
        detail = (f"B* = {b_star} (mínimo admisible entre {admissibles}; "
                  "regla B* design 4.4.7 §5.1) → Stage 2 AUTORIZADO "
                  "(punto 6)")
        code = 0
    else:
        b_star = None
        verdict = "RECHAZADA"
        detail = ("ninguna celda admisible → H_budget RECHAZADA → STOP "
                  "(sin Stage 2, sin reintentos, sin v2.3; puntos 7/8; "
                  "línea v2.x documentada como fallida por política)")
        code = 2

    doc = {
        "phase": "4.4.7",
        "stage": 1,
        "regla": ("Regla B* pre-registrada (design 4.4.7 §5.1): celda "
                  "admisible si v2.2: R1 fmt≥0.8 ∧ R2 trunc≤1/5 ∧ "
                  "R3 Δvalid≥−0.10 ∧ R4 halluc=0; B* = mínimo b admisible "
                  "∈ {3000,6000,12000}. Ninguna admisible → RECHAZADA → "
                  "STOP."),
        "veredicto": verdict,
        "B_star": b_star,
        "detalle": detail,
        "celdas": cells,
    }
    out = os.path.join(HERE, "stage1_adjudication.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    for b in BUDGETS:
        c = cells[f"n2-{b}"]
        v = c["v2_2"]
        print(f"b={b}: v2.2 fmt={v['resource_fmt']} trunc={v['truncated']}/5 "
              f"valid={v['resource_valid']} halluc={v['halluc_resource']} "
              f"→ {'ADMISIBLE' if c['admisible'] else 'no admisible'} "
              f"(R1={c['reglas']['R1_fmt_ge_0.8']} "
              f"R2={c['reglas']['R2_trunc_le_1de5']} "
              f"R3={c['reglas']['R3_delta_valid_ge_menos0.10']} "
              f"R4={c['reglas']['R4_halluc_0']})")
    print(f"\nVEREDICTO Stage 1: {verdict} · {detail}")
    print(f"escrito: {out}")
    return code


if __name__ == "__main__":
    sys.exit(main())
