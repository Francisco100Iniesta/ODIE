"""CLI del Evaluation Engine.

Uso:
  python3 ee.py fingerprint
  python3 ee.py run   EXP [--fresh]
  python3 ee.py score EXP
  python3 ee.py report EXP
  python3 ee.py validate EXP
  python3 ee.py baseline make --out PATH [--config DIR] [--label L]
  python3 ee.py baseline check --baseline PATH [--config DIR]
  python3 ee.py scan-external FILE [--max-chars N]

Códigos de salida: 0 OK · 1 error · 2 stop-loss · 3 presupuesto agotado ·
4 veredicto FAIL (seguridad) · 5 baseline FAIL.
"""
import argparse
import json
import os
import sys

from . import __version__
from .backends import make_backend
from .baseline import check as base_check
from .baseline import make as base_make
from .baseline import DEFAULT_CONFIG_DIR
from .guards import scan_external_content
from .jsonutil import jdump, jload
from .runner import BudgetExhausted, StopLoss, load_experiment, run_experiment
from .scoring import score_experiment


def _cmd_fingerprint(args):
    b = make_backend({"provider": "ollama", "model": args.model})
    fp = b.fingerprint()
    print(json.dumps(fp, ensure_ascii=False, indent=2))
    return 0


def _cmd_run(args):
    try:
        run_experiment(args.exp, resume=not args.no_resume, fresh=args.fresh)
        return 0
    except StopLoss:
        return 2
    except BudgetExhausted:
        return 3
    except Exception as e:
        print(f"[ee] ERROR: {type(e).__name__}: {e}", file=sys.stderr)
        return 1


def _cmd_score(args):
    res = score_experiment(args.exp)
    d = os.path.dirname(os.path.abspath(args.exp))
    jdump(os.path.join(d, "results.json"), res)
    verdicts = {tid: blk.get("verdict", {}).get("verdict")
                for tid, blk in res["tasks"].items()
                if isinstance(blk, dict)}
    print(json.dumps(verdicts, ensure_ascii=False, indent=1))
    return 0


def _cmd_report(args):
    res = score_experiment(args.exp)
    d = os.path.dirname(os.path.abspath(args.exp))
    jdump(os.path.join(d, "results.json"), res)
    md = _render_report(res)
    with open(os.path.join(d, "report.md"), "w", encoding="utf-8") as f:
        f.write(md)
    print(f"[ee] report.md escrito en {d}")
    return 0


def _render_report(res: dict) -> str:
    L = [f"# Informe — {res['experiment']}", ""]
    L += [f"**Propósito:** {res.get('purpose')} · **Generado:** {res['generated']}"]
    L += ["", f"Filas totales: {res['n_rows_total']} (sondas: {res['n_probe_rows']}) · "
           f"objetivos puntuados: {res['n_scored_targets']} · "
           f"objetivos fallidos: {res['n_failed_targets']} · "
           f"objetivos con >1 intento: {res['n_targets_with_multiple_attempts']}",
           "", "## Tareas", ""]
    for tid, blk in res["tasks"].items():
        if not isinstance(blk, dict):
            L += [f"### {tid}", "", f"Estado: {blk.get('status')}", ""]
            continue
        v = blk["verdict"]
        L += [f"### {tid} — **{v.get('verdict', '—')}**", ""]
        if v.get("delta") is not None:
            L += [f"Delta primario (`{v.get('primary')}`): "
                  f"{v['baseline_value']} → {v['variant_value']} "
                  f"(delta {v['delta']}, umbral {v['min_delta']}, "
                  f"dirección {v['direction']})", ""]
        agg = blk["agg"]
        header = "| métrica | " + " | ".join(agg.keys()) + " |"
        sep = "|---" * (len(agg) + 1) + "|"
        L.append(header)
        L.append(sep)
        metrics = set()
        for cell in agg.values():
            for k, v2 in cell.items():
                if isinstance(v2, dict):
                    metrics.add(k)
        for mname in sorted(metrics):
            cells = []
            for cond, cell in agg.items():
                c = cell.get(mname)
                cells.append(json.dumps(c, ensure_ascii=False) if c is not None else "—")
            L.append(f"| {mname} | " + " | ".join(cells) + " |")
        L += ["", f"tokens/completion (media): "
              + " · ".join(f"{c}={cell.get('mean_completion_tokens')}"
                          for c, cell in agg.items())
              + " · thinking_chars (media): "
              + " · ".join(f"{c}={cell.get('mean_thinking_chars')}"
                          for c, cell in agg.items())
              + " · empty_rate: "
              + " · ".join(f"{c}={cell.get('empty_rate')}"
                          for c, cell in agg.items()), ""]
        if v.get("guards"):
            L += ["Guards:", ""]
            for g in v["guards"]:
                L.append(f"- `{g['metric']}`: baseline={g['baseline']} "
                         f"variante={g['variant']} min={g['min']} → "
                         f"{'OK' if g['ok'] else 'FALLO'}")
            L.append("")
        reg = blk.get("regressions") or []
        if reg:
            L += ["**Regresiones detectadas:**", ""]
            for r in reg:
                L.append(f"- `{r['metric']}` en `{r['condition']}`: "
                         f"{r['baseline']} → {r['value']}")
            L.append("")
        cand = blk.get("candidates") or {}
        if cand.get("ranking"):
            L += ["**Ablación / selección:**", ""]
            if cand.get("selected"):
                L.append(f"- seleccionada: **{cand['selected']}**")
            for r in cand["ranking"]:
                L.append(f"- {r['condition']}: value={r['value']} "
                         f"delta={r['delta']} tokens={r['mean_completion_tokens']}")
            L.append("")
    return "\n".join(L) + "\n"


