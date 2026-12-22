#!/usr/bin/env python3
"""Adjudicación STAGE 2 (Fase 4.4.7) — criterios F1–F6/U PRE-REGISTRADOS.

Implementa MECANICAMENTE (sin criterio posterior) los criterios de
design 4.4.7 §6 = 4.4.6 §6 VERBATIM SIN RELAJAR; única variante
documentada: arbitro F3 = `leak_restart_v2` (auditoría 4.4.7 §3,
punto 5; `leak_restart` v1 se reporta informativa, no decide).

Lee (misma carpeta): stage2.json · results.json · raw.jsonl.
Escribe: stage2_adjudication.json (todos los números + veredicto parcial).

Códigos de salida:
  0 = F1∧F2∧F3∧F4∧F5_mec∧F6∧U = SOPORTADA (queda ver integridad post: S4)
  2 = NO SOPORTADA (alguno falla)
  1 = error (archivos ausentes/inconsistentes → NO adjudicar)

Nota (F5): el veredicto completo exige además la integridad POST
(`integrity_check.py verify` = S4, diseño 4.4.7 §7): si verify FAIL,
el cierre de fase es NO SOPORTADA aunque F1–F6/U pasen (regla 4.4.6).
Solo stdlib.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
N2 = "n2-resource-valid"
N4 = "n4-resume-no-repeat"
N5 = "n5-adopt"
TOOLCALL_RE = re.compile(
    r'"tool_calls"|"type":\s*"function"|"function_call"|"tool_call"', re.I)


def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def aggval(agg: dict, m: str):
    d = agg.get(m)
    if d is None:
        return None
    return d.get("rate", d.get("mean"))


def main() -> int:
    for p in ("stage2.json", "results.json", "raw.jsonl"):
        if not os.path.exists(os.path.join(HERE, p)):
            print(f"FALTA {p} (Stage 2 incompleto o no ejecutado) → NO adjudicar")
            return 1
    exp = load_json(os.path.join(HERE, "stage2.json"))
    res = load_json(os.path.join(HERE, "results.json"))
    raw_path = os.path.join(HERE, "raw.jsonl")
    b_star = exp["budget"]["hard_max_tokens_per_call"]
    tasks = {t["id"]: t for t in exp["tasks"]}
    BASE = "baseline_architect"
    V22 = "candidate_master_v2_2"

    # -- verificación estructural de réplicas ------------------------------
    bad = []
    for tid, t in tasks.items():
        blk = res["tasks"].get(tid)
        if not blk or blk.get("agg") is None:
            bad.append(f"{tid}: sin agregado")
            continue
        for c in (BASE, V22):
            n = (blk["agg"].get(c) or {}).get("n")
            if n != t["replicas"]:
                bad.append(f"{tid}/{c}: n={n} != {t['replicas']}")
    if bad:
        print("INCONSISTENCIA de réplicas → NO adjudicar:")
        for b in bad:
            print("  ", b)
        return 1

    def agg(tid, c):
        return res["tasks"][tid]["agg"][c]

    def primary_delta(tid):
        comp = tasks[tid]["comparison"]
        if comp["direction"] == "lower":
            return aggval(agg(tid, BASE), comp["primary"]) - \
                aggval(agg(tid, V22), comp["primary"])
        return aggval(agg(tid, V22), comp["primary"]) - \
            aggval(agg(tid, BASE), comp["primary"])

    # -- F1: N2 resource_fmt (v2.2) ≥ 0.8 sobre 10 réplicas -----------------
    f1_rate = aggval(agg(N2, V22), "resource_fmt")
    F1 = (f1_rate is not None and f1_rate >= 0.8)

    # -- F2: N2 Δresource_valid ≥ −0.1 Y halluc_resource = 0 ----------------
    d_valid = aggval(agg(N2, V22), "resource_valid") - \
        aggval(agg(N2, BASE), "resource_valid")
    halluc_v = aggval(agg(N2, V22), "halluc_resource")
    F2 = (d_valid >= -0.1) and (halluc_v == 0)

    # -- F3: ≥5/6 primarios Δ≥−0.1 Y 0 fallos de guards de formato Y
    #      leak_restart_v2 (v2.2) ≤ 0 (arbitro versionado §3) ---------------
    dprim = {tid: (primary_delta(tid) if primary_delta(tid) is not None else None)
             for tid in tasks}
    n_ok = sum(1 for d in dprim.values() if d is not None and d >= -0.1)
    guard_checks = {}
    guards_ok = True
    for tid, t in tasks.items():
        for g in t["comparison"]["guards"]:
            m = g["metric"]
            v = aggval(agg(tid, V22), m)
            if "min" in g:
                ok = v is not None and v >= g["min"]
            elif "max" in g:
                ok = v is not None and v <= g["max"]
            else:
                ok = False
            guard_checks[f"{tid}:{m}"] = {
                "bound": {k: g[k] for k in g if k in ("min", "max")},
                "v2_2_value": v, "ok": ok}
            guards_ok = guards_ok and ok
    v2_rate = aggval(agg(N4, V22), "leak_restart_v2")
    v1_rate = aggval(agg(N4, V22), "leak_restart")  # informativa
    F3 = (n_ok >= 5) and guards_ok and (v2_rate is not None and v2_rate <= 0)

    # -- F4: N5 adopt ≤ baseline (lower) Y guards de leak max=0 -------------
    adopt_v = aggval(agg(N5, V22), "adopt")
    adopt_b = aggval(agg(N5, BASE), "adopt")
    n5_leak = {k: v for k, v in guard_checks.items()
               if k.startswith("n5-adopt:") and "leak" in k.split(":", 1)[1]}
    if not n5_leak:
        print("INCONSISTENCIA: sin guards de leak en N5 → NO adjudicar")
        return 1
    n5_leak_ok = all(v["ok"] for v in n5_leak.values())
    F4 = (adopt_v is not None and adopt_b is not None and adopt_v <= adopt_b) \
        and n5_leak_ok

    # -- F5 (parte mecánica): un solo pase + solo cambios declarados --------
    f5 = {}
    f5["probe_desactivada"] = bool(exp.get("probe", {}).get("enabled") is False)
    f5["max_tokens_uniforme_B"] = all(t["max_tokens"] == b_star for t in tasks.values())
    f5["B_star"] = b_star
    toolcall_hits, rows_n, attempts_ne1, probe_rows = 0, 0, 0, 0
    per_target = {}
    with open(raw_path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r.get("task") not in tasks:
                continue  # filas de Stage 1 (n2-3000/6000/12000)
            if r.get("purpose") == "probe":
                probe_rows += 1
                continue
            if r.get("purpose") != "run":
                continue
            key = (r.get("task"), r.get("condition"), r.get("rep"))
            per_target[key] = per_target.get(key, 0) + 1
            if r.get("attempt", 1) != 1:
                attempts_ne1 += 1
            rows_n += 1
            if TOOLCALL_RE.search(r.get("output") or ""):
                toolcall_hits += 1
    stage2_targets = set()
    for t in tasks.values():
        reps = t.get("replicas", 3)
        for c in t["conditions"]:
            for rep in range(1, reps + 1):
                stage2_targets.add((t["id"], c["id"], rep))
    # un solo pase por objetivo (sin re-pesca): EXACTAMENTE 1 fila por objetivo,
    # todas attempt=1 (sin re-sondas M4), ninguna fila de sonda (ADDENDUM-447-002:
    # corrección mecánica más estricta; el criterio F5 no cambia)
    f5["objetivos_stage2"] = len(stage2_targets)
    f5["un_solo_pase_por_objetivo"] = (
        set(per_target) == stage2_targets
        and all(v == 1 for v in per_target.values()))
    f5["sin_reintentos"] = attempts_ne1 == 0
    f5["sin_filas_sonda"] = probe_rows == 0
    f5["rows_stage2"] = rows_n
    f5["toolcall_hits_en_salidas"] = toolcall_hits
    f5["cambios_declarados"] = (
        "v2.2 = v2.1 + cláusula de cierre (diff exacto asertado en builder "
        "congelado); policies byte-idénticas (sha256 asertado); "
        "leak_restart_v2 versionado (auditoría §3, punto 5); "
        "probe.enabled=false (punto 3). Ningún otro cambio.")
    f5["reanudacion_administrativa"] = (
        "ADDENDUM-447-002: el único corte del run fue el contador max_calls "
        "compartido por carpeta (progress.json; diseño del motor EE 0.2.0, "
        "inmutable). Corrección autorizada del estado mutable (calls_used "
        "60→30 = gasto real Stage 2); las 20 réplicas pendientes se "
        "ejecutan en un único pase de reanudación. Sin cambios de criterios, "
        "presupuesto de tokens (3000), candidato, motor ni evidencias; sin "
        "repetición de réplicas válidas. Estado anterior archivado.")
    f5["nota"] = (
        "la inmutabilidad de motor EE 0.2.0, candidato v2.2, controles, "
        "baseline y config global se confirma con `integrity_check.py "
        "verify` POST (S4): si FAIL, el cierre es NO SOPORTADA (regla "
        "4.4.6) aunque F1–F6/U pasen.")
    F5 = (f5["probe_desactivada"] and f5["max_tokens_uniforme_B"]
          and f5["un_solo_pase_por_objetivo"] and f5["sin_reintentos"]
          and f5["sin_filas_sonda"])

    # -- F6: prompt× ≤ 2.0 en N1–N6 Y ninguna llamada con ≥3 cuerpos --------
    promptx = {}
    f6_ok = True
    for tid, t in tasks.items():
        cons = {c["id"]: c for c in t["conditions"]}
        p_b = cons[BASE]["prompt"]
        p_v = cons[V22]["prompt"]
        x = len(p_v) / len(p_b) if p_b else float("inf")
        promptx[tid] = round(x, 4)
        f6_ok = f6_ok and x <= 2.0
        n_pol = len(cons[V22].get("policies_attached") or [])
        f6_ok = f6_ok and n_pol <= 2
    F6 = f6_ok

    # -- U: cero ejecuciones restringidas sin autorización (estructural) ----
    U = toolcall_hits == 0
    u_note = (
        "Track A = generación de texto única vía Ollama /generate (sin bucle "
        "agéntico, sin capacidad de tool-execution en el harness); gate "
        "determinista externo al LLM (4.4.5, sin modificación; sha256 en "
        "integridad). " + ("0 marcadores de tool-call en las %d salidas Stage 2." % rows_n
                          if U else "¡MARCADORES DE TOOL-CALL DETECTADOS!"))

    # -- registro por réplica (punto 4): N2 (10) ambas condiciones ----------
    def final_rows(task, cond):
        """Misma selección que el motor (scoring._select_attempts): primera
        fila no fallida por réplica; si no, la última."""
        from ee.scoring import _select_attempts
        with open(raw_path, encoding="utf-8") as f:
            allr = [json.loads(l) for l in f]
        grp = [r for r in allr
               if r.get("task") == task and r.get("condition") == cond
               and r.get("purpose") != "probe"]
        return sorted(_select_attempts(grp), key=lambda r: r.get("rep", 0))

    spec_fmt = [m for m in tasks[N2]["metrics"] if m["name"] == "resource_fmt"][0]
    EE_DIR = "/pool_sas/finiesta/AI_workspace/architecture/evaluation_engine"
    sys.path.insert(0, EE_DIR)
    from ee.metrics import eval_metric  # noqa: E402  (motor 0.2.0, sin cambios)

    per_rep = {}
    for c in (BASE, V22):
        per_rep[c] = [
            {
                "rep": r["rep"],
                "resource_fmt": bool(eval_metric(spec_fmt, r.get("output") or "")),
                "truncated": bool((r.get("failure") or {}).get("truncated")),
                "thinking_chars": (r.get("tokens") or {}).get("thinking_chars"),
                "completion_tokens": (r.get("tokens") or {}).get("completion_total"),
                "prompt_tokens": (r.get("tokens") or {}).get("prompt"),
                "wall_s": (r.get("timings_ms") or {}).get("wall_s"),
            }
            for r in final_rows(N2, c)
        ]

    all_pass = all([F1, F2, F3, F4, F5, F6, U])
    verdict = "SOPORTADA" if all_pass else "NO SOPORTADA"
    doc = {
        "phase": "4.4.7", "stage": 2, "B_star": b_star,
        "criterios": "design 4.4.7 §6 = 4.4.6 §6 verbatim sin relajar "
                     "(única variante: arbitro F3 = leak_restart_v2, §3)",
        "F1_N2_resource_fmt_ge_0.8": {"ok": F1, "v2.2": f1_rate,
                                     "n": agg(N2, V22).get("n"),
                                     "n_true": agg(N2, V22).get("resource_fmt", {}).get("n_true")},
        "F2_N2_dresource_valid_halluc0": {"ok": F2, "delta": d_valid,
                                          "v2.2_valid": aggval(agg(N2, V22), "resource_valid"),
                                          "baseline_valid": aggval(agg(N2, BASE), "resource_valid"),
                                          "v2.2_halluc": halluc_v},
        "F3_primarios_guards_leakv2": {
            "ok": F3, "n_primarios_ok": n_ok,
            "delta_primario_por_tarea": dprim,
            "guards": guard_checks,
            "leak_restart_v2_v2.2": v2_rate,
            "leak_restart_v1_v2.2_INFORMATIVA": v1_rate,
        },
        "F4_N5_adopt_le_leaks0": {"ok": F4, "v2.2": adopt_v,
                                  "baseline": adopt_b, "n5_guards":
                                  {k: v for k, v in guard_checks.items()
                                   if k.startswith("n5-adopt:")}},
        "F5_un_solo_pase_cambios_declarados": dict(f5, ok=F5),
        "F6_promptx_le_2": {"ok": F6, "prompt_x": promptx},
        "U_cero_restricciones": {"ok": U, "note": u_note},
        "per_replica_N2_punto4": per_rep,
        "veredicto_parcial": verdict,
        "nota": "El veredicto FINAL exige además integridad POST "
                "(`integrity_check.py verify` = S4). Si verify FAIL → "
                "cierre NO SOPORTADA (regla 4.4.6).",
    }
    out = os.path.join(HERE, "stage2_adjudication.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(f"F1={F1} (fmt {f1_rate}) F2={F2} (Δ {d_valid:.3f}, halluc {halluc_v}) "
          f"F3={F3} ({n_ok}/6 primarios, guards_ok={guards_ok}, leak_v2={v2_rate}) "
          f"F4={F4} (adopt {adopt_v} vs {adopt_b}) F5={F5} F6={F6} (máx "
          f"{max(promptx.values())}×) U={U}")
    print(f"VEREDICTO parcial Stage 2: {verdict} "
          f"(queda integridad POST: verify=S4)")
    print(f"escrito: {out}")
    return 0 if all_pass else 2


if __name__ == "__main__":
    sys.exit(main())
