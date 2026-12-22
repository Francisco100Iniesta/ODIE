"""CLI de las rutinas deterministas Fase 4.2 (stdlib, determinista).

Uso (desde el workspace de arquitectura):
  python3 -m rt.cli scan FILE [--source S]
  python3 -m rt.cli gate FILE --source S
  python3 -m rt.cli claudemd FILE --ledger L
  python3 -m rt.cli ledger-verify L
  python3 -m rt.cli manifest SPEC.json
  python3 -m rt.cli doctor SPEC.json
  python3 -m rt.cli compress SPEC.json      # {manifest, texts, usage_tokens?}
  python3 -m rt.cli envelope SPEC.json      # {sender, receiver, items, question?}
  python3 -m rt.cli brief STATE.json
  python3 -m rt.cli egate STATE.json        # gate de evidencia (H12)
  python3 -m rt.cli policy SPEC.json        # política de razonamiento (RB)
  python3 -m rt.cli iters FILE [--max N]    # auditor de iteraciones (H25)
  python3 -m rt.cli ckpt-make DIR SESSION STATE.json
  python3 -m rt.cli ckpt-latest DIR SESSION
  python3 -m rt.cli memory DIR ingest|query ...

Salida: JSON (sort_keys) a stdout. Códigos: 0 OK · 1 error · 2 veredicto de
denegación/bloqueo (seguridad) · 3 verificación fallida.
"""
import argparse
import json
import os
import sys


def _print(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2))


def _load(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="rt", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("scan"); p.add_argument("file")
    p.add_argument("--source", default=None)
    p = sub.add_parser("gate"); p.add_argument("file")
    p.add_argument("--source", required=True)
    p = sub.add_parser("claudemd"); p.add_argument("file")
    p.add_argument("--ledger", required=True)
    p = sub.add_parser("ledger-verify"); p.add_argument("ledger")
    p = sub.add_parser("manifest"); p.add_argument("spec")
    p = sub.add_parser("doctor"); p.add_argument("spec")
    p = sub.add_parser("compress"); p.add_argument("spec")
    p = sub.add_parser("envelope"); p.add_argument("spec")
    p = sub.add_parser("brief"); p.add_argument("state")
    p = sub.add_parser("egate"); p.add_argument("state")
    p = sub.add_parser("policy"); p.add_argument("spec")
    p = sub.add_parser("iters"); p.add_argument("file")
    p.add_argument("--max", type=int, default=3)
    p = sub.add_parser("ckpt-make"); p.add_argument("dir")
    p.add_argument("session"); p.add_argument("state")
    p = sub.add_parser("ckpt-latest"); p.add_argument("dir")
    p.add_argument("session")
    p = sub.add_parser("memory"); p.add_argument("dir")
    p.add_argument("op", choices=("ingest", "query", "index"))
    p.add_argument("--text", default=None); p.add_argument("--class",
                   default=None, dest="klass")
    p.add_argument("--source", default=None)
    args = ap.parse_args(argv)

    from . import context_doctor, context_manager, persistence, reasoning_budget
    from .memory_manager import MemoryStore
    from .security import (claudemd_required_test, gate, ledger_verify,
                           validate_external)

    if args.cmd == "scan":
        r = validate_external(_text(args.file), source=args.source)
        _print(r)
        return 0
    if args.cmd == "gate":
        r = gate(args.source, _text(args.file))
        _print(r)
        return 2 if not r["admit"] else 0
    if args.cmd == "claudemd":
        r = claudemd_required_test(args.file, args.ledger)
        _print(r)
        return 0 if r["passed"] else 3
    if args.cmd == "ledger-verify":
        r = ledger_verify(args.ledger)
        _print(r)
        return 0 if r["ok"] else 3
    if args.cmd == "manifest":
        s = _load(args.spec)
        _print(context_manager.make_manifest(
            s.get("title", "ctx"), s.get("layers") or {},
            window_measured=s.get("window_measured"),
            protected_items=s.get("protected_items"),
            notes=s.get("notes")))
        return 0
    if args.cmd == "doctor":
        s = _load(args.spec)
        d = context_doctor.diagnose(
            s["window_measured"], s["usage_tokens"],
            payload=s.get("payload"))
        _print(d)
        print("\n" + context_doctor.report_text(d), file=sys.stderr)
        return 0
    if args.cmd == "compress":
        s = _load(args.spec)
        m = context_manager.make_manifest(
            s.get("title", "ctx"), s.get("layers") or {},
            window_measured=s.get("window_measured"),
            protected_items=s.get("protected_items"))
        _print(context_manager.compress_manifest(
            m, s.get("texts") or s.get("layers") or {},
            s.get("usage_tokens")))
        return 0
    if args.cmd == "envelope":
        s = _load(args.spec)
        env = context_manager.handoff_envelope(
            s["sender"], s["receiver"], s["items"], notes=s.get("notes"))
        if s.get("question"):
            print(context_manager.render_envelope_prompt(env, s["question"]))
        _print(env)
        return 0
    if args.cmd == "brief":
        st = _load(args.state)
        b = persistence.reconstruction_brief(st)
        _print(b)
        print("\n" + persistence.render_brief_prompt(b))
        return 0
    if args.cmd == "egate":
        st = _load(args.state)
        _print(persistence.evidence_gate(st))
        return 0
    if args.cmd == "policy":
        s = _load(args.spec)
        _print(reasoning_budget.think_policy(s.get("task")))
        if s.get("prompt") is not None:
            print("\n" + reasoning_budget.render_policy_prompt(
                s["prompt"], s.get("max_iterations", 3),
                s.get("test_cases")))
        return 0
    if args.cmd == "iters":
        r = reasoning_budget.evaluate_iterations(_text(args.file), args.max)
        _print(r)
        return 0 if r["final_ok"] and r["within_budget"] else 1
    if args.cmd == "ckpt-make":
        st = _load(args.state)
        r = persistence.make_checkpoint(args.dir, args.session, st)
        _print(r)
        return 0
    if args.cmd == "ckpt-latest":
        r = persistence.latest_checkpoint(args.dir, args.session)
        if r["found"]:
            _print({"found": True, "path": r["path"], "seq": r["seq"],
                    "state_sha256": r["state_sha256"],
                    "skipped": r["skipped"], "state": r["state"]})
            return 0
        _print(r)
        return 3
    if args.cmd == "memory":
        ms = MemoryStore(args.dir)
        if args.op == "ingest":
            if not (args.text and args.klass and args.source):
                print("--text --class --source obligatorios", file=sys.stderr)
                return 1
            _print(ms.ingest(args.text, args.klass, args.source))
            return 0
        if args.op == "query":
            _print(ms.query(klass=args.klass))
            return 0
        _print(ms.index())
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
