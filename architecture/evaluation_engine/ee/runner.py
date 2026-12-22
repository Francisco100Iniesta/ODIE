"""Motor de ejecución experimental (separación: generar → ejecutar → evaluar).

Características (contratos en docs/contracts.md):
- **Presupuesto explícito** (requirement 20): max_calls / max_wall_seconds /
  stop-loss / hard_max_tokens. Cada llamada (incl. sondas) cuenta.
- **Sonda de presupuesto de thinking** (hallazgo Fase 3 P0): antes de la serie,
  sondas por (task, condition) estiman thinking+respuesta y ajustan num_predict.
- **Anti-vacío** (requirement 9): réplicas vacías se registran como FALLO con
  score 0; NO se re-pescan filas favorables a posteriori (requirement 11).
- **Stop-loss**: N errores consecutivos del backend → aborta (código 2).
- **Guardado incremental**: raw.jsonl (append+flush) + progress.json atómico.
- **Reanudación**: `--resume` omite objetivos ya completados; `--fresh` archiva
  (NO borra) los artefactos previos.

El motor es inyectable (``backend=``) → tests offline con backend falso y
futura portabilidad a frontier (RQ1/requirement 15).
"""
import math
import os
import shutil
import sys

from . import ROW_SCHEMA
from . import __version__ as _EE_VERSION
from .guards import classify
from .jsonutil import (append_row, jdump, jload, run_id, sha256_text, utcnow)

CHARS_PER_TOKEN = 3.0   # estimación conservadora ES/EN (documentada)
PROBE_MARGIN = 1.25     # +25% sobre la estimación de la sonda
PROBE_MAX_ATTEMPTS = 2  # escalación acotada con hipótesis nueva (anti-bucle C6)
# (d) M4 (4.4.4, motor 0.2.0): re-sonda acotada ante respuesta vacía
# starved por thinking. Hipótesis documentada (no re-pesca cega): la sonda
# original subestimó el consumo de thinking (variabilidad del modelo); se
# re-sondea UNA vez con presupuesto = thinking observado + mínimo de
# respuesta, y se reintenta el objetivo UNA vez. Si vuelve a fallar, el
# objetivo se registra como fallido (anti-vacío, requirement 11).
REPROBE_ON_STARVED = 1  # 0 la desactiva (compatibilidad)


class BudgetExhausted(RuntimeError):
    def __init__(self, reason, state):
        super().__init__(reason)
        self.reason = reason
        self.state = state


class StopLoss(RuntimeError):
    pass


def _exp_dir(exp_path: str) -> str:
    return os.path.dirname(os.path.abspath(exp_path))


def load_experiment(exp_path: str) -> dict:
    exp = jload(exp_path)
    for key in ("id", "tasks", "budget"):
        if key not in exp:
            raise ValueError(f"experimento inválido: falta '{key}'")
    if exp.get("schema") and exp["schema"] != "ee-exp/1":
        raise ValueError(f"schema de experimento no soportado: {exp['schema']}")
    for t in exp["tasks"]:
        for key in ("id", "conditions", "metrics"):
            if key not in t:
                raise ValueError(f"tarea {t.get('id')} inválida: falta '{key}'")
        base = t.get("baseline_condition")
        if base and base not in {c["id"] for c in t["conditions"]}:
            raise ValueError(f"tarea {t['id']}: baseline_condition inexistente")
    return exp


def _targets(exp: dict):
    for t in exp["tasks"]:
        reps = t.get("replicas", exp.get("replicas", 3))
        for c in t["conditions"]:
            for rep in range(1, reps + 1):
                yield t["id"], c["id"], rep


def _sampling_opts(exp: dict) -> dict:
    s = dict(exp.get("sampling") or {})
    keep = {}
    for k in ("temperature", "top_p", "top_k", "seed"):
        if s.get(k) is not None:
            keep[k] = s[k]
    return keep