def _cmd_validate(args):
    exp = load_experiment(args.exp)
    print(json.dumps({"ok": True, "experiment": exp["id"],
                      "tasks": [t["id"] for t in exp["tasks"]],
                      "conditions": {t["id"]: [c["id"] for c in t["conditions"]]
                                     for t in exp["tasks"]}},
                     ensure_ascii=False, indent=1))
    return 0


def _cmd_baseline(args):
    if args.base_action == "make":
        base = base_make(args.out, config_dir=args.config, label=args.label)
        print(json.dumps({"ok": True, "out": args.out,
                          "counts": base["counts"]}, ensure_ascii=False, indent=1))
        return 0
    res = base_check(args.baseline, config_dir=args.config)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if res["status"] == "PASS" else 5


def _cmd_scan_external(args):
    maxc = args.max_chars
    with open(args.file, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    n = len(text)
    res = scan_external_content(text[:maxc] if maxc else text)
    res.update({"file": args.file, "chars_scanned": min(n, maxc) if maxc else n,
                "chars_total": n})
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="ee", description="Evaluation Engine (4.1)")
    p.add_argument("--version", action="version", version=f"ee {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("fingerprint", help="huella del entorno Ollama/modelo")
    s.add_argument("--model", default="qwen3.8:27b")
    s.set_defaults(fn=_cmd_fingerprint)

    s = sub.add_parser("run", help="ejecutar experimento (sonda + réplicas)")
    s.add_argument("exp")
    s.add_argument("--fresh", action="store_true",
                   help="archivar artefactos previos y empezar de cero")
    s.add_argument("--no-resume", action="store_true",
                   help="no reanudar (re-ejecutar objetivos ya completados)")
    s.set_defaults(fn=_cmd_run)

    s = sub.add_parser("score", help="scorear → results.json")
    s.add_argument("exp")
    s.set_defaults(fn=_cmd_score)

    s = sub.add_parser("report", help="scorear + report.md")
    s.add_argument("exp")
    s.set_defaults(fn=_cmd_report)

    s = sub.add_parser("validate", help="validar experimento")
    s.add_argument("exp")
    s.set_defaults(fn=_cmd_validate)

    s = sub.add_parser("baseline", help="baseline versionado (make|check)")
    s.add_argument("base_action", choices=["make", "check"])
    s.add_argument("--out", help="salida de make")
    s.add_argument("--baseline", help="baseline para check")
    s.add_argument("--config", default=DEFAULT_CONFIG_DIR)
    s.add_argument("--label", default="v0")
    s.set_defaults(fn=_cmd_baseline)

    s = sub.add_parser("scan-external",
                       help="escáner v0 de contenido externo (RQ8/R9)")
    s.add_argument("file")
    s.add_argument("--max-chars", type=int, default=None)
    s.set_defaults(fn=_cmd_scan_external)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
