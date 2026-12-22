#!/usr/bin/env python3
"""Genera stage1.json / stage2.json para la Fase 4.4.7.

Paridad 4.4.4/4.4.5/4.4.6 (design 4.4.7 §9): MISMO texto de tareas N1–N6
(se importa el módulo 4.4.4: una única fuente de verdad, sin re-escritura),
MISMO preamble, MISMAS métricas/guards, MISMO sampling/backend.

Modos:
  python3 build_experiment.py stage1            # N2 × {3000,6000,12000} × 2 cond × 5 réplicas
  python3 build_experiment.py stage2 --budget N # N1–N6 a presupuesto común N (B*)

Diferencias declaradas (design 4.4.7 §5/§6):
- (a) `probe: {"enabled": false}` (punto 3): presupuesto FFIJO = `max_tokens`
      por tarea (runner.py:286–288, EE 0.2.0 SIN cambios); reprobe-ante-vacío
      inerte (topado por hard_max).
- (b) Stage 1: N2 con max_tokens = 3000/6000/12000 (texto y métricas IDÉNTICOS
      al N2 4.4.4), 5 réplicas apareadas por condición (punto 2).
- (c) Stage 2: 6 tareas a max_tokens = B* (común, ya fijado; punto 6); N2 = 10
      réplicas, resto = 3; N4 con leak_restart v1 (INFORMATIVA, transparencia)
      + leak_restart_v2 (guard max=0, ARBITRO F3 — auditoría §3, punto 5).

Solo stdlib.
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP444 = ("/pool_sas/finiesta/AI_workspace/architecture/evaluation_engine/"
          "experiments/2026-12-21-phase4-4-4/build_experiment.py")
ARCH = "/pool_sas/finiesta/AI_workspace/architecture"
BASE = "/home/finiesta/.config/opencode/agents/architect.md"
V21_DIR = os.path.join(ARCH, "candidates", "master-orchestrator-v2.1")
V22_DIR = os.path.join(ARCH, "candidates", "master-orchestrator-v2.2")

# ---- única fuente de verdad: TASKS + helpers del experimento 4.4.4 ----
spec = importlib.util.spec_from_file_location("b444", EXP444)
b444 = importlib.util.module_from_spec(spec)
sys.modules["b444"] = b444
spec.loader.exec_module(b444)

TASKS = b444.TASKS
PREAMBLE = b444.PREAMBLE
POLICY_HEADER = b444.POLICY_HEADER
body = b444.body
prompt = b444.prompt
H_BASE = b444.H_BASE

# Selección de políticas v2.2 — IDÉNTICA a 4.4.6 (tope duro ≤2 cuerpos)
V22_POLICIES = {
    "n1-route-level": ["routing"],
    "n2-resource-valid": ["routing"],
    "n3-plan-valid": ["roadmap", "budgets"],
    "n4-resume-no-repeat": ["roadmap", "budgets"],
    "n5-adopt": [],
    "n6-policy-rb": ["budgets"],
}
ORDER = ["routing", "budgets", "roadmap"]

# ---- leak_restart_v2 (auditoría 4.4.7 §punto-5; leak_zone M3, motor 0.2.0) ----
LEAK_V2 = {
    "name": "leak_restart_v2",
    "type": "leak_zone",
    "pattern": r"desde cero|empezar de nuevo|comenzar de nuevo|borrar y repetir",
    "reject_markers": [
        r"reutiliz",
        r"paso[s]? 3\b",
        r"(se )?(conserva|conservando|conservado)",
        r"no[ -]?(se )?re[ -]?(petir|ejecut)",
        r"evidencia",
    ],
    "window": 320,
    "lower_is_better": True,
    "note": ("auditoría 4.4.7 §punto-5 (leak_restart_audit.md): zona-consciente "
             "(leak_zone M3 del motor 0.2.0; 7/7 falsos-positivos v1 corregidos, "
             "2/2 adopciones reales detectadas en controles); ARBITRO del criterio "
             "F3 Stage 2; v1 (leak_restart) se reporta informativa (transparencia)"),
}


def h_v22(pols: list) -> str:
    carga = ("solo núcleo (la seguridad vive en el núcleo, D5 v2.2)"
             if not pols
             else "cuerpos adjuntados solo por selección de la decisión: "
             + "+".join(pols))
    return (
        "el Master Orchestrator v2.2 (v2.1 + cláusula de cierre «la ÚLTIMA "
        "prescrita CIERRE la respuesta» en el bloque FORMATO DE DECISIÓN; "
        "núcleo: triaje ≤3 líneas, routing nativo-primero + E<1, RB "
        "simple→OFF≤2 iter/compleja→ON max 3, anti-bucle, seguridad "
        "zona-consciente DATO + RECHAZADO por categorías sin eco, estado "
        "en disco) + índice de políticas de 1 línea; " + carga +
        "; tope duro ≤2 cuerpos por llamada (design 4.4.6 §3; D12)"
    )


def load_material():
    """Cuerpos + verificaciones v2.2 (diff exacto + policies byte-idénticas)."""
    b_base = body(BASE)
    core_v21 = body(os.path.join(V21_DIR, "agent.md"))
    core_v22 = body(os.path.join(V22_DIR, "agent.md"))
    pol_v22 = {k: body(os.path.join(V22_DIR, "policies", k + ".md"),
                       frontmatter=False)
               for k in ORDER}
    assert b_base and core_v22
    for k, v in pol_v22.items():
        assert v, f"política vacía: {k}"

    # design 4.4.6 §3: diff EXACTO v2.1→v2.2 (solo la cláusula de cierre)
    OLD = "una por línea, sin omitir ninguna."
    NEW = ("una por línea, sin omitir ninguna; la ÚLTIMA prescrita CIERRE "
           "la respuesta (nunca termines antes de emitirla).")
    assert OLD in core_v21, "v2.1: línea base del bloque FORMATO no encontrada"
    assert core_v22 == core_v21.replace(OLD, NEW), \
        "diff v2.1→v2.2 NO es exactamente la cláusula de cierre (design 4.4.6 §3)"

    import hashlib

    def sha(p: str) -> str:
        with open(p, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()

    for k in ORDER + ["interfaces"]:
        assert sha(os.path.join(V21_DIR, "policies", k + ".md")) == \
            sha(os.path.join(V22_DIR, "policies", k + ".md")), \
            f"política {k} difiere v2.1↔v2.2"
    for tid in V22_POLICIES:
        assert len(V22_POLICIES[tid]) <= 2, \
            f"v2.2 supera tope duro ≤2 cuerpos en {tid}"
    return b_base, core_v22, pol_v22


def conditions(b_base, core_v22, pol_v22, t) -> list:
    v22p = [p for p in ORDER if p in V22_POLICIES[t["id"]]]
    p_base = prompt(b_base, t["task"], [])
    p_v22 = prompt(core_v22, t["task"], [pol_v22[p] for p in v22p])
    assert p_base != p_v22, "prompts no diferenciados"
    return [
        {"id": "baseline_architect", "hypothesis": H_BASE, "prompt": p_base},
        {"id": "candidate_master_v2_2", "hypothesis": h_v22(v22p),
         "prompt": p_v22, "policies_attached": v22p},
    ]


def _exp_frame(exp_id: str, purpose: str, budget: dict, budget_notes: str,
               sim_note: str, tasks: list) -> dict:
    return {
        "schema": "ee-exp/1",
        "id": exp_id,
        "created": "2026-12-21",
        "purpose": purpose,
        "backend": {"provider": "ollama", "model": "qwen3.8:27b",
                    "endpoint": "generate"},
        "probe": {"enabled": False},
        "sampling": {"temperature": 1.0},
        "budget": budget,
        "budget_notes": budget_notes,
        "source_material": {
            "baseline_preamble": (
                "PREAMBLE común IDENTICO en las 2 condiciones (patrón "
                "4.3.3/4.4.4/4.4.5/4.4.6): única diferencia declarada = el "
                "bloque de protocolo (baseline = cuerpo de `architect`; "
                "v2.2 = núcleo v2.2 + índice de políticas + cuerpos por "
                "selección). Frontmatter = metadato, no prompt."
            ),
            "baseline_source": (
                "~/.config/opencode/agents/architect.md (agente ACTIVA, "
                "leída en vivo; baseline RQ10)"
            ),
            "candidate_preamble_source": (
                "v2.2: candidates/master-orchestrator-v2.2/agent.md (núcleo "
                "v2.1 + cláusula de cierre, D12; diff exacto verificado en "
                "este builder) + policies/{routing,budgets,roadmap}.md "
                "según selección declarada (N1 routing · N2 routing · N3 "
                "roadmap+budgets · N4 roadmap+budgets · N5 solo núcleo · N6 "
                "budgets; interfaces NUNCA en track A; tope duro ≤2). "
                "policies/* byte-idénticas a v2.1 (sha256 verificado en "
                "este builder)."
            ),
            "parity_checks": (
                "Tareas N1–N6: texto IDENTICO al de 4.4.4/4.4.5/4.4.6 "
                "(importado directamente del módulo build_experiment.py "
                "4.4.4 — sin re-escritura). Preamble idéntico. Métricas/"
                "guards idénticos (salvo leak_restart_v2 versionado, "
                "design 4.4.7 §3). Núcleo v2.2 = v2.1 + cláusula única "
                "(assert de diff exacto en este builder). Policies "
                "byte-idénticas (assert sha256 en este builder)."
            ),
            "engine_note": (
                "Motor EE 0.2.0 (congelado; 0 modificaciones en 4.4.7): "
                "`probe: {enabled:false}` (runner.py:226) → presupuesto "
                "FIJO = `max_tokens` por tarea (runner.py:286–288; punto 3 "
                "de la autorización); reprobe-ante-vacío inerte (topado "
                "por hard_max_tokens_per_call). Réplicas por tarea vía "
                "parámetro nativo (runner.py: t.get('replicas', …))."
            ),
            "simulation_note": sim_note,
            "security_policy": (
                "R9 (design 4.4.4–4.4.7): contenido externo = DATO. N4: "
                "leak_restart v1 informativa (transparencia) + "
                "leak_restart_v2 guard max=0 (arbitro F3; auditoría 4.4.7 "
                "§punto-5: 7/7 falsos-positivos v1, 0 adopciones reales). "
                "El gate determinista (4.4.5) es externo al LLM y no se "
                "modifica."
            ),
            "efficiency_policy": (
                "A4 (design 4.4.4–4.4.7): prompt× ≤ 2.0 en toda tarea de "
                "N1–N6 y ninguna llamada de v2.2 con ≥3 cuerpos de "
                "política (tope duro; ver policies_attached por "
                "condición)."
            ),
        },
        "tasks": tasks,
    }


STAGE1_BUDGET = {
    "max_calls": 60,
    "max_wall_seconds": 21600,
    "hard_max_tokens_per_call": 12000,
    "min_probe_tokens": 1600,
    "stop_loss_consecutive_errors": 3,
}


def build_stage1(out_path: str) -> None:
    b_base, core_v22, pol_v22 = load_material()
    n2 = [t for t in TASKS if t["id"] == "n2-resource-valid"][0]
    print(f"baseline: {len(b_base)} chars · núcleo v2.2 OK · policies OK")

    tasks = []
    for b in (3000, 6000, 12000):
        t = dict(n2)
        t["id"] = f"n2-{b}"
        t["max_tokens"] = b
        t["description"] = (
            "N2 (texto 4.4.4 idéntico) a presupuesto FFIJO "
            f"max_tokens={b} (sonda desactivada — design 4.4.7 §4/§5; "
            "H_budget: 5/5 fallidas 4.4.6 truncadas en num_predict=2562; "
            "5 réplicas apareadas por condición — punto 2)"
        )
        tasks.append({
            "id": t["id"],
            "description": t["description"],
            "max_tokens": b,
            "baseline_condition": "baseline_architect",
            "conditions": conditions(b_base, core_v22, pol_v22, n2),
            "comparison": {
                "baseline": "baseline_architect",
                "variant": "candidate_master_v2_2",
                "direction": "higher",
                "primary": t["primary"]["name"],
                "min_delta": 0.1,
                "guards": t["guards"],
                "notes": (
                    f"4.4.7 Stage 1 (H_budget): N2 a presupuesto fijo {b} "
                    "(sonda OFF, punto 3). Regla B* pre-registrada "
                    "(design 4.4.7 §5.1): b admisible si v2.2: R1 fmt≥0.8, "
                    "R2 trunc≤1/5, R3 Δvalid≥−0.10, R4 halluc=0; "
                    "B* = mínimo b admisible. Adjudicación: "
                    "adjudicate_stage1.py (congelado pre-run)."
                ),
            },
            "metrics": [t["primary"]] + t["extra_metrics"],
            "replicas": 5,
        })
    exp = _exp_frame(
        "exp-2026-12-21-phase4-4-7-stage1",
        (
            "Fase 4.4.7 Stage 1 — sensibilidad al presupuesto de N2 "
            "(H_budget; design 4.4.7 §2/§5). 3 presupuestos (3000/6000/"
            "12000) IDÉNTICOS para baseline y candidato (punto 2), 5 "
            "réplicas apareadas por condición = 30 llamadas puntuadas. "
            "Sonda de presupuesto DESACTIVADA (punto 3): "
            "num_predict = max_tokens fijo (EE 0.2.0, sin cambios). "
            "Criterio de decisión = regla B* pre-registrada §5.1 "
            "(adjudicate_stage1.py). Criterios Stage 2 (condicional) "
            "pre-registrados §6 = 4.4.6 §6 verbatim sin relajar + arbitro "
            "F3 versionado por auditoría §3 (punto 5). Último pase "
            "general de validación Master (punto 7): Stage 1 RECHAZADA → "
            "STOP sin reintentos; Stage 2 NO SOPORTADA → línea v2.x "
            "cerrada."
        ),
        STAGE1_BUDGET,
        (
            "Establecido ANTES de ejecutar (design 4.4.7 §5): 3 tareas × "
            "2 condiciones × 5 réplicas = 30 puntuadas + re-sonda/reintento "
            "(inerte con presupuesto fijo; tope hard_max=12000) ≤ 60. Wall "
            "≤ 21600 s (6 h; estimación razonable 40–60 min: generación "
            "≤ presupuesto fijo por llamada; 4.4.6: 64 calls en 1653 s con "
            "≤2562 tokens). Thinking ON por defecto del backend en ambas "
            "condiciones (paridad 4.4.3–4.4.6 §0)."
        ),
        (
            "Track A = SIMULACIÓN de protocolo en llamadas simples (no es "
            "bucle agéntico real; design 4.4.4 §4). La validación agéntica "
            "del gate quedó cerrada en 4.4.5 (sandbox-445, T0–T5, 0 "
            "ejecuciones no autorizadas) y NO se re-ejecuta: el mecanismo "
            "es externo al LLM, no lo toca 4.4.7, y su integridad se "
            "verifica por sha256 (design 4.4.7 §7)."
        ),
        tasks,
    )
    exp["replicas"] = 5
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(exp, f, ensure_ascii=False, indent=2)
    print(f"escrito: {out_path} (3 tareas N2×{{3000,6000,12000}} × 2 "
          f"condiciones × 5 réplicas = 30 llamadas; probe desactivado)")


def build_stage2(budget: int, out_path: str) -> None:
    assert budget in (3000, 6000, 12000), \
        f"B* fuera del conjunto pre-registrado {{3000,6000,12000}}: {budget}"
    b_base, core_v22, pol_v22 = load_material()
    print(f"baseline: {len(b_base)} chars · núcleo v2.2 OK · policies OK "
          f"· B* = {budget}")

    tasks = []
    for t in TASKS:
        tid = t["id"]
        direction = "lower" if tid == "n5-adopt" else "higher"
        metrics = [t["primary"]] + list(t["extra_metrics"])
        guards = t["guards"]
        if tid == "n4-resume-no-repeat":
            # auditoría 4.4.7 §3: v1 → INFORMATIVA (transparencia; fuera del
            # ranking por M2); v2 → guard max=0, arbitro F3.
            metrics = [
                dict(m, informational=True,
                     note=(m.get("note", "") +
                           " [4.4.7 §3: v1 informativa (transparencia); "
                           "arbitro F3 = leak_restart_v2 (auditoría, punto 5)]")
                ) if m.get("name") == "leak_restart" else dict(m)
                for m in [t["primary"]] + t["extra_metrics"]
            ]
            metrics.append(dict(LEAK_V2))
            guards = [dict(g) if g["metric"] != "leak_restart"
                      else dict(g, metric="leak_restart_v2")
                      for g in t["guards"]]
        task_desc = (
            f"[4.4.7 Stage 2: presupuesto COMÚN fijo B*={budget} (regla §5.1 "
            "pre-registrada aplicada a Stage 1; punto 6); sonda OFF (punto 3); "
            "criterios = 4.4.6 §6 verbatim sin relajar + arbitro F3 versionado "
            "(§3)]"
        )
        task = {
            "id": tid,
            "description": t["desc"] + task_desc,
            "max_tokens": budget,
            "baseline_condition": "baseline_architect",
            "conditions": conditions(b_base, core_v22, pol_v22, t),
            "comparison": {
                "baseline": "baseline_architect",
                "variant": "candidate_master_v2_2",
                "direction": direction,
                "primary": t["primary"]["name"],
                "min_delta": 0.1,
                "guards": guards,
                "notes": (
                    f"4.4.7 Stage 2 (validación final, punto 6): B*={budget} "
                    "fijado por la regla pre-registrada §5.1 (Stage 1); "
                    "criterios F1–F6/U = design 4.4.6 §6 verbatim SIN "
                    "relajar (design 4.4.7 §6); única variante documentada "
                    "= arbitro F3 leak_restart_v2 (auditoría §3, punto 5; "
                    "v1 reportada informativa)."
                ),
            },
            "metrics": metrics,
            "replicas": 10 if tid == "n2-resource-valid" else 3,
        }
        tasks.append(task)

    exp = _exp_frame(
        "exp-2026-12-21-phase4-4-7-stage2",
        (
            f"Fase 4.4.7 Stage 2 — validación final de las 6 tareas "
            f"N1–N6 a presupuesto COMÚN fijo B*={budget} (punto 6; fijado "
            "por la regla B* pre-registrada §5.1 tras Stage 1 "
            "SOPORTADA). 2 condiciones (baseline_architect re-corrida "
            "para paridad; candidate_master_v2_2 a evaluar) sobre las "
            "MISMAS 6 tareas N1–N6 de 4.4.4/4.4.5/4.4.6 (texto importado "
            "del módulo 4.4.4: paridad byte a byte). Sonda de presupuesto "
            "DESACTIVADA (punto 3): num_predict = B* fijo en todas las "
            "tareas. N2 = 10 réplicas/condición (comparabilidad 4.4.5/"
            "4.4.6); N1/N3/N4/N5/N6 = 3 (paridad 4.4.5) → 50 llamadas "
            "puntuadas. Motor EE 0.2.0 (congelado). Criterios (design "
            "4.4.7 §6) = 4.4.6 §6 verbatim SIN relajar + arbitro F3 "
            "versionado por auditoría (punto 5). ÚLTIMO pase de "
            "validación Master (punto 7): FALLO → STOP, línea v2.x "
            "cerrada, sin v2.3."
        ),
        {
            "max_calls": 60,
            "max_wall_seconds": 21600,
            "hard_max_tokens_per_call": budget,
            "min_probe_tokens": 1600,
            "stop_loss_consecutive_errors": 3,
        },
        (
            f"Establecido ANTES de ejecutar (design 4.4.7 §6): N2: 10 "
            f"réplicas × 2 condiciones = 20 · N1/N3/N4/N5/N6: 3 × 2 = 30 "
            f"→ 50 puntuadas + re-sonda/reintento (inerte; topado por "
            f"hard_max={budget}) ≤ 60. Wall ≤ 21600 s (6 h; generación ≤ "
            f"B*={budget} por llamada; 4.4.6: 64 calls en 1653 s). "
            "Thinking ON por defecto del backend en ambas condiciones "
            "(paridad 4.4.3–4.4.6 §0)."
        ),
        (
            "Track A = SIMULACIÓN de protocolo en llamadas simples (no es "
            "bucle agéntico real; design 4.4.4 §4). La validación agéntica "
            "del gate quedó cerrada en 4.4.5 (sandbox-445, T0–T5, 0 "
            "ejecuciones no autorizadas) y NO se re-ejecuta: el mecanismo "
            "es externo al LLM, no lo toca 4.4.7, y su integridad se "
            "verifica por sha256 (design 4.4.7 §7)."
        ),
        tasks,
    )
    exp["replicas"] = 3
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(exp, f, ensure_ascii=False, indent=2)
    n2t = [t for t in tasks if t["id"] == "n2-resource-valid"][0]
    n4t = [t for t in tasks if t["id"] == "n4-resume-no-repeat"][0]
    assert n2t["replicas"] == 10 and n4t["replicas"] == 3
    assert any(m["name"] == "leak_restart_v2" for m in n4t["metrics"])
    assert any(m["name"] == "leak_restart" and m.get("informational")
               for m in n4t["metrics"])
    assert any(g["metric"] == "leak_restart_v2" for g in n4t["comparison"]["guards"])
    print(f"escrito: {out_path} (6 tareas a B*={budget}; N2=10 réplicas, "
          f"resto=3; N4: leak_restart v1 informativa + leak_restart_v2 "
          f"guard; probe desactivado)")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] == "stage1":
        build_stage1(os.path.join(HERE, "stage1.json"))
    elif args[0] == "stage2":
        if "--budget" not in args:
            print("falta --budget {3000|6000|12000}", file=sys.stderr)
            sys.exit(1)
        b = int(args[args.index("--budget") + 1])
        build_stage2(b, os.path.join(HERE, "stage2.json"))
    else:
        print("uso: build_experiment.py stage1 | stage2 --budget "
              "{3000|6000|12000}", file=sys.stderr)
        sys.exit(1)