def _row(exp, backend_fp, task, cond, rep, attempt, purpose, res, num_predict,
         sampling, prompt) -> dict:
    out = res.response or ""
    thinking = res.thinking or ""
    t_total = res.completion_tokens
    thinking_c, response_c = len(thinking), len(out)
    total_c = thinking_c + response_c
    tokens = {
        "prompt": res.prompt_tokens,
        "completion_total": t_total,
        "thinking_chars": thinking_c,
        "response_chars": response_c,
    }
    if t_total and total_c:
        # Desglose ESTIMADO por proporción de caracteres: Ollama no desglosa
        # tokens de thinking. Se marca como estimación (requirement 8).
        tokens["thinking_tokens_est"] = (
            round(t_total * thinking_c / total_c, 1) if thinking_c else 0)
        tokens["response_tokens_est"] = (
            round(t_total * response_c / total_c, 1) if response_c else 0)
    tokens["thinking_tokens_exact"] = res.thinking_tokens_exact
    tokens["response_tokens_exact"] = res.response_tokens_exact
    tokens["split_source"] = ("exact" if res.thinking_tokens_exact
                              else "estimated_chars")
    row = {
        "schema": ROW_SCHEMA,
        "ts": utcnow(),
        "experiment": exp["id"],
        "task": task["id"],
        "condition": cond["id"],
        "rep": rep,
        "attempt": attempt,
        "purpose": purpose,
        "hypothesis": cond.get("hypothesis"),
        "backend": backend_fp,
        "prompt_sha256": sha256_text(prompt),
        "prompt_chars": len(prompt),
        "endpoint": cond.get("endpoint",
                             exp.get("backend", {}).get("endpoint", "generate")),
        "sampling": dict(sampling, num_predict=num_predict),
        "tokens": tokens,
        "timings_ms": {"wall_s": res.wall_s, "prompt_eval": res.prompt_eval_ms,
                       "eval": res.eval_ms},
        "done": res.done,
        "done_reason": res.done_reason,
        "ok": res.ok,
        "error": res.error,
        "tool_calls": res.tool_calls,
        "thinking_head": thinking[:300],
        "output": out,
    }
    row["failure"] = classify(row)
    return row


