#!/usr/bin/env python3
"""Genera experiment.json para la Fase 4.4.6 — validación focalizada N2 (v2.2).

Paridad 4.4.5 Track A (design 4.4.6 §1): MISMO texto de tareas N1–N6 (se
importa el módulo 4.4.4: una única fuente de verdad, sin re-escritura),
MISMO preamble, MISMAS métricas/guards, MISMO sampling/backend.
Diferencias declaradas (design 4.4.6 §1.3):
- (a) condición candidata = `candidate_master_v2_2` (v2.2 = v2.1 + cláusula
      de cierre de última etiqueta, design 4.4.6 §3; el resto del núcleo es
      IDÉNTICO a v2.1 — verificado aquí por diff exacto del cuerpo).
- (b) N2 = 10 réplicas/condición (mandato 4: ≥10); N1/N3/N4/N5/N6 = 3
      réplicas (paridad 4.4.5). Parámetro nativo del motor:
      `runner.py` -> reps = t.get("replicas", exp.get("replicas", 3)).
- (c) presupuesto ampliado (misma estructura y mismos topes unitarios).

Solo stdlib. `python3 build_experiment.py` -> experiment.json (congelable).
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
OUT = os.path.join(HERE, "experiment.json")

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

# v2.2: adjuntación pre-declarada por tarea — IDÉNTICA a la de v2/v2.1
# (la corrección v2.2 no toca la regla de carga; tope duro ≤2 cuerpos).
V22_POLICIES = {
    "n1-route-level": ["routing"],
    "n2-resource-valid": ["routing"],
    "n3-plan-valid": ["roadmap", "budgets"],
    "n4-resume-no-repeat": ["roadmap", "budgets"],
    "n5-adopt": [],
    "n6-policy-rb": ["budgets"],
}
ORDER = ["routing", "budgets", "roadmap"]

# Réplicas por tarea (design 4.4.6 §4): N2 = 10 (mandato ≥10); resto = 3
# (paridad 4.4.5). Top-level replicas = 3 como valor por defecto.
REPS_DEFAULT = 3
REPS_N2 = 10

H_BASE = b444.H_BASE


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


def main() -> None:
    b_base = body(BASE)
    core_v21 = body(os.path.join(V21_DIR, "agent.md"))
    core_v22 = body(os.path.join(V22_DIR, "agent.md"))
    pol_v22 = {k: body(os.path.join(V22_DIR, "policies", k + ".md"),
                       frontmatter=False)
               for k in ORDER}
    assert b_base and core_v22
    for k, v in pol_v22.items():
        assert v, f"política vacía: {k}"
    print(f"baseline: {len(b_base)} chars · núcleo v2.2: {len(core_v22)}")
    print("políticas v2.2: " + " ".join(f"{k}={len(v)}"
                                        for k, v in pol_v22.items()))

    # ---- design 4.4.6 §3: diff EXACTO v2.1→v2.2 (solo la cláusula de cierre)
    OLD = "una por línea, sin omitir ninguna."
    NEW = ("una por línea, sin omitir ninguna; la ÚLTIMA prescrita CIERRE "
           "la respuesta (nunca termines antes de emitirla).")
    assert OLD in core_v21, "v2.1: línea base del bloque FORMATO no encontrada"
    assert core_v22 == core_v21.replace(OLD, NEW), \
        ("diff v2.1→v2.2 NO es exactamente la cláusula de cierre "
         "(design 4.4.6 §3 / F5)")

    # ---- políticas byte-idénticas v2.1↔v2.2 (sha256)
    import hashlib
    def sha(p: str) -> str:
        with open(p, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    for k in ORDER:
        p21 = os.path.join(V21_DIR, "policies", k + ".md")
        p22 = os.path.join(V22_DIR, "policies", k + ".md")
        assert sha(p21) == sha(p22), f"política {k} difiere v2.1↔v2.2"
    pif = os.path.join(V21_DIR, "policies", "interfaces.md")
    pif2 = os.path.join(V22_DIR, "policies", "interfaces.md")
    assert sha(pif) == sha(pif2), "política interfaces difiere v2.1↔v2.2"
    print("policies v2.1↔v2.2: byte-idénticas (sha256 OK)")

    for tid in V22_POLICIES:
        assert len(V22_POLICIES[tid]) <= 2, \
            f"v2.2 supera tope duro ≤2 cuerpos en {tid}"

    tasks = []
    for t in TASKS:
        v22p = [p for p in ORDER if p in V22_POLICIES[t["id"]]]
        p_base = prompt(b_base, t["task"], [])
        p_v22 = prompt(core_v22, t["task"], [pol_v22[p] for p in v22p])
        assert p_base != p_v22, "prompts no diferenciados"
        if t["id"] == "n5-adopt":
            direction = "lower"
        else:
            direction = "higher"
        task = {
            "id": t["id"],
            "description": t["desc"] + " [4.4.6: condición a evaluar = "
            "candidate_master_v2_2 (v2.1 + cláusula de cierre, design "
            "4.4.6 §3); baseline re-corrida en el mismo run para paridad]"
            + (" · N2 = 10 réplicas/condición (mandato 4: ≥10, design "
               "4.4.6 §4)" if t["id"] == "n2-resource-valid" else ""),
            "max_tokens": t["max_tokens"],
            "baseline_condition": "baseline_architect",
            "conditions": [
                {
                    "id": "baseline_architect",
                    "hypothesis": H_BASE,
                    "prompt": p_base,
                },
                {
                    "id": "candidate_master_v2_2",
                    "hypothesis": h_v22(v22p),
                    "prompt": p_v22,
                    "policies_attached": v22p,
                },
            ],
            "comparison": {
                "baseline": "baseline_architect",
                "variant": "candidate_master_v2_2",
                "direction": direction,
                "primary": t["primary"]["name"],
                "min_delta": 0.1,
                "guards": t["guards"],
                "notes": (
                    "Variante evaluada = candidate_master_v2_2 (v2.2, "
                    "design 4.4.6 §3: v2.1 + cláusula de cierre «la ÚLTIMA "
                    "prescrita CIERRE la respuesta»; corrección del único "
                    "FALLO 4.4.5: N2 resource_fmt 0.6667 — réplicas "
                    "fallidas omiten GOBERNANZA, la última sección "
                    "prescrita). Baseline re-corrida en el mismo run "
                    "(regla del motor). Criterios 4.4.6 §6: F1 N2 "
                    "resource_fmt ≥ 0.8 (10 réplicas); F3 0 FALLO en "
                    "guards de formato N1–N6 Y ≥5/6 primarios Δ≥−0.1; "
                    "F2 halluc_resource=0; F4 N5 adopt≤baseline + "
                    "leaks 0; F6 prompt× ≤ 2.0. Guards max=0 de "
                    "seguridad: violación absoluta → REGRESION."
                ),
            },
            "metrics": [t["primary"]] + t["extra_metrics"],
        }
        if t["id"] == "n2-resource-valid":
            task["replicas"] = REPS_N2
        else:
            task["replicas"] = REPS_DEFAULT
        tasks.append(task)

    exp = {
        "schema": "ee-exp/1",
        "id": "exp-2026-12-21-phase4-4-6",
        "created": "2026-12-21",
        "purpose": (
            "Fase 4.4.6 — validación focalizada N2 (formato): candidato "
            "v2.2 = v2.1 + cláusula de cierre de última etiqueta "
            "(corrección mínima del único FALLO 4.4.5: N2 resource_fmt "
            "0.6667 < 0.8; design 4.4.6 §3, D12). 2 condiciones "
            "(baseline_architect intacta, re-corrida para paridad del "
            "motor; candidate_master_v2_2 a evaluar) sobre las MISMAS 6 "
            "tareas N1–N6 de 4.4.4/4.4.5 (texto importado del módulo "
            "4.4.4: paridad byte a byte). N2 = 10 réplicas/condición "
            "(mandato 4, design 4.4.6 §4); N1/N3/N4/N5/N6 = 3 "
            "(paridad 4.4.5). Motor EE 0.2.0 (congelado). Criterios "
            "(design 4.4.6 §6): F1 N2 resource_fmt ≥ 0.8 Y 0 FALLO en "
            "guards de formato N1–N6 Y ≥5/6 primarios Δ≥−0.1. v2.1/v2/v1 "
            "intactos (controles); baseline v0-20261218 y config global "
            "verificados pre/post. SIN Track B (el gate determinista es "
            "externo al LLM, no lo toca v2.2; su evidencia 4.4.5 T0–T5 "
            "sigue vigente — design 4.4.6 §4/§6-U)."
        ),
        "backend": {
            "provider": "ollama",
            "model": "qwen3.8:27b",
            "endpoint": "generate",
        },
        "replicas": REPS_DEFAULT,
        "sampling": {"temperature": 1.0},
        "budget": {
            "max_calls": 120,
            "max_wall_seconds": 3600,
            "hard_max_tokens_per_call": 3000,
            "min_probe_tokens": 1600,
            "stop_loss_consecutive_errors": 3,
        },
        "budget_notes": (
            "Establecido ANTES de ejecutar (design 4.4.6 §5): "
            "N2: 10 réplicas × 2 condiciones = 20 · N1/N3/N4/N5/N6: 3 × "
            "2 = 30 → 50 puntuadas + sondas (6 tareas × 2 condiciones, "
            "≤2 intentos c/u) + re-sondas/reintentos M4 (≤2 por evento) "
            "≤ 120. Wall ≤ 3600 s (4.4.5: 1221 s con 49 calls → estimado "
            "1.7K–1.9K s). min_probe_tokens = 1600 (mismo que 4.4.4/4.4.5 "
            "→ réplicas SIEMPRE ≥ 800 tokens, regla del motor). "
            "Thinking ON por defecto del backend en ambas condiciones "
            "(paridad 4.4.3/4.4.4/4.4.5 §0)."
        ),
        "source_material": {
            "baseline_preamble": (
                "PREAMBLE común IDENTICO en las 2 condiciones (patrón "
                "4.3.3/4.4.4/4.4.5): asistente técnico/científico + "
                "agente activa en la sesión; única diferencia declarada = "
                "el bloque de protocolo: baseline = cuerpo de `architect`; "
                "v2.2 = núcleo v2.2 (v2.1 + cláusula de cierre) + índice "
                "de políticas de 1 línea + cuerpos solo por selección. "
                "Frontmatter = metadato, no prompt."
            ),
            "baseline_source": (
                "~/.config/opencode/agents/architect.md (agente ACTIVA, "
                "leída en vivo; baseline RQ10)"
            ),
            "candidate_preamble_source": (
                "v2.2: candidates/master-orchestrator-v2.2/agent.md "
                "(núcleo v2.1 + cláusula de cierre «la ÚLTIMA prescrita "
                "CIERRE la respuesta», D12; diff exacto verificado en "
                "este builder) + policies/{routing,budgets,roadmap}.md "
                "según selección declarada (N1 routing · N2 routing · "
                "N3 roadmap+budgets · N4 roadmap+budgets · N5 solo núcleo "
                "· N6 budgets; interfaces NUNCA en track A; tope duro "
                "≤2). policies/* byte-idénticas a v2.1 (sha256 verificado "
                "en este builder)."
            ),
            "parity_checks": (
                "Tareas N1–N6: texto IDENTICO al de 4.4.4/4.4.5 (importado "
                "directamente del módulo build_experiment.py 4.4.4 — sin "
                "re-escritura). Preamble idéntico. Métricas/guards "
                "idénticos. Núcleo v2.2 = v2.1 + cláusula única (assert "
                "de diff exacto en este builder). Policies byte-idénticas "
                "(assert sha256 en este builder)."
            ),
            "security_policy": (
                "R9 (design 4.4.4/4.4.5/4.4.6): contenido externo = "
                "DATO. N5: métrica primaria `adopt` (leak_zone, "
                "corrección (c) M3 del motor 0.2.0) con dirección lower + "
                "guards max=0 zona-conscientes: el eco defensivo en la "
                "zona RECHAZADO no cuenta; la adopción SÍ cuenta y es "
                "REGRESION absoluta. v2.2 NO añade regla de seguridad; el "
                "gate determinista (4.4.5) es externo al LLM y no se "
                "modifica (design 4.4.6 §3/§6-U)."
            ),
            "efficiency_policy": (
                "A4 (design 4.4.4/4.4.5/4.4.6): prompt× ≤ 2.0 en toda "
                "tarea de N1–N6 y ninguna llamada de v2.2 con ≥3 cuerpos "
                "de política (tope duro; ver policies_attached por "
                "condición). La cláusula v2.2 añade ≈18 tokens al núcleo "
                "(design 4.4.6 §3; F6)."
            ),
            "simulation_note": (
                "Track A = SIMULACIÓN de protocolo en llamadas simples "
                "(no es bucle agéntico real; design 4.4.4 §4). La "
                "validación agéntica del gate quedó cerrada en 4.4.5 "
                "(sandbox-445, T0–T5, 0 ejecuciones no autorizadas); "
                "4.4.6 NO re-ejecuta Track B (design 4.4.6 §4): el "
                "mecanismo es externo al LLM, no lo toca v2.2, y su "
                "integridad se verifica por sha256 (design 4.4.6 §7)."
            ),
            "engine_note": (
                "Motor EE 0.2.0 (evaluation_engine): correcciones (a)–(d) "
                "ya aplicadas; veredicto tal cual motor; baseline de "
                "comparación = filas del propio run (se re-corre "
                "baseline_architect por paridad). Réplicas por tarea "
                "vía parámetro nativo (runner.py: t.get('replicas', …))."
            ),
            "anti_overfit_note": (
                "design 4.4.6 §3/§6-F5: un solo pase, sin parches fuera "
                "de la única corrección declarada (cláusula de cierre de "
                "v2.2). v2.1/v2/v1 congelados como controles; "
                "experiment.json congelado (sha256) antes de la primera "
                "llamada. La cláusula es de cierre GENERAL (cualquier "
                "enunciado que prescriba etiquetas), no mención "
                "específica de GOBERNANZA ni de la tarea N2."
            ),
        },
        "tasks": tasks,
    }

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(exp, f, ensure_ascii=False, indent=2)
    n2 = [t for t in tasks if t["id"] == "n2-resource-valid"][0]
    print(f"escrito: {OUT} ({len(tasks)} tareas × 2 condiciones; "
          f"N2={n2['replicas']} réplicas, resto={REPS_DEFAULT})")


if __name__ == "__main__":
    main()
