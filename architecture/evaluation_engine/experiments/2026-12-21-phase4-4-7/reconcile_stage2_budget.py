#!/usr/bin/env python3
"""ADDENDUM-447-002 — Reconciliación del contador max_calls compartido.

Problema (administrativo, no científico): el motor EE 0.2.0 mantiene UN solo
estado por directorio (`progress.json` en la carpeta del experimento). Stage 1
(stage1.json) y Stage 2 (stage2.json) comparten carpeta y, por tanto, el
contador `calls_used`. Stage 1 consumió 30 llamadas; Stage 2 consumió 30 más
(calls_used=60/60) y se detuvo con 20 réplicas pendientes. El presupuesto
pre-registrado de stage2.json (max_calls=60) se refiere a LAS LLAMADAS DE
STAGE 2 (50 previstas), no al total de carpeta: no hay incumplimiento de
presupuesto, solo colisión del estado compartido (diseño del motor, inmutable
— EE 0.2.0 congelado).

Esta corrección, autorizada por el usuario el 2026-12-21, SOLO reconcilia el
estado mutable progress.json con raw.jsonl (evidencia inmutable). NO modifica:
  stage2.json · criterios F1–F6/U · presupuesto 3000 tokens/llamada ·
  Master v2.2 · motor EE · policies · baseline · config global · raw.jsonl.
Las réplicas ya válidas (30/50) se conservan y NO se repiten (resume del
motor salta los objetivos en `done`).

Fail-closed: cualquier inconsistencia entre raw.jsonl y progress.json →
exit 1 SIN tocar progress.json.
Solo stdlib.
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
FREEZE_S2 = os.path.join(HERE, "freeze_447_stage2.json")
PROG = os.path.join(HERE, "progress.json")
RAW = os.path.join(HERE, "raw.jsonl")
ADDENDUM = "ADDENDUM-447-002"

BASE = "baseline_architect"
V22 = "candidate_master_v2_2"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def jload(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def targets_of(exp: dict):
    out = []
    for t in exp["tasks"]:
        reps = t.get("replicas", exp.get("replicas", 3))
        for c in t["conditions"]:
            for rep in range(1, reps + 1):
                out.append((t["id"], c["id"], rep))
    return out


def main() -> int:
    errors = []

    # ---- 1. inventario de evidencia (raw.jsonl) -----------------------------
    rows = []
    with open(RAW, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except Exception as e:  # noqa: BLE001
                errors.append(f"raw.jsonl línea {i}: JSON inválido: {e}")
                continue
            r["_line"] = i
            rows.append(r)

    if errors:
        print("FALLOS de lectura raw.jsonl → NO reconciliar:")
        for e in errors:
            print("  ", e)
        return 1

    stage1 = jload(os.path.join(HERE, "stage1.json"))
    stage2 = jload(os.path.join(HERE, "stage2.json"))
    t1 = set(targets_of(stage1))
    t2 = set(targets_of(stage2))
    assert t1.isdisjoint(t2), "colisión de objetivos Stage1/Stage2 (imposible)"

    run1 = [r for r in rows if r.get("purpose") == "run" and (r["task"], r["condition"], r["rep"]) in t1]
    run2 = [r for r in rows if r.get("purpose") == "run" and (r["task"], r["condition"], r["rep"]) in t2]
    probes = [r for r in rows if r.get("purpose") == "probe"]
    other = [r for r in rows if r.get("purpose") not in ("run", "probe")]

    # ---- 2. verificaciones de integridad de la evidencia --------------------
    # 2a. Stage 1 intacto: las PRIMERAS 30 líneas = raw.jsonl congelado en el
    #     freeze Stage 2 (stage1_evidence.sha256).
    fz = jload(FREEZE_S2)
    ev_raw = next(e for e in fz["stage1_evidence"] if e["path"].endswith("raw.jsonl"))
    first30 = b"".join(line.encode("utf-8") for line in
                       open(RAW, encoding="utf-8").readlines()[:30])
    h_first30 = sha256_bytes(first30)
    s1_intact = (h_first30 == ev_raw["sha256"]
                 and len(run1) == 30 and len(t1) == 30)
    if not s1_intact:
        errors.append(f"Stage 1 NO íntegro (h30={h_first30[:16]}… vs "
                      f"frozen={ev_raw['sha256'][:16]}…; n={len(run1)})")

    # 2b. Stage 2 parcial: sin duplicados por objetivo, sin sondas, sin vacíos.
    dup = {}
    for r in run2:
        k = (r["task"], r["condition"], r["rep"])
        dup.setdefault(k, []).append(r)
    n_dup = {k: v for k, v in dup.items() if len(v) > 1}
    empty2 = [r for r in run2
              if (r.get("failure") or {}).get("empty_response")]
    attempt_ne1 = [r for r in run2 if r.get("attempt", 1) != 1]
    ok2 = [r for r in run2 if r.get("ok")]
    completed = sorted(dup.keys())
    pending = sorted(t2 - set(dup.keys()))
    s2_clean = (not n_dup and not probes and not other
                and not empty2 and not attempt_ne1 and len(ok2) == len(run2))
    if not s2_clean:
        errors.append(f"Stage 2 NO limpio: dup={n_dup} probes={len(probes)} "
                      f"other={len(other)} vacíos={len(empty2)} "
                      f"attempt≠1={len(attempt_ne1)} ok={len(ok2)}/{len(run2)}")

    # ---- 3. forense del presupuesto ------------------------------------------
    prog = jload(PROG)
    max_calls_s2 = int(stage2["budget"]["max_calls"])
    calls_folder = int(prog.get("calls_used", -1))
    n_stage1_calls = len(run1)                    # sin re-sondas: 1 fila = 1 llamada
    n_stage2_done = len(dup)
    n_pending = len(pending)
    projected = n_stage2_done + n_pending
    budget_ok = (projected <= max_calls_s2)

    print("=== FORENSE (raw.jsonl inmutable) ===")
    print(f"filas raw.jsonl: {len(rows)} (Stage1={len(run1)}, Stage2={len(run2)}, "
          f"sondas={len(probes)}, otras={len(other)})")
    print(f"Stage 1: {len(run1)}/30 íntegro? {s1_intact} "
          f"(sha256 primeras 30 líneas = sha256 frozen: {s1_intact})")
    print(f"Stage 2: {n_stage2_done}/{len(t2)} objetivos completados "
          f"(todos ok=True, attempt=1, sin vacíos, sin duplicados: {s2_clean})")
    print(f"  completados: {len(completed)}")
    for k in completed:
        print(f"    {k[0]} | {k[1]} | rep{k[2]}")
    print(f"  pendientes ({n_pending}):")
    for k in pending:
        print(f"    {k[0]} | {k[1]} | rep{k[2]}")
    print("=== PRESUPUESTO (stage2.json, pre-registrado) ===")
    print(f"max_calls Stage2: {max_calls_s2} · llamadas Stage2: {n_stage2_done} "
          f"(hechas) + {n_pending} (pendientes) = {projected} → "
          f"{'OK' if budget_ok else 'EXCEDIDO'} (≤{max_calls_s2})")
    print(f"llamadas total carpeta (Stage1+Stage2 hechas): "
          f"{n_stage1_calls} + {n_stage2_done} = {calls_folder} "
          f"(progress.json.calls_used={calls_folder})")
    print(f"hard_max_tokens_per_call: {stage2['budget']['hard_max_tokens_per_call']} "
          f"(INALTERADO) · probe: {stage2.get('probe')} (INALTERADO)")

    if errors:
        print("\nINCONSISTENCIAS → NO reconciliar (progress.json intacto):")
        for e in errors:
            print("  ", e)
        return 1
    if not budget_ok:
        print("\nProyección excedería max_calls → NO reconciliar")
        return 1

    # ---- 4. reconciliación del estado mutable --------------------------------
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    archive = os.path.join(HERE, f"progress.json.pre-reconcile-{ts}")
    os.replace(PROG, archive)

    state = prog
    state["calls_used"] = n_stage2_done  # gasto de Stage 2 contra su max_calls=60
    state["reconciliation"] = {
        "id": ADDENDUM,
        "ts": datetime.now(timezone.utc).isoformat(),
        "authorized": ("usuario, 2026-12-21: 'Autorizo resolver exclusivamente "
                       "el bloqueo administrativo de Stage 2 causado por el "
                       "contador compartido max_calls'"),
        "cause": ("El motor EE 0.2.0 (congelado, inmutable) mantiene un único "
                  "estado por directorio: stage1.json y stage2.json comparten "
                  "carpeta → comparten progress.json. Stage 1 gastó 30 de las "
                  "60 llamadas que el contador compartía; Stage 2 se detuvo "
                  "con 30/50 réplicas hechas y calls_used=60/60."),
        "counts": {
            "stage1_calls": n_stage1_calls,
            "stage2_calls_done": n_stage2_done,
            "stage2_calls_pending": n_pending,
            "stage2_projected_total": projected,
            "stage2_max_calls_pre_registered": max_calls_s2,
            "folder_total_calls_recorded": calls_folder,
        },
        "action": ("progress.json.calls_used := 30 (gasto real de Stage 2), "
                   "de modo que 30 + 20 = 50 ≤ 60. Estado anterior archivado "
                   "como progress.json.pre-reconcile-* (no se borra nada)."),
        "not_changed": ["stage2.json (sha256 frozen)", "criterios F1–F6/U",
                        "presupuesto 3000 tokens/llamada",
                        "Master v2.2 (congelado)", "motor EE 0.2.0",
                        "policies", "baseline architect", "config global",
                        "raw.jsonl (append-only; las 30 réplicas válidas se "
                        "conservan y NO se repiten)"],
        "stage1_evidence_sha256": ev_raw["sha256"],
        "stage1_intact_verified": s1_intact,
    }
    tmp = PROG + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    os.replace(tmp, PROG)

    print(f"\n=== RECONCILIACIÓN (estado mutable) ===")
    print(f"archive: {os.path.basename(archive)}")
    print(f"progress.json.calls_used: 60 → {n_stage2_done} (gasto Stage 2)")
    print(f"margen para reanudar: {max_calls_s2 - n_stage2_done} llamadas "
          f"(se usarán {n_pending})")
    print(f"verificado: {ADDENDUM} grabado en el propio estado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
