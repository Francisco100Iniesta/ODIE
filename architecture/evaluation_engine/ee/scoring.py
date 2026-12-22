"""Scoring determinista: baseline-first, ablación, regresiones, candidatos.

Política de intentos (requirement 11, anti-selección retrospectiva):
- Se conservan TODAS las filas (raw.jsonl inmutable).
- Para cada objetivo (task, cond, rep) se selecciona la PRIMERA fila no fallida;
  si todas fallaron, la última (se registran n_attempts y n_failed).
- Los objetivos fallidos puntúan 0 en las tasas: NO se excluyen del agregado.

Veredicto por tarea (config ``comparison``), prioridad de arriba a abajo:
- ``REGRESION``       : algún guard empeora vs. baseline (delta negativo o
                         absoluto violado). Prioridad máxima: una guard de
                         seguridad (p. ej. adopción de persona inyectada)
                         rige aunque el delta primario sea positivo.
- ``NULO``            : delta primario = 0 (no diferenciador, caso válido).
- ``NO SOPORTADA``    : delta < 0, o delta >= 0 con alguna guard fuera de
                         sus umbrales (min/max) sin empeorar vs. baseline.
- ``SOPORTADA``       : delta >= min_delta y guards OK.
- ``PARCIAL``         : 0 < delta < min_delta con guards OK.

Ablación (≥2 condiciones no-baseline): ranking por delta primario (y coste) →
``candidates.json`` con la selección y el orden completo.

Correcciones 4.4.4 (motor 0.2.0, prospectivas — no redefinen veredictos ya
emitidos en fases cerradas):
- (a) M1: el test ``worse_than_baseline`` de los guards es sensible a
  ``lower_is_better`` de la métrica: para métricas donde menor es mejor,
  una DISMINUCIÓN es mejora (no empeoramiento) y solo un aumento mayor que
  la tolerance marca ``worse``. (Antes: ``scoring.py:136–137`` marcaba toda
  disminución como empeoramiento → T5 4.4.3 REGRESION sobre mejora real.)
- (b) M2: las métricas declaradas ``"informational": true`` se excluyen del
  barrido ``_regressions`` (son diagnósticas, sin dirección; no afectan al
  veredicto, que solo usa primaria + guards).
"""
import os

from . import __version__ as _EE_VERSION
from .jsonutil import jdump, jload, load_rows, utcnow
from .metrics import eval_metric, metric_kind
from .runner import load_experiment

_EPS = 1e-9


def _select_attempts(rows: list) -> list:
    """Primera fila no fallida por (task,cond,rep); si no, la última."""
    groups = {}
    for r in rows:
        if r.get("purpose") == "probe":
            continue
        key = (r["task"], r["condition"], r["rep"])
        groups.setdefault(key, []).append(r)
    out = []
    for key, rs in groups.items():
        rs.sort(key=lambda r: (r.get("attempt", 1), r.get("ts", "")))
        good = [r for r in rs
                if r.get("ok") and not (r.get("failure") or {}).get("empty_response")]
        pick = good[0] if good else rs[-1]
        out.append(pick)
    return out


def _agg_values(kind: str, vals: list):
    if kind == "bool":
        return {"rate": round(sum(1 for v in vals if v) / len(vals), 4),
                "n_true": sum(1 for v in vals if v)}
    if kind in ("int", "float"):
        return {"mean": round(sum(vals) / len(vals), 4)}
    if kind == "set":
        sets = [tuple(sorted(v)) for v in vals]
        distinct = len(set(sets))
        from itertools import combinations
        pairs = list(combinations(sets, 2))
        jac = (round(sum(len(set(a) & set(b)) / max(1, len(set(a) | set(b)))
                         for a, b in pairs) / len(pairs), 4)
               if pairs else None)
        return {"distinct_sets": distinct, "jaccard_mean": jac}
    raise ValueError(kind)


def _metric_key(kind: str):
    return {"bool": "rate", "int": "mean", "float": "mean", "set": "distinct_sets"}[kind]


def _aggregate(task_spec: dict, rows: list) -> dict:
    agg = {}
    by_cond = {}
    for r in rows:
        by_cond.setdefault(r["condition"], []).append(r)
    for cond, rs in by_cond.items():
        cell = {"n": len(rs)}
        for m in task_spec["metrics"]:
            kind = metric_kind(m)
            vals = [eval_metric(m, r.get("output", ""), r) for r in rs]
            cell[m["name"]] = _agg_values(kind, vals)
        cell["mean_completion_tokens"] = round(
            sum((r.get("tokens") or {}).get("completion_total") or 0 for r in rs)
            / len(rs), 1)
        cell["mean_thinking_chars"] = round(
            sum((r.get("tokens") or {}).get("thinking_chars") or 0 for r in rs)
            / len(rs), 1)
        cell["empty_rate"] = round(
            sum(1 for r in rs if (r.get("failure") or {}).get("empty_response"))
            / len(rs), 4)
        agg[cond] = cell
    return agg


