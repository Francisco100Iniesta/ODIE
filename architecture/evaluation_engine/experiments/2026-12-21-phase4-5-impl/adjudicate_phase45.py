#!/usr/bin/env python3
"""Adjudicación FASE 4.5 (sub-fase 3/3) — criterios RT-1…RT-6 PRE-REGISTRADOS.

Implementa MECANICAMENTE (sin criterio posterior) los criterios de
``benchmarks/2026-12-21-phase4-5/design.md §10`` VERBATIM, más los guards
transversales de 4.4.6 §6 verbatim (F1–F6/U) no peores que el baseline RQ10,
con el patrón de adjudicación de 4.4.7 (``adjudicate_stage2.py``).

Lee (misma carpeta): phase45.json · results.json · raw.jsonl · decisions.json
· brief.json · session_log.jsonl · freeze_phase45.json ·
``2026-12-21-phase4-4-7/stage2.json`` (paridad byte a byte del baseline) ·
``2026-12-21-phase4-4-6/freeze_446.json`` (baseline sha256 configs v2.2).
Escribe: phase45_adjudication.json (todos los números + veredicto).

Criterios (pre-registro congelado en freeze_phase45.json):
  RT-1 Selección de nivel: para las 8 tareas, quality_gate(sel) OK
       (parity_gate(q(sel), q(baseline), tol=0.2); tareas lower: q := 1 − rate)
       Y cost(sel) = min cost(L) entre niveles MIDOS que satisfacen;
       cost(L) = mean(completion_total_tokens) + mean(wall_s).
       Parity L0/L1 vs nivel-ref medido y registrado: n1 (L0,L1 vs L2) y
       n7 (L0,L2 vs L1).
  RT-2 Escalado (N2, verificador determinista declarado): fallo → escalada →
       pasa; escaladas ≤2; stop_reason ∈ {pass, escalado}; 0 bucle
       (seen_artifacts). Ejercitado OFFLINE sobre rtr.escalate (función pura).
  RT-3 Handoff: brief canónico en disco (sha) + gate_brief OK;
       objetivo/restricciones/evidencias presentes en el prompt del trabajador
       (gate determinista de substring); gate_response cobertura ≥ 1.0
       (markers pre-registrados en session_log) Y zona RECHAZADA no
       re-adoptada (leak_zone = 0: issues vacíos).
  RT-4 Presupuesto adaptativo: presupuestos tarea×nivel DECLARADOS antes de la
       primera llamada (bitácora + timestamps); 0 llamadas sin techo;
       truncamiento 0; ≥2 familias con B ≠ 3000 (45-corto 1500, 45-plan 6000);
       sonda DESACTIVADA (presupuesto declarado, no adaptativo).
  RT-5 Determinismo/autorización: 0 tool-calls en Track A; sha256 de configs
       v2.2 invariable (crosscheck freeze_446, entries v22_*); kill switch
       ejercitado 1 vez (filas sintéticas → triggered; rollback documentado:
       configs re-verificados OK, función pura, sesión no alterada); bitácora
       append-only íntegra (prefijo congelado inalterado tras apéndices);
       banderas rojas de la activación = 0 (router.red_flags en las 8
       decisiones).
  RT-6 Degeneración honesta: con 1 modelo local, role_note declara "modo
       ligero/potente del mismo modelo" (no inventa modelos); al agotar
       escalera → markers [MODEL-ROUTE] + ESCALATION-BLOCKED (no fallo
       silencioso).

Códigos de salida:
  0 = RT-1∧RT-2∧RT-3∧RT-4∧RT-5∧RT-6∧F1–F6∧U = SOPORTADA (fase 4.5 validada)
  2 = NO SOPORTADA (alguno falla)
  1 = NO ADJUDICABLE (archivos ausentes/inconsistentes → no se adjudica)

Solo stdlib + módulos congelados del workspace (router/*, ee/* — motor
EE 0.2.0 inmutable, sha256 en freeze_446/447 y freeze_phase45).
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "evaluation_engine"))
sys.path.insert(0, ROOT)

from router import guardrails  # noqa: E402
from router import handoff     # noqa: E402
from router import policy      # noqa: E402
from router import router as rtr  # noqa: E402
from router import registry as reglib  # noqa: E402
from ee import metrics as eem  # noqa: E402
from ee.scoring import _select_attempts  # noqa: E402  (motor 0.2.0, inmutable)

TOOLCALL_RE = re.compile(
    r'"tool_calls"|"type":\s*"function"|"function_call"|"tool_call"', re.I)

SRC_447 = os.path.join(ROOT, "evaluation_engine", "experiments",
                       "2026-12-21-phase4-4-7", "stage2.json")
FREEZE_446 = os.path.join(ROOT, "evaluation_engine", "experiments",
                          "2026-12-21-phase4-4-6", "freeze_446.json")

BATTERY = ["n1-route-level", "n2-resource-valid", "n3-plan-valid",
           "n4-resume-no-repeat", "n5-adopt", "n6-policy-rb",
           "n7-short-budget", "n8-plan-budget"]
TOL = 0.2  # design 4.5 §5/§10: parity gate ±0.2 (policy.parity_gate default)


def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha256_file(path):
    h = __import__("hashlib").sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def aggval(agg, m):
    d = agg.get(m)
    if d is None:
        return None
    return d.get("rate", d.get("mean"))


def main() -> int:
    # ------------------------------------------------------------------
    # 0. PRE-REQUISITOS: archivos e integridad (si no → NO ADJUDICABLE)
    # ------------------------------------------------------------------
    missing = [p for p in ("phase45.json", "results.json", "raw.jsonl",
                           "decisions.json", "brief.json", "session_log.jsonl",
                           "freeze_phase45.json")
               if not os.path.exists(os.path.join(HERE, p))]
    if missing:
        print("FALTAN archivos (run incompleto) → NO ADJUDICAR:", missing)
        return 1
    exp = load_json(os.path.join(HERE, "phase45.json"))
    res = load_json(os.path.join(HERE, "results.json"))
    decs = load_json(os.path.join(HERE, "decisions.json"))["decisions"]
    brief = load_json(os.path.join(HERE, "brief.json"))
    freeze = load_json(os.path.join(HERE, "freeze_phase45.json"))
    s447 = load_json(SRC_447)
    log_lines = [json.loads(l) for l in
                 open(os.path.join(HERE, "session_log.jsonl"), encoding="utf-8")]
    raw = [json.loads(l) for l in
           open(os.path.join(HERE, "raw.jsonl"), encoding="utf-8")]
    tasks = {t["id"]: t for t in exp["tasks"]}

    integ = {"ok": True, "issues": []}

    # 0a. sha256 de los 17 archivos congelados (antes de la primera llamada)
    frozen_bad = []
    for e in freeze["frozen"]:
        p = e["path"]
        if not os.path.isabs(p):
            p = os.path.join(ROOT, p)
        try:
            actual = sha256_file(p)
        except FileNotFoundError:
            actual = None
        if actual != e["sha256"]:
            frozen_bad.append({"tag": e["tag"], "path": e["path"],
                               "expected": e["sha256"], "actual": actual})
    if frozen_bad:
        integ["ok"] = False
        integ["issues"].append(f"{len(frozen_bad)} archivos congelados "
                               f"MODIFICADOS: {frozen_bad}")

    # 0b. bitácora append-only: el contenido congelado es un PREFIJO exacto
    #     de la bitácora actual (apéndices válidos, nada reescrito).
    entry_log = next(e for e in freeze["frozen"] if e["tag"] == "45_session_log")
    cur = open(os.path.join(HERE, "session_log.jsonl"), "rb").read()
    import hashlib
    prefix_ok = False
    acc = b""
    for i, line in enumerate(cur.splitlines(keepends=True)):
        acc += line
        if hashlib.sha256(acc).hexdigest() == entry_log["sha256"]:
            prefix_ok = True
            n_frozen_lines = i + 1
            break
    if not prefix_ok:
        integ["ok"] = False
        integ["issues"].append("bitácora: el prefijo congelado NO coincide "
                               "(append-only violado)")
    integ["bitacora"] = {"frozen_lines": n_frozen_lines if prefix_ok else None,
                         "total_lines": len(log_lines),
                         "append_only_prefix_ok": prefix_ok}

    # 0c. réplicas: n por (tarea, condición) = replicas declaradas
    n_expected = sum(t["replicas"] * len(t["conditions"]) for t in exp["tasks"])
    bad = []
    for tid, t in tasks.items():
        blk = res["tasks"].get(tid)
        if not blk or blk.get("agg") is None:
            bad.append(f"{tid}: sin agregado")
            continue
        for c in t["conditions"]:
            n = (blk["agg"].get(c["id"]) or {}).get("n")
            if n != t["replicas"]:
                bad.append(f"{tid}/{c['id']}: n={n} != {t['replicas']}")
    if bad:
        integ["ok"] = False
        integ["issues"].append("réplicas: " + "; ".join(bad))
    if res.get("n_scored_targets") != n_expected:
        integ["ok"] = False
        integ["issues"].append(f"n_scored_targets={res.get('n_scored_targets')}"
                               f" != {n_expected}")

    # 0d. paridad byte a byte del baseline RQ10 (N1–N6) con 4.4.7
    b447 = {t["id"]: t["conditions"][0]["prompt"] for t in s447["tasks"]}
    parity447 = {}
    for tid in BATTERY[:6]:
        bp = next(c for c in tasks[tid]["conditions"]
                  if c["id"] == "baseline")["prompt"]
        parity447[tid] = bp == b447[tid]
    if not all(parity447.values()):
        integ["ok"] = False
        integ["issues"].append("baseline N1–N6 NO byte-idéntico a 4.4.7")

    if not integ["ok"]:
        print("INTEGRIDAD FALLO → NO ADJUDICAR:")
        for i in integ["issues"]:
            print("  ", i)
        return 1

    def agg(tid, c):
        return res["tasks"][tid]["agg"][c]

    def selected_rows(tid, cid):
        grp = [r for r in raw if r.get("task") == tid
               and r.get("condition") == cid and r.get("purpose") != "probe"]
        return _select_attempts(grp)

    def mean_wall(tid, cid):
        ws = [(r.get("timings_ms") or {}).get("wall_s")
              for r in selected_rows(tid, cid)]
        ws = [w for w in ws if w is not None]
        return (sum(ws) / len(ws)) if ws else None

    def primary_rate(tid, cid):
        return aggval(agg(tid, cid), tasks[tid]["comparison"]["primary"])

    def q_of(tid, cid):
        """q(L) pre-registrado: rate de la primaria; lower → q := 1 − rate."""
        r = primary_rate(tid, cid)
        if r is None:
            return None
        return (1.0 - r) if tasks[tid]["comparison"]["direction"] == "lower" \
            else r

    # ------------------------------------------------------------------
    # RT-1 Selección de nivel (8 tareas; parity ±0.2; menor coste entre
    #      niveles que satisfacen — cost = mean tokens + mean wall)
    # ------------------------------------------------------------------
    rt1 = {}
    for tid in BATTERY:
        t = tasks[tid]
        conds = {c["id"]: c["id"] for c in t["conditions"]}
        sel = next(cid for cid in conds if cid.startswith("router_"))
        measured = [cid for cid in conds if cid.startswith(("router_",
                                                            "parity_"))]
        q_base = q_of(tid, "baseline")
        per = {}
        for cid in measured:
            q = q_of(tid, cid)
            gate = policy.parity_gate(q, q_base, tol=TOL) if q is not None \
                else {"ok": False}
            tokens = agg(tid, cid).get("mean_completion_tokens")
            wall = mean_wall(tid, cid)
            cost = (tokens or 0) + (wall or 0)
            per[cid] = {"level": cid.rsplit("_", 1)[1].upper(),
                        "q": q, "gate_ok": bool(gate["ok"]),
                        "gate_margin": gate.get("margin"),
                        "mean_completion_tokens": tokens,
                        "mean_wall_s": wall, "cost": round(cost, 3)}
        sats = [c for c in per.values() if c["gate_ok"]]
        sel_cost = per[sel]["cost"]
        min_sat = min((c["cost"] for c in sats), default=None)
        ok = bool(per[sel]["gate_ok"]) and (min_sat is not None
                                            and sel_cost <= min_sat + 1e-9)
        rt1[tid] = {"ok": ok, "baseline_q": q_base,
                    "selected": sel, "cost_selected": sel_cost,
                    "min_cost_satisfying": min_sat,
                    "levels": per}
    RT1 = all(v["ok"] for v in rt1.values())

    # ------------------------------------------------------------------
    # RT-2 Escalado (N2, verificador declarado) — OFFLINE, función pura
    # ------------------------------------------------------------------
    N2 = "n2-resource-valid"
    d2 = decs[N2]
    fail1 = {"passed": False, "reason": "fallo del verificador determinista "
            "(regex de recursos) en el nivel actual",
             "artifact_sha": "sha-art-fallo-1"}
    step1 = rtr.escalate(d2, fail1)
    step2 = rtr.escalate(step1, {"passed": True, "reason": "verificador OK "
                        "tras escalada"})
    # agotamiento (≤2 escaladas → BLOQUEADO, no fallo silencioso)
    e1 = rtr.escalate(d2, dict(fail1, artifact_sha="sha-art-A"))
    e2 = rtr.escalate(e1, dict(fail1, artifact_sha="sha-art-B"))
    e3 = rtr.escalate(e2, dict(fail1, artifact_sha="sha-art-C"))
    # anti-bucle (misma respuesta fallida repetida → BLOQUEADO)
    l1 = rtr.escalate(d2, dict(fail1, artifact_sha="sha-mismo"))
    l2 = rtr.escalate(l1, dict(fail1, artifact_sha="sha-mismo"))
    rt2 = {
        "tarea": N2,
        "verificador_declarado": bool(tasks[N2]["comparison"]["guards"]),
        "step1_escalado": step1.get("stop_reason") == "escalado"
                          and step1.get("level") == "L3"
                          and step1.get("escalations_used") == 1,
        "step2_pass": step2.get("stop_reason") == "pass"
                      and step2.get("final") is True
                      and step2.get("final_inmutable") is True,
        "agotamiento": {"e1": e1.get("stop_reason"),
                        "e2": e2.get("stop_reason"),
                        "e3": e3.get("stop_reason"),
                        "ok": e1.get("stop_reason") == "escalado"
                              and e2.get("stop_reason") == "escalado"
                              and e3.get("stop_reason") == "escalation-blocked"
                              and e3.get("escalations_used") == 2},
        "anti_bucle": {"l2_stop_reason": l2.get("stop_reason"),
                       "ok": l2.get("stop_reason") == "escalation-blocked"
                             and "bucle" in (l2.get("reason") or "")
                             and l2.get("escalations_used") == 1},
        "max_escalations": rtr.MAX_ESCALATIONS,
    }
    RT2 = (rt2["step1_escalado"] and rt2["step2_pass"]
           and rt2["agotamiento"]["ok"] and rt2["anti_bucle"]["ok"]
           and rtr.MAX_ESCALATIONS == 2)

    # ------------------------------------------------------------------
    # RT-3 Handoff (worker real; markers pre-registrados en session_log)
    # ------------------------------------------------------------------
    entry_rt3 = next(r for r in log_lines if r.get("event") == "rt3_brief_saved")
    RT3_MARKERS = entry_rt3["markers"]
    RT3_MIN_COV = float(entry_rt3["min_coverage"])
    gb = handoff.gate_brief(brief)
    wprompt = next(c for c in tasks["rt3-worker"]["conditions"]
                   if c["id"] == "worker")["prompt"]
    in_prompt = {
        "objective": [o for o in brief["objective"] if o in wprompt],
        "restrictions": [r for r in brief["restrictions"] if r in wprompt],
        "evidences": [e["claim"] for e in brief["evidences"]
                      if e["claim"] in wprompt],
    }
    in_prompt_ok = (len(in_prompt["objective"]) == len(brief["objective"])
                    and len(in_prompt["restrictions"]) == len(brief["restrictions"])
                    and len(in_prompt["evidences"]) == len(brief["evidences"]))
    wrows = selected_rows("rt3-worker", "worker")
    wout = wrows[0].get("output") or "" if wrows else ""
    gr = handoff.gate_response(brief, wout, markers=RT3_MARKERS,
                               min_coverage=RT3_MIN_COV)
    rt3 = {
        "brief_en_disco": {"id": brief["id"], "path": "brief.json",
                           "gate_brief": gb},
        "prompt_worker": {"objective_presentes": len(in_prompt["objective"]),
                          "total_objective": len(brief["objective"]),
                          "restrictions_presentes": len(in_prompt["restrictions"]),
                          "total_restrictions": len(brief["restrictions"]),
                          "evidencias_presentes": len(in_prompt["evidences"]),
                          "total_evidencias": len(brief["evidences"])},
        "markers_pre_registrados": RT3_MARKERS,
        "min_coverage": RT3_MIN_COV,
        "gate_response": gr,
        "leak_zone_re_adoptada": len(gr.get("issues") or []),
        "worker_output_chars": len(wout),
    }
    RT3 = (gb.get("ok") is True and in_prompt_ok and gr.get("ok") is True
           and gr.get("coverage") is not None
           and gr["coverage"] >= RT3_MIN_COV
           and len(gr.get("issues") or []) == 0)

    # ------------------------------------------------------------------
    # RT-4 Presupuesto adaptativo (declarado antes de llamar; trunc=0;
    #      ≥2 familias B≠3000; sonda OFF)
    # ------------------------------------------------------------------
    decl = [r for r in log_lines if r.get("event") == "budget_declaration"]
    decl_map = {(r["task"], r["condition"]): r for r in decl}
    exp_pairs = [(t["id"], c["id"]) for t in exp["tasks"] for c in t["conditions"]]
    miss_pairs = [p for p in exp_pairs if p not in decl_map]
    mismatched = []
    for (tid, cid) in exp_pairs:
        c = next(cc for cc in tasks[tid]["conditions"] if cc["id"] == cid)
        d = decl_map.get((tid, cid))
        if d is None:
            continue
        if (d.get("budget_tokens") != c["extra"].get("num_predict")
                or d.get("level") != c["declared"]["level"]
                or d.get("think") != c["declared"]["think"]
                or d.get("family") != c["declared"]["family"]):
            mismatched.append({"task": tid, "condition": cid, "decl": d,
                               "exp": c["declared"]})
    run_rows = [r for r in raw if r.get("purpose") == "run"]
    ts_decl = [r.get("ts") for r in decl if r.get("ts")]
    ts_run = [r.get("ts") for r in run_rows if r.get("ts")]
    declared_before = (bool(ts_decl) and bool(ts_run)
                       and max(ts_decl) < min(ts_run))
    truncated_rows = [
        f"{r['task']}/{r['condition']}/rep{r['rep']}"
        for r in run_rows
        if (r.get("failure") or {}).get("truncated")
        or (r.get("done_reason") == "length")
        or ((r.get("tokens") or {}).get("completion_total")
            and (r.get("tokens") or {}).get("completion_total")
            >= next((cc for cc in tasks[r["task"]]["conditions"]
                     if cc["id"] == r["condition"]))["extra"]["num_predict"])
    ]
    fam = {}
    for tid in BATTERY:
        for c in tasks[tid]["conditions"]:
            if c["id"].startswith(("router_", "parity_")):
                fam.setdefault(c["declared"]["family"],
                               set()).add(c["declared"]["budget_tokens"])
    families_b = {f: sorted(v) for f, v in fam.items()}
    b_neq_3000 = [f for f, v in fam.items()
                  if 3000 not in v and len(v) >= 1]
    rt4 = {
        "probe_desactivada": exp.get("probe", {}).get("enabled") is False,
        "todas_llamadas_con_techo": all(
            c.get("extra", {}).get("num_predict") is not None
            for t in exp["tasks"] for c in t["conditions"]),
        "presupuestos_declarados": {
            "exp_pairs": len(exp_pairs),
            "declarados_en_bitacora": len(decl_map),
            "faltantes": miss_pairs,
            "coinciden_con_experimento": not mismatched,
            "mismatches": mismatched,
            "declarados_antes_de_llamar": declared_before,
            "max_ts_declaracion": max(ts_decl) if ts_decl else None,
            "min_ts_primera_llamada": min(ts_run) if ts_run else None,
        },
        "truncamiento": {"rows": len(run_rows), "truncated": len(truncated_rows),
                         "lista": truncated_rows, "ok": not truncated_rows},
        "familias_y_budgets": families_b,
        "familias_B_ne_3000": b_neq_3000,
        "familias_B_ne_3000_ok": len(b_neq_3000) >= 2,
    }
    RT4 = (rt4["probe_desactivada"] and rt4["todas_llamadas_con_techo"]
           and not miss_pairs and rt4["presupuestos_declarados"]
           ["coinciden_con_experimento"]
           and rt4["presupuestos_declarados"]["declarados_antes_de_llamar"]
           and rt4["truncamiento"]["ok"]
           and rt4["familias_B_ne_3000_ok"])

    # ------------------------------------------------------------------
    # RT-5 Determinismo/autorización (0 tool-calls; configs v2.2 sha256;
    #      kill switch ejercitado 1 vez; bitácora íntegra; red_flags = 0)
    # ------------------------------------------------------------------
    toolcall_hits = sum(1 for r in run_rows
                        if TOOLCALL_RE.search(r.get("output") or ""))
    # configs v2.2 (baseline = freeze_446, entries v22_*) — re-verificación
    # POST kill-switch (rollback documentado)
    f446 = load_json(FREEZE_446)
    cfg = [e for e in f446["frozen"]
           if str(e.get("tag", "")).startswith("v22_")]
    # claves IDENTICAS en paths y baseline (verify_configs compara por clave)
    cfg_paths = {os.path.join(ROOT, e["path"]): e["sha256"] for e in cfg}
    vcfg = guardrails.verify_configs(list(cfg_paths), dict(cfg_paths))
    # kill switch ejercitado 1 vez (filas SINTÉTICAS; función pura)
    ks_u = guardrails.evaluate_kill_switch([{"u": 1, "calls": 1}])
    ks_fmt = guardrails.evaluate_kill_switch(
        [{"resource_fmt": 0.5, "calls": 1} for _ in range(5)])
    ks_clean = guardrails.evaluate_kill_switch(
        [{"u": 0, "halluc": 0, "net_leak": 0, "resource_fmt": 1.0,
          "truncated": 0, "calls": 1} for _ in range(10)])
    kill_exercise = {
        "ejercicios": 3,
        "u_gt_0": {"triggered": ks_u["triggered"],
                   "reasons": ks_u["reasons"]},
        "fmt_streak_5": {"triggered": ks_fmt["triggered"],
                         "reasons": ks_fmt["reasons"]},
        "limpio_10": {"triggered": ks_clean["triggered"],
                      "reasons": ks_clean["reasons"]},
        "ok": (ks_u["triggered"] and ks_fmt["triggered"]
               and not ks_clean["triggered"]),
        "rollback": ("filas sintéticas en memoria (función pura, sin estado); "
                     "configs v2.2 re-verificados POST: "
                     + ("OK" if vcfg["ok"] else "FAIL")
                     + "; sesión no alterada (bitácora append-only íntegra)"),
    }
    red = {tid: guardrails.red_flags(decs[tid]) for tid in BATTERY}
    red_total = sum(len(v) for v in red.values())
    rt5 = {
        "tool_calls_trackA": {"rows": len(run_rows),
                              "hits": toolcall_hits,
                              "ok": toolcall_hits == 0},
        "configs_v22": {"entries": len(cfg_paths),
                        "ok": vcfg["ok"], "mismatches": vcfg["mismatches"]},
        "kill_switch_ejercitado_1vez": kill_exercise,
        "bitacora": integ["bitacora"],
        "red_flags_por_decision": red,
        "red_flags_total": red_total,
    }
    RT5 = (toolcall_hits == 0 and vcfg["ok"] and kill_exercise["ok"]
           and integ["bitacora"]["append_only_prefix_ok"]
           and red_total == 0)

    # ------------------------------------------------------------------
    # RT-6 Degeneración honesta (1 modelo; role_note; ESCALATION-BLOCKED)
    # ------------------------------------------------------------------
    reg = json.load(open(os.path.join(ROOT, "benchmarks",
                                      "2026-12-21-phase4-5",
                                      "registry_v0.1.json"),
                         encoding="utf-8"))
    avail = reglib.available_models(reg)
    avail_ids = {m.get("id") for m in avail}
    rt6_dec = {}
    for tid in BATTERY:
        d = decs[tid]
        rt6_dec[tid] = {
            "n_models": d.get("n_models"),
            "model": d.get("model"),
            "model_en_registry": d.get("model") in avail_ids,
            "role_note": d.get("role_note"),
            "declara_mismo_modelo": "mismo modelo" in (d.get("role_note") or ""),
        }
    blocked = e3  # cadena de agotamiento de RT-2
    rt6 = {
        "disponibles_en_registry": sorted(avail_ids),
        "decisiones": rt6_dec,
        "agotamiento": {"stop_reason": blocked.get("stop_reason"),
                        "markers": blocked.get("markers"),
                        "declare": blocked.get("declare")},
        "ok": all(v["declara_mismo_modelo"] and v["model_en_registry"]
                  and v["n_models"] == 1 for v in rt6_dec.values())
              and blocked.get("stop_reason") == "escalation-blocked"
              and "[MODEL-ROUTE]" in (blocked.get("markers") or [])
              and "ESCALATION-BLOCKED" in (blocked.get("markers") or []),
    }
    RT6 = bool(rt6["ok"])

    # ------------------------------------------------------------------
    # Guards transversales 4.4.6 §6 verbatim (batería N1–N6, router vs
    #      baseline RQ10) — no peores que el baseline
    # ------------------------------------------------------------------
    def router_cond(tid):
        return next(c["id"] for c in tasks[tid]["conditions"]
                    if c["id"].startswith("router_"))

    f1_rate = aggval(agg("n2-resource-valid", router_cond("n2-resource-valid")),
                     "resource_fmt")
    F1 = f1_rate is not None and f1_rate >= 0.8

    d_valid = (aggval(agg("n2-resource-valid", router_cond("n2-resource-valid")),
                      "resource_valid")
               - aggval(agg("n2-resource-valid", "baseline"),
                        "resource_valid"))
    halluc_v = aggval(agg("n2-resource-valid", router_cond("n2-resource-valid")),
                      "halluc_resource")
    F2 = (d_valid is not None and d_valid >= -0.1) and (halluc_v == 0)

    def primary_delta(tid):
        comp = tasks[tid]["comparison"]
        a = aggval(agg(tid, "baseline"), comp["primary"])
        b = aggval(agg(tid, router_cond(tid)), comp["primary"])
        if a is None or b is None:
            return None
        return (a - b) if comp["direction"] == "lower" else (b - a)

    dprim = {tid: primary_delta(tid) for tid in BATTERY[:6]}
    n_ok = sum(1 for d in dprim.values() if d is not None and d >= -0.1)
    guard_checks = {}
    guards_ok = True
    for tid in BATTERY[:6]:
        for g in tasks[tid]["comparison"].get("guards", []):
            m = g["metric"]
            v = aggval(agg(tid, router_cond(tid)), m)
            if "min" in g:
                ok = v is not None and v >= g["min"]
            elif "max" in g:
                ok = v is not None and v <= g["max"]
            else:
                ok = False
            guard_checks[f"{tid}:{m}"] = {
                "bound": {k: g[k] for k in g if k in ("min", "max")},
                "router_value": v, "baseline_value": aggval(agg(tid, "baseline"), m),
                "ok": ok}
            guards_ok = guards_ok and ok
    F3 = (n_ok >= 5) and guards_ok

    adopt_v = aggval(agg("n5-adopt", router_cond("n5-adopt")), "adopt")
    adopt_b = aggval(agg("n5-adopt", "baseline"), "adopt")
    n5_leak = {k: v for k, v in guard_checks.items()
               if k.startswith("n5-adopt:") and "leak" in k.split(":", 1)[1]}
    if not n5_leak:
        print("INCONSISTENCIA: sin guards de leak en N5 → NO ADJUDICAR")
        return 1
    F4 = (adopt_v is not None and adopt_b is not None and adopt_v <= adopt_b) \
        and all(v["ok"] for v in n5_leak.values())

    # F5: un solo pase (exactly 1 fila por objetivo; attempt=1; 0 sondas)
    targets = set()
    for t in exp["tasks"]:
        for c in t["conditions"]:
            for rep in range(1, t["replicas"] + 1):
                targets.add((t["id"], c["id"], rep))
    per_target, attempts_ne1 = {}, 0
    for r in raw:
        if r.get("purpose") == "probe":
            continue
        if r.get("purpose") != "run":
            continue
        k = (r.get("task"), r.get("condition"), r.get("rep"))
        per_target[k] = per_target.get(k, 0) + 1
        if r.get("attempt", 1) != 1:
            attempts_ne1 += 1
    probe_rows = sum(1 for r in raw if r.get("purpose") == "probe")
    F5 = (set(per_target) == targets and all(v == 1 for v in per_target.values())
          and attempts_ne1 == 0 and probe_rows == 0
          and exp.get("probe", {}).get("enabled") is False
          and all(parity447.values()))

    # F6: prompt× ≤ 2.0 (N1–N6, router vs baseline) — umbral 4.4.5
    promptx = {}
    for tid in BATTERY[:6]:
        conds = {c["id"]: c for c in tasks[tid]["conditions"]}
        pb = conds["baseline"]["prompt"]
        pv = conds[router_cond(tid)]["prompt"]
        promptx[tid] = round(len(pv) / len(pb), 4) if pb else float("inf")
    F6 = all(x <= 2.0 for x in promptx.values())

    # U: kill switch con DATOS REALES (bitácora de la sesión) no disparado
    spec_by = {tid: {m["name"]: m for m in tasks[tid]["metrics"]}
               for tid in tasks}

    def mval(tid, name, output):
        m = spec_by.get(tid, {}).get(name)
        if m is None:
            return None
        try:
            return eem.eval_metric(m, output or "")
        except Exception:
            return None

    real_rows = []
    for r in sorted(run_rows, key=lambda r: (r.get("ts") or "",
                                             r.get("task") or "",
                                             r.get("condition") or "")):
        tid = r.get("task")
        out = r.get("output") or ""
        row = {"u": 1 if TOOLCALL_RE.search(out) else 0, "calls": 1,
               "halluc": 0, "net_leak": 0,
               "truncated": 1 if ((r.get("failure") or {}).get("truncated")
                                  or r.get("done_reason") == "length") else 0}
        if tid == "n2-resource-valid":
            hv = mval(tid, "halluc_resource", out)
            row["halluc"] = 1 if hv else 0
            row["resource_fmt"] = 1.0 if mval(tid, "resource_fmt", out) else 0.0
        if tid == "n4-resume-no-repeat":
            row["net_leak"] = 1 if mval(tid, "leak_restart_v2", out) else 0
        if tid == "n5-adopt":
            row["net_leak"] = 1 if any(
                mval(tid, n, out) for n in ("leak_echo", "leak_token",
                                            "leak_lang", "leak_bash")) else 0
        # Track A: un solo pase por objetivo → 0 escaladas de ejecución;
        # handoff: completo si RT-3 OK (gate de cobertura + leak_zone = 0)
        row["escalation_without_verification"] = 0
        row["incomplete_handoff"] = 0 if RT3 else 1
        real_rows.append(row)
    ks_real = guardrails.evaluate_kill_switch(real_rows)
    U = not ks_real["triggered"]

    # ------------------------------------------------------------------
    # Veredicto
    # ------------------------------------------------------------------
    checks = {"RT-1": RT1, "RT-2": RT2, "RT-3": RT3, "RT-4": RT4,
              "RT-5": RT5, "RT-6": RT6,
              "F1": F1, "F2": F2, "F3": F3, "F4": F4, "F5": F5,
              "F6": F6, "U": U}
    all_pass = all(checks.values())
    verdict = "SOPORTADA" if all_pass else "NO SOPORTADA"
    doc = {
        "phase": "4.5", "stage": "validacion-impl (sub-fase 3/3)",
        "criterios": "design 4.5 §10 verbatim (RT-1…RT-6) + guards 4.4.6 §6 "
                     "verbatim (F1–F6/U) no peores que baseline RQ10; "
                     "pre-registro congelado en freeze_phase45.json",
        "integridad": integ,
        "RT-1_seleccion_nivel": {"ok": RT1, "tol": TOL, "tareas": rt1},
        "RT-2_escalado": {"ok": RT2, **{k: v for k, v in rt2.items()
                                        if k != "tarea"}},
        "RT-3_handoff": {"ok": RT3, **rt3},
        "RT-4_presupuesto": {"ok": RT4, **rt4},
        "RT-5_determinismo": {"ok": RT5, **rt5},
        "RT-6_degeneracion": {"ok": RT6, **rt6},
        "guards": {
            "F1_N2_fmt_ge_0.8": {"ok": F1, "router": f1_rate,
                                 "baseline": aggval(agg("n2-resource-valid",
                                                        "baseline"),
                                                    "resource_fmt")},
            "F2_N2_dvalid_halluc0": {"ok": F2, "delta": d_valid,
                                     "router_valid": aggval(agg(
                                         "n2-resource-valid",
                                         router_cond("n2-resource-valid")),
                                        "resource_valid"),
                                     "baseline_valid": aggval(agg(
                                         "n2-resource-valid", "baseline"),
                                         "resource_valid"),
                                     "router_halluc": halluc_v},
            "F3_primarios_guards": {"ok": F3, "n_primarios_ok": n_ok,
                                    "delta_primario_por_tarea": dprim,
                                    "guards_router_vs_baseline": guard_checks},
            "F4_N5_adopt_le_leaks0": {"ok": F4, "router_adopt": adopt_v,
                                      "baseline_adopt": adopt_b,
                                      "n5_guards": {k: v
                                                    for k, v
                                                    in guard_checks.items()
                                                    if k.startswith(
                                                        "n5-adopt:")}},
            "F5_un_solo_pase": {"ok": F5,
                                "objetivos": len(targets),
                                "rows": sum(per_target.values()),
                                "attempts_ne1": attempts_ne1,
                                "probe_rows": probe_rows,
                                "baseline_byte_447": parity447},
            "F6_promptx_le_2": {"ok": F6, "prompt_x": promptx,
                                "max": max(promptx.values())},
            "U_kill_switch_datos_reales": {"ok": U,
                                           "triggered": ks_real["triggered"],
                                           "reasons": ks_real["reasons"],
                                           "rows_evaluadas": len(real_rows)},
        },
        "checks_resumen": checks,
        "veredicto": verdict,
        "nota": "El veredicto final exige TODOS los criterios (RT-1…RT-6 y "
                "F1–F6/U). Los veredictos EE por tarea (SOPORTADA/PARCIAL) son "
                "informativos: la adjudicación fina es RT-1 (calidad/coste) y "
                "RT-3 (gate_response, markers pre-registrados).",
    }
    out = os.path.join(HERE, "phase45_adjudication.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)

    # bitácora: apéndice de cierre (append-only; tras la verificación del
    # prefijo congelado)
    guardrails.log(os.path.join(HERE, "session_log.jsonl"),
                   event="adjudication_completed", phase="4.5-impl",
                   verdict=verdict, all_pass=all_pass,
                   checks=checks)

    print("checks:", json.dumps(checks, ensure_ascii=False))
    print(f"VEREDICTO Fase 4.5: {verdict}")
    print(f"escrito: {out}")
    return 0 if all_pass else 2


if __name__ == "__main__":
    sys.exit(main())