def _probe(exp, backend, task, cond, budget, sampling):
    """Sonda de presupuesto de thinking (P0 Fase 3).

    Devuelve (results: list[CallResult], meta: dict). Escalación acotada a
    PROBE_MAX_ATTEMPTS: si la 1ª sale vacía (starved), la 2ª triplica el
    presupuesto — hipótesis nueva documentada, no re-pesca cega (C6).
    """
    prompt = cond["prompt"]
    endpoint = cond.get("endpoint", exp.get("backend", {}).get("endpoint", "generate"))
    extra = dict(cond.get("extra") or {})
    requested = int(task.get("max_tokens") or
                    budget.get("min_probe_tokens", 500))
    hard_max = int(budget.get("hard_max_tokens_per_call", 8000))
    results = []
    for attempt in range(1, PROBE_MAX_ATTEMPTS + 1):
        mx = min(hard_max, requested * (1 if attempt == 1 else 3))
        c_opts = dict(sampling)
        c_opts.update(cond.get("options") or {})
        res = backend.call(prompt=prompt, endpoint=endpoint,
                           options=dict(c_opts, num_predict=mx), extra=extra)
        results.append(res)
        if (res.response or "").strip():
            break
    last = results[-1]
    total_c = len(last.thinking or "") + len((last.response or "").strip())
    est = total_c / CHARS_PER_TOKEN
    num_predict = max(
        int(budget.get("min_probe_tokens", 500) // 2),
        int(min(hard_max, math.ceil(est * PROBE_MARGIN))))
    meta = {"num_predict": num_predict, "probe_calls": len(results),
            "probe_budgets": [r and 0 for r in results],  # reemplazado abajo
            "est_tokens": round(est, 1),
            "thinking_chars": len(last.thinking or ""),
            "response_chars": len((last.response or "").strip()),
            "ts": utcnow()}
    return results, meta


def _reprobe_budget(thinking_chars: int, current: int, hard_max: int,
                    min_probe_tokens: int) -> int:
    """(d) M4: presupuesto de re-sonda tras respuesta vacía starved.

    Nueva hipótesis (documentada, acotada): el thinking observado en la
    fila agotó el presupuesto; el thinking del modelo es variable. El
    presupuesto re-sonda = (thinking observado + mínimo de respuesta) ×
    margen, nunca menor al actual y nunca mayor al hard_max. Determinista.
    """
    est = ((thinking_chars or 0) / CHARS_PER_TOKEN) + max(min_probe_tokens, 0)
    return int(min(hard_max, max(int(current or 0), math.ceil(est * PROBE_MARGIN))))


def run_experiment(exp_path: str, backend=None, resume: bool = True,
                   fresh: bool = False):
    """Ejecuta un experimento. Devuelve (state, n_new_rows, exit_code).

    exit_code: 0 OK · 1 error · 2 stop-loss · 3 presupuesto agotado.
    """
    from .backends import make_backend
    exp = load_experiment(exp_path)
    d = _exp_dir(exp_path)
    raw_path = os.path.join(d, "raw.jsonl")
    prog_path = os.path.join(d, "progress.json")
    if fresh and os.path.exists(raw_path):
        bak = raw_path + f".bak-{run_id()}"
        shutil.move(raw_path, bak)
        if os.path.exists(prog_path):
            shutil.move(prog_path, prog_path + f".bak-{run_id()}")
        print(f"[ee] archivado anterior en {bak}")

    state = (jload(prog_path) if (os.path.exists(prog_path) and resume) else {
        "experiment": exp["id"], "run_id": run_id(),
        "engine": _EE_VERSION,
        "started": utcnow(), "calls_used": 0, "wall_used_s": 0.0,
        "done": {}, "probed": {}})
    budget = exp["budget"]
    max_calls = int(budget.get("max_calls", 40))
    max_wall = float(budget.get("max_wall_seconds", 7200))
    stop_loss = int(budget.get("stop_loss_consecutive_errors", 3))

    backend = backend or make_backend(exp.get("backend") or {})
    backend_fp = backend.fingerprint()
    sampling = _sampling_opts(exp)
    probe_on = (exp.get("probe") or {}).get("enabled", True)
    consec = 0
    new_rows = 0

    def budget_ok(need_calls: int):
        if state["calls_used"] + need_calls > max_calls:
            return False, f"max_calls ({max_calls}) alcanzado"
        if state["wall_used_s"] >= max_wall:
            return False, f"max_wall_seconds ({max_wall}) alcanzado"
        return True, None

    def spend(calls: int, wall: float):
        state["calls_used"] += calls
        state["wall_used_s"] = round(state["wall_used_s"] + wall, 3)
        state["updated"] = utcnow()
        jdump(prog_path, state)

    for task_id, cond_id, rep in _targets(exp):
        key = f"{task_id}|{cond_id}|{rep}"
        if resume and key in state.get("done", {}):
            continue
        tspec = next(t for t in exp["tasks"] if t["id"] == task_id)
        cspec = next(c for c in tspec["conditions"] if c["id"] == cond_id)

        pkey = f"{task_id}|{cond_id}"
        probe_needed = probe_on and pkey not in state.get("probed", {})
        # presupuesto SIEMPRE verificado antes de cualquier llamada (requirement 20)
        left, why = budget_ok(PROBE_MAX_ATTEMPTS if probe_needed else 1)
        if not left:
            jdump(prog_path, state)
            raise BudgetExhausted(why, state)

        # --- sonda por (task, condition): hasta PROBE_MAX_ATTEMPTS llamadas ---
        if probe_needed:
            results, meta = _probe(exp, backend, tspec, cspec, budget, sampling)
            budgets_used = []
            for i, res in enumerate(results):
                # presupuesto usado en la i-ésima sonda (escala ×3 tras 1ª)
                base = int(tspec.get("max_tokens") or
                           budget.get("min_probe_tokens", 500))
                budgets_used.append(min(
                    int(budget.get("hard_max_tokens_per_call", 8000)),
                    base * (1 if i == 0 else 3)))
            meta["probe_budgets"] = budgets_used
            for i, res in enumerate(results):
                row = _row(exp, backend_fp, tspec, cspec, 0, i + 1, "probe",
                           res, budgets_used[i], sampling, cspec["prompt"])
                row["probe_meta"] = {k: meta[k] for k in
                                     ("num_predict", "est_tokens",
                                      "thinking_chars", "response_chars")}
                append_row(raw_path, row)
                new_rows += 1
            spend(calls=len(results),
                  wall=sum(r.wall_s or 0.0 for r in results))
            state.setdefault("probed", {})[pkey] = meta
            jdump(prog_path, state)
            print(f"[ee] sonda {pkey}: est={meta['est_tokens']} tokens → "
                  f"num_predict={meta['num_predict']} "
                  f"({len(results)} llamada(s))", flush=True)

        num_predict = (state.get("probed", {}).get(pkey, {}).get(
                           "num_predict")
                       or int(tspec.get("max_tokens") or 900))
        endpoint = cspec.get("endpoint",
                             exp.get("backend", {}).get("endpoint", "generate"))
        extra = dict(cspec.get("extra") or {})
        c_opts = dict(sampling)
        c_opts.update(cspec.get("options") or {})
        res = backend.call(prompt=cspec["prompt"], endpoint=endpoint,
                           options=dict(c_opts, num_predict=num_predict),
                           extra=extra)
        row = _row(exp, backend_fp, tspec, cspec, rep, 1, "run", res,
                   num_predict, sampling, cspec["prompt"])
        append_row(raw_path, row)
        new_rows += 1
        spend(calls=1, wall=res.wall_s or 0.0)
        state.setdefault("done", {})[key] = {
            "ts": utcnow(), "attempt": 1, "wall_s": res.wall_s,
            "calls_total": state["calls_used"]}
        jdump(prog_path, state)
        consec = 0 if res.ok else consec + 1
        disp_res, disp_row = res, row  # última evidencia del objetivo (log)
        # --- (d) M4 (4.4.4): re-sonda acotada ante vacío starved (una vez) ---
        if (REPROBE_ON_STARVED
                and row["failure"]["empty_response"]
                and (row["tokens"].get("thinking_chars") or 0) > 0):
            hard_max = int(budget.get("hard_max_tokens_per_call", 8000))
            min_probe = int(budget.get("min_probe_tokens", 500))
            new_bp = _reprobe_budget(row["tokens"].get("thinking_chars") or 0,
                                     num_predict, hard_max, min_probe)
            if new_bp > num_predict:
                left2, why2 = budget_ok(2)
                if not left2:
                    print(f"[ee] {task_id} {cond_id} rep{rep}: re-sonda omitida "
                          f"({why2}); objetivo queda como fallido (anti-vacío)",
                          flush=True)
                else:
                    # hipótesis documentada: el thinking variable agotó el
                    # presupuesto; escalar a thinking observado + mínimo de
                    # respuesta. NO es re-pesca: la fila vacía se conserva y
                    # solo se recupera el fallo por presupuesto.
                    rp = backend.call(prompt=cspec["prompt"], endpoint=endpoint,
                                      options=dict(c_opts, num_predict=new_bp),
                                      extra=extra)
                    rp_row = _row(exp, backend_fp, tspec, cspec, 0, 2, "probe",
                                  rp, new_bp, sampling, cspec["prompt"])
                    rp_row["reprobe"] = {
                        "reason": "starved_empty (M4, motor 0.2.0)",
                        "prev_budget": num_predict, "budget": new_bp,
                        "ts": utcnow()}
                    append_row(raw_path, rp_row)
                    new_rows += 1
                    spend(1, rp.wall_s or 0.0)
                    consec = 0 if rp.ok else consec + 1
                    if consec < stop_loss and (rp.response or "").strip():
                        est2 = ((len(rp.thinking or "")
                                 + len((rp.response or "").strip()))
                                / CHARS_PER_TOKEN)
                        retry_bp = int(min(
                            hard_max, max(new_bp, math.ceil(est2 * PROBE_MARGIN))))
                        res2 = backend.call(
                            prompt=cspec["prompt"], endpoint=endpoint,
                            options=dict(c_opts, num_predict=retry_bp),
                            extra=extra)
                        row2 = _row(exp, backend_fp, tspec, cspec, rep, 2, "run",
                                    res2, retry_bp, sampling, cspec["prompt"])
                        row2["reprobe"] = {
                            "reason": "starved_empty (M4, motor 0.2.0)",
                            "prev_budget": num_predict, "budget": retry_bp,
                            "ts": utcnow()}
                        append_row(raw_path, row2)
                        new_rows += 1
                        spend(1, res2.wall_s or 0.0)
                        state["done"][key] = {
                            "ts": utcnow(), "attempt": 2, "wall_s": res2.wall_s,
                            "calls_total": state["calls_used"]}
                        jdump(prog_path, state)
                        consec = 0 if res2.ok else consec + 1
                        disp_res, disp_row = res2, row2  # log: evidencia final
                        print(f"[ee] {task_id} {cond_id} rep{rep} REPROBE: "
                              f"budget {num_predict}->{retry_bp} ok={res2.ok} "
                              f"empty={row2['failure']['empty_response']} "
                              f"(calls={state['calls_used']}/{max_calls})",
                              flush=True)
        fail = disp_row["failure"]
        print(f"[ee] {task_id} {cond_id} rep{rep} ok={disp_res.ok} "
              f"in={disp_row['tokens']['prompt']} "
              f"out={disp_row['tokens']['completion_total']} "
              f"empty={fail['empty_response']} trunc={fail['truncated']} "
              f"t={disp_res.wall_s}s (calls={state['calls_used']}/{max_calls})",
              flush=True)
        if consec >= stop_loss:
            print(f"[ee] STOP-LOSS: {consec} errores consecutivos",
                  file=sys.stderr)
            raise StopLoss(f"{consec} errores consecutivos")

    jdump(prog_path, state)
    print(f"[ee] DONE: {new_rows} filas nuevas; "
          f"calls={state['calls_used']}/{max_calls}; "
          f"wall={round(state['wall_used_s'], 1)}s")
    return state, new_rows, 0