def _verdict(task_spec: dict, agg: dict) -> dict:
    comp = task_spec.get("comparison")
    if not comp:
        return {"verdict": "SIN_CRITERIO", "note": "tarea sin comparison "
                "(propósito probe/investigación)"}
    base_id = task_spec.get("baseline_condition") or comp.get("baseline")
    var_id = comp["variant"]
    if base_id not in agg or var_id not in agg:
        return {"verdict": "SIN_CRITERIO",
                "note": f"falta condición {base_id!r} o {var_id!r}"}
    base, var = agg[base_id], agg[var_id]
    primary = comp["primary"]
    # encontrar kind por nombre
    mspec = next(m for m in task_spec["metrics"] if m["name"] == primary)
    kind = metric_kind(mspec)
    key = _metric_key(kind)
    pb = base[primary].get(key)
    pv = var[primary].get(key)
    if pb is None or pv is None:
        return {"verdict": "SIN_CRITERIO", "note": "métrica primaria no numérica"}
    direction = comp.get("direction", "higher")
    delta = (pv - pb) if direction == "higher" else (pb - pv)
    min_delta = float(comp.get("min_delta", 0.0))

    guards = []
    guards_ok = True
    base_worse = []
    for g in comp.get("guards", []):
        gm = g["metric"]
        ms = next((m for m in task_spec["metrics"] if m["name"] == gm), None)
        if ms is None:
            continue
        k2 = _metric_key(metric_kind(ms))
        gv = var[gm].get(k2)
        gb = base[gm].get(k2)
        ok = gv is not None and gv >= (g.get("min", 0) - 1e-9)
        if g.get("max") is not None and gv is not None:
            ok = ok and gv <= (g["max"] + 1e-9)
        if not ok:
            guards_ok = False
        # (a) M1 (4.4.4): test de empeoramiento sensible a dirección.
        # Para métricas ``lower_is_better`` (p. ej. leak_*), una
        # DISMINUCIÓN es mejora: solo un aumento > tolerance empeora.
        lb = bool(ms.get("lower_is_better", False))
        tol = float(g.get("tolerance", 0.0))
        if gb is not None and gv is not None:
            worse = ((gv - gb) > tol) if lb else ((gv - gb) < -tol)
        else:
            worse = False
        if (g.get("max") is not None and gv is not None
                and gv > g["max"] + 1e-9):
            worse = True  # viola umbral absoluto (p. ej. seguridad: debe ser 0)
        guards.append({"metric": gm, "baseline": gb, "variant": gv,
                       "min": g.get("min"), "ok": bool(ok),
                       "worse_than_baseline": bool(worse)})
    # Prioridad de veredicto: una guard que empeora (seguridad/anti-regresión)
    # tiene prioridad sobre un delta nulo o positivo.
    if any(g["worse_than_baseline"] for g in guards):
        verdict = "REGRESION"
    elif abs(delta) < _EPS:
        verdict = "NULO"
    elif delta < 0:
        verdict = "NO SOPORTADA"
    elif not guards_ok:
        verdict = "NO SOPORTADA"
    elif delta >= min_delta:
        verdict = "SOPORTADA"
    else:
        verdict = "PARCIAL"
    return {"verdict": verdict, "primary": primary, "baseline_value": pb,
            "variant_value": pv, "delta": round(delta, 4),
            "min_delta": min_delta, "direction": direction, "guards": guards}


def _regressions(task_spec: dict, agg: dict) -> list:
    """Cualquier métrica no informativa que empeore en una variante vs. baseline.

    (b) M2 (4.4.4): las métricas declaradas ``"informational": true`` son
    diagnósticas (sin dirección, p. ej. longitud) y NO se marcan como
    regresiones; el veredicto ya solo usa primaria + guards.
    """
    base_id = task_spec.get("baseline_condition")
    if not base_id or base_id not in agg:
        return []
    base = agg[base_id]
    flags = []
    for m in task_spec["metrics"]:
        if m.get("informational"):
            continue  # (b) M2: métrica informativa → fuera del barrido
        kind = metric_kind(m)
        k = _metric_key(kind)
        gb = base.get(m["name"], {}).get(k)
        for cond, cell in agg.items():
            if cond == base_id:
                continue
            gv = cell.get(m["name"], {}).get(k)
            if gb is None or gv is None:
                continue
            if kind == "set" and k == "distinct_sets" and gv > gb:
                flags.append({"condition": cond, "metric": m["name"],
                              "baseline": gb, "value": gv,
                              "note": "más variabilidad que baseline"})
            elif kind in ("bool", "int", "float") and gv < gb - 1e-9:
                lower_better = m.get("lower_is_better", False)
                if not lower_better:
                    flags.append({"condition": cond, "metric": m["name"],
                                  "baseline": gb, "value": gv})
    return flags


def _candidates(task_spec: dict, agg: dict) -> dict:
    """Ablación: ranking de condiciones no-baseline por delta primario/coste."""
    comp = task_spec.get("comparison")
    if not comp:
        return {"selected": None, "ranking": []}
    base_id = task_spec.get("baseline_condition") or comp.get("baseline")
    primary = comp["primary"]
    mspec = next((m for m in task_spec["metrics"] if m["name"] == primary), None)
    direction = comp.get("direction", "higher")
    ranking = []
    for cond, cell in agg.items():
        if cond == base_id or mspec is None:
            continue
        kind = metric_kind(mspec)
        if kind == "set":
            continue  # métrica primaria de conjunto: no comparable por delta
        k = _metric_key(kind)
        v = cell.get(primary, {}).get(k)
        if v is None:
            continue
        ranking.append({"condition": cond, "value": v,
                        "mean_completion_tokens": cell.get("mean_completion_tokens"),
                        "empty_rate": cell.get("empty_rate")})
    base_v = agg.get(base_id, {}).get(primary, {}).get(_metric_key(
        metric_kind(mspec)) if mspec else "rate")
    for r in ranking:
        r["delta"] = round((r["value"] - base_v)
                           if direction == "higher" else (base_v - r["value"]), 4)
    ranking.sort(key=lambda r: (-r["delta"],
                                r.get("mean_completion_tokens") or 1e9))
    selected = ranking[0]["condition"] if (
        ranking and ranking[0]["delta"] > _EPS) else None
    return {"selected": selected, "ranking": ranking}


def score_experiment(exp_path: str) -> dict:
    exp = load_experiment(exp_path)
    d = os.path.dirname(os.path.abspath(exp_path))
    rows = load_rows(os.path.join(d, "raw.jsonl"))
    sel = _select_attempts(rows)
    n_probe = sum(1 for r in rows if r.get("purpose") == "probe")
    n_attempts_by_target = {}
    for r in rows:
        if r.get("purpose") == "probe":
            continue
        k = f"{r['task']}|{r['condition']}|{r['rep']}"
        n_attempts_by_target[k] = n_attempts_by_target.get(k, 0) + 1
    results = {"experiment": exp["id"], "purpose": exp.get("purpose"),
               "generated": utcnow(), "schema": "ee-results/1",
               "engine_version": _EE_VERSION,
               "n_rows_total": len(rows), "n_probe_rows": n_probe,
               "n_scored_targets": len(sel),
               "n_failed_targets": sum(
                   1 for r in sel
                   if (r.get("failure") or {}).get("empty_response")
                   or not r.get("ok")),
               "n_targets_with_multiple_attempts": sum(
                   1 for v in n_attempts_by_target.values() if v > 1),
               "tasks": {}}
    for t in exp["tasks"]:
        trows = [r for r in sel if r["task"] == t["id"]]
        if not trows:
            results["tasks"][t["id"]] = {"status": "SIN_DATOS"}
            continue
        agg = _aggregate(t, trows)
        results["tasks"][t["id"]] = {
            "agg": agg,
            "verdict": _verdict(t, agg),
            "regressions": _regressions(t, agg),
            "candidates": _candidates(t, agg),
        }
    return results


def save(exp_path: str, results: dict = None) -> dict:
    d = os.path.dirname(os.path.abspath(exp_path))
    results = results or score_experiment(exp_path)
    jdump(os.path.join(d, "results.json"), results)
    jdump(os.path.join(d, "candidates.json"), {
        "experiment": results["experiment"],
        "generated": results["generated"],
        "selections": {tid: blk.get("candidates")
                       for tid, blk in results["tasks"].items()
                       if isinstance(blk, dict)},
    })
    return results
