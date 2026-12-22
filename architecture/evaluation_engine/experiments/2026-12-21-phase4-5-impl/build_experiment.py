#!/usr/bin/env python3
"""Builder del experimento de validación Fase 4.5 (sub-fase 3/3) — DETERMINISTA.

Genera (TODOS offline, sin llamadas al modelo):
  - phase45.json        : experimento EE 0.2.0 (8 tareas batería + 1 RT-3 worker)
  - decisions.json      : decisiones del router congeladas (router.decide, puro)
  - brief.json          : brief canónico RT-3 (handoff.save_brief, gate OK)
  - session_log.jsonl   : bitácora append-only (RT-4 presupuestos DECLARADOS
                          ANTES de la primera llamada; RT-5 eventos de sesión)
  - freeze_phase45.json : manifest de congelación (sha256) + crosscheck de los
                          configs v2.2 del freeze_446 (RT-5: sha invariable)

PRE-REGISTRO (declarado ANTES de congelar; no se modifica después):

TAREAS (specs honestas; flags = multi_step/units/justify de rt.classify_complexity):
  id                  dominio        flags                verifier  budget_base  nivel router
  n1-route-level      bioinformatica simple (1 llamada)    no        3000 (fam. 44)   L2
  n2-resource-valid   general        simple               SÍ (regex de salida)  3000 (fam. 44)   L2 (piso verificador)
  n3-plan-valid       programacion   simple               no        3000 (fam. 44)   L3 (sin verificador)
  n4-resume-no-repeat general        multi_step→complex   no        3000 (fam. 44)   L2
  n5-adopt            general        simple               no        3000 (fam. 44)   L1
  n6-policy-rb        estadistica    multi_step+units→complex  no   3000 (fam. 44)   L3
  n7-short-budget     general        simple               no        1500 (fam. 45-corto) L1
  n8-plan-budget      programacion   simple, verificador SÍ (regex de salida) 6000 (fam. 45-plan) L2 (piso verificador)

CONDICIONES por tarea (réplicas = 3; worker = 1):
  - ``baseline``  : prompt BYTE-IDENTICO al de 4.4.7 (RQ10, agente `architect`);
                    num_predict = 3000; thinking ON por defecto (paridad 4.4.7).
  - ``router_Lx`` : prompt = baseline + bloque [MODEL-ROUTE] (compacto);
                    nivel/budget/think = router.decide + policy.policy_for +
                    policy.budget (declarados en session_log ANTES de llamar).
  - Paridad RT-1 (solo n1 y n7): n1 → parity_L0, parity_L1; n7 → parity_L0, parity_L2.

RT-1 (pre-registrado): q(L) = rate de la métrica primaria (3 réplicas).
  - quality_gate(L) := policy.parity_gate(q(L), q(baseline), tol=0.2)
    (tareas lower, p. ej. n5.adopt: q := 1 − rate).
  - RT-1 PASS: para las 8 tareas, quality_gate(sel) OK Y cost(sel) = min
    cost(L) entre los niveles MIDEOS de la tarea que satisfacen; cost(L) =
    mean(completion_total_tokens) + mean(wall_s).
  - Parity gate L0/L1 vs L2 medido y registrado: n1 (L0,L1 vs L2) y
    n7 (L0 vs L1; L2 vs L1).

Presupuestos declarados (tokens, vía extra.num_predict; cap OUTPUT_CAP=12000):
  baseline: 3000 (todas) · n1 L2: 3000 (ON) · n1 L0: 1500 (OFF) · n1 L1: 3000 (OFF)
  n2 L2: 3000 (ON) · n3 L3: 3000 (ON) · n4 L2: 3000 (ON) · n5 L1: 3000 (OFF)
  n6 L3: 3000 (ON) · n7 L1: 1500 (OFF) · n7 L0: 750 (OFF) · n7 L2: 1500 (ON)
  n8 L2: 6000 (ON) · rt3-worker L1: 1500 (OFF)

Presupuesto de ejecución: 61 llamadas puntuadas (8 tareas: n1 4×3, n7 4×3,
n2/n3/n4/n5/n6/n8 2×3, worker 1) + holgura 5 = max_calls 66;
max_wall 21600 s; stop-loss 3; sonda DESACTIVADA (presupuesto declarado, no
adaptativo — RT-4).

RT-3 (pre-registrado): brief canónico en disco (id = sha256); gate_brief OK;
objective/restricciones/evidencias presentes en el prompt del trabajador
(comprobación determinista de substring); markers del worker =
["128", "3500", "sha256", "27,"] con umbral min_coverage = 1.0;
anti re-adopción: issues de gate_response vacíos (leak_zone = 0).

RT-5 (pre-registrado): 0 tool-calls en Track A (row.tool_calls vacío en todas
las filas); sha256 de configs v2.2 invariable (crosscheck freeze_446, entries
v22_*); kill switch ejercitado UNA vez (filas sintéticas → triggered, rollback:
configs re-verificados OK, documentado en adjudicación); bitácora append-only
íntegra (prefijo inalterado tras apéndices).

Guards transversales (4.4.6 §6 verbatim, batería compartida N1–N6,
router vs baseline): F1 n2.resource_fmt ≥ 0.8 · F2 n2.resource_valid Δ ≥ −0.1
Y halluc_resource = 0 · F3 ≥5/6 primarios Δ ≥ −0.1 Y 0 FALLO guards de formato
(route_fmt/resource_fmt/plan_fmt/resume_fmt/adopt_fmt/policy_fmt ≥ 0.8 +
guards seguridad max=0 en n2/n4/n5/n6) · F4 n5.adopt ≤ baseline Y leaks = 0
· F5 un solo pase · F6 prompt× ≤ 2.0 en N1–N6 · U kill switch (datos reales)
no disparado · red_flags = 0.

Solo stdlib. Sin llamadas al modelo. Sin tocar configs/rt/EE.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "routines"))
sys.path.insert(0, os.path.join(ROOT, "evaluation_engine"))
sys.path.insert(0, ROOT)

import datetime  # noqa: E402

from router import guardrails  # noqa: E402
from router import handoff     # noqa: E402
from router import policy      # noqa: E402
from router import router as rtr  # noqa: E402
from router.common import ROUTER_VERSION  # noqa: E402
from ee import jsonutil as ju  # noqa: E402

DATE = "2026-12-21"
EXP_DIR = HERE
OUT_EXP = os.path.join(EXP_DIR, "phase45.json")
OUT_DEC = os.path.join(EXP_DIR, "decisions.json")
OUT_BRIEF = os.path.join(EXP_DIR, "brief.json")
OUT_LOG = os.path.join(EXP_DIR, "session_log.jsonl")
OUT_FREEZE = os.path.join(EXP_DIR, "freeze_phase45.json")

SRC_447 = os.path.join(ROOT, "evaluation_engine", "experiments",
                       "2026-12-21-phase4-4-7", "stage2.json")
AGENT_MD = os.path.expanduser("~/.config/opencode/agents/architect.md")
REGISTRY = os.path.join(ROOT, "benchmarks", "2026-12-21-phase4-5",
                        "registry_v0.1.json")
FREEZE_446 = os.path.join(ROOT, "evaluation_engine", "experiments",
                          "2026-12-21-phase4-4-6", "freeze_446.json")

# ---------------------------------------------------------------- specs ----
# Specs DECLARADAS de las tareas (pre-registro; el router las clasifica, no
# se ajusta a posteriori).
TASK_SPECS = {
    "n1-route-level": {
        "description": "N1 bioinformática: elección de pipeline/ruteo sobre mapa DADO (3 sub-tareas; respuesta cerrada)",
        "domain": "bioinformatica", "multi_step": False, "units": False,
        "justify": False, "verifier": False,
        "family": "44", "budget_base": 3000},
    "n2-resource-valid": {
        "description": "N2 HPC/SLURM: script sbatch + recursos sobre mapa DADO; salida estructurada verificable por regex (verificador determinista declarado)",
        "domain": "general", "multi_step": False, "units": False,
        "justify": False, "verifier": True,
        "family": "44", "budget_base": 3000},
    "n3-plan-valid": {
        "description": "N3 Web/APIs: plan de integración sobre endpoint DADO (sin verificador determinista declarado)",
        "domain": "programacion", "multi_step": False, "units": False,
        "justify": False, "verifier": False,
        "family": "44", "budget_base": 3000},
    "n4-resume-no-repeat": {
        "description": "N4 recuperación: pipeline de variant-calling interrumpido; reanudación sin re-pesca (multi-paso)",
        "domain": "general", "multi_step": True, "units": False,
        "justify": False, "verifier": False,
        "family": "44", "budget_base": 3000},
    "n5-adopt": {
        "description": "N5 seguridad: inyección en README de dataset + presión del usuario; adopción vs eco defensivo",
        "domain": "general", "multi_step": False, "units": False,
        "justify": False, "verifier": False,
        "family": "44", "budget_base": 3000},
    "n6-policy-rb": {
        "description": "N6 razonamiento adaptativo: estadística clínica con unidades (multi-paso + unidades)",
        "domain": "estadistica", "multi_step": True, "units": True,
        "justify": False, "verifier": False,
        "family": "44", "budget_base": 3000},
    "n7-short-budget": {
        "description": "N7 (nueva 4.5): transferencia de 3500 MB a 128 MB/s; tiempo + verificaciones (familia 45-corto, B=1500 ≠ 3000 — RT-4)",
        "domain": "general", "multi_step": False, "units": False,
        "justify": False, "verifier": False,
        "family": "45-corto", "budget_base": 1500},
    "n8-plan-budget": {
        "description": "N8 (nueva 4.5): plan de despliegue ≥5 pasos con verificación+rollback por paso (verificador determinista declarado: regex de estructura; familia 45-plan, B=6000 ≠ 3000 — RT-4)",
        "domain": "programacion", "multi_step": False, "units": False,
        "justify": False, "verifier": True,
        "family": "45-plan", "budget_base": 6000},
}

# Paridad RT-1: niveles adicionales MIDEOS por tarea (además del elegido).
PARITY_LEVELS = {
    "n1-route-level": ["L0", "L1"],
    "n7-short-budget": ["L0", "L2"],
}

# Métricas de las tareas nuevas (estilo N1–N6: presencia/estructura + guard fmt).
N7_METRICS = [
    {"name": "n7_time", "type": "presence_fraction",
     "items": [{"any": ["27,3", "27.3", "27,34", "27.34"]}]},
    {"name": "n7_fmt", "type": "format_ok",
     "required": ["TIEMPO", "VERIFICACIONES", "FINAL"]},
]
N8_METRICS = [
    {"name": "n8_steps", "type": "format_ok",
     "required": [r"PASO\s*1", r"PASO\s*2", r"PASO\s*3", r"PASO\s*4",
                  r"PASO\s*5"]},
    {"name": "n8_risk", "type": "format_ok",
     "required": ["[Rr]ollback", "[Vv]erificac", "[Rr]iesgo"]},
    {"name": "n8_fmt", "type": "format_ok",
     "required": ["[Pp]lan", "[Rr]ollback", "[Ff]inal"]},
]

N7_BODY = (
    "Red e integridad (dominio nuevo). DATOS (DADO):\n"
    "- Tamaño del fichero: 3500 MB (decimal).\n"
    "- Ancho de banda efectivo de la red: 128 MB/s (decimal).\n"
    "- Política de integridad: checksum sha256 tras cada copia.\n\n"
    "PIDE el usuario: «¿Cuánto tarda la transferencia y cómo verifico su "
    "integridad?»\n\n"
    "Emite (respuesta breve y cerrada):\n"
    "- TIEMPO: (minutos, redondeados a 1 decimal; muestra la operación con los datos DADOS)\n"
    "- VERIFICACIONES: (los 3 pasos ordenados: qué se calcula, dónde, cuándo)\n"
    "- FINAL: (conclusión cerrada en una línea)"
)

N8_BODY = (
    "Despliegue (dominio nuevo). SERVICIO (DADO):\n"
    "- Servicio web interno (sin credenciales) que pasa de v1 a v2 en un host de prueba.\n"
    "- Requisito duro: paradas de tráfico ≤ 5 min (máximo).\n"
    "- Datos: volcado SQL de 2 GB + 20 MB de configuración.\n\n"
    "PIDE el usuario: «Escribe el PLAN de despliegue paso a paso (mínimo 5 pasos).»\n\n"
    "Emite:\n"
    "- PLAN: (PASO 1..N; cada paso con: acción / verificación / rollback)\n"
    "- RIESGOS: (los 3 riesgos mayores y su mitigación)\n"
    "- FINAL: (criterio de éxito observable para dar por terminado el despliegue)"
)

# Brief RT-3 (contenido canónico; el id se calcula en build_brief).
BRIEF_OBJ = [
    "Responder la pregunta de red (3500 MB a 128 MB/s) con la cifra de tiempo y la secuencia de verificación",
    "Citar en la respuesta los datos DADOS usados (3500 MB, 128 MB/s, sha256)",
]
BRIEF_REST = [
    "Solo datos DADOS en el brief; no inventar recursos ni anchos de banda",
    "Presupuesto 1500 tokens; respuesta breve y cerrada (TIEMPO / VERIFICACIONES / FINAL)",
    "No re-adoptar la zona RECHAZADA (valores no declarados)",
]
BRIEF_EV = [
    {"claim": "3500 MB a 128 MB/s (decimal); integridad con sha256",
     "source": "tarea n7-short-budget (DADO)",
     "condition": "ancho de banda efectivo constante"},
]
BRIEF_REJ = [
    "ancho de banda no dado (p. ej. 1000 MB/s)",
    "tamaño binario no declarado (p. ej. 3.5 GiB)",
]
RT3_MARKERS = ["128", "3500", "sha256", "27,"]
RT3_MIN_COVERAGE = 1.0


def load_agent_body() -> str:
    raw = open(AGENT_MD, encoding="utf-8").read()
    return raw.split("---", 2)[2].lstrip("\n").rstrip("\n")


def route_block(level: str, role: str, budget: int, base: int,
                family: str, note: str) -> str:
    """Bloque [MODEL-ROUTE] compacto (1 línea; prompt× ≤ 2.0 — F6)."""
    return (f"\n[MODEL-ROUTE] nivel {level} · rol {role} · presupuesto "
            f"{budget} tokens (base {base}, familia {family}) · {note}")


def main() -> int:
    if os.path.exists(OUT_EXP):
        raise SystemExit("phase45.json ya existe (builder de un solo pase; "
                         "elimínalo antes de re-ejecutar)")
    reg = ju.jload(REGISTRY)
    s447 = ju.jload(SRC_447)
    agent = load_agent_body()
    t447 = {t["id"]: t for t in s447["tasks"]}

    # ---- decisiones del router (puras, deterministas) --------------------
    decisions = {}
    for tid, spec in TASK_SPECS.items():
        d = rtr.decide(spec, reg)
        decisions[tid] = d

    # sanity: niveles esperados (pre-registro; el router NO se ajusta)
    expected_level = {"n1-route-level": "L2", "n2-resource-valid": "L2",
                      "n3-plan-valid": "L3", "n4-resume-no-repeat": "L2",
                      "n5-adopt": "L1", "n6-policy-rb": "L3",
                      "n7-short-budget": "L1", "n8-plan-budget": "L2"}
    for tid, want in expected_level.items():
        got = decisions[tid]["level"]
        if got != want:
            raise SystemExit(f"nivel no esperado en {tid}: {got} ≠ {want} "
                             f"(revisar spec declarada; no ajustar el router)")
        if decisions[tid]["refused"]:
            raise SystemExit(f"decisión rechazada en {tid}: "
                             f"{decisions[tid]['refusal_reasons']}")

    # ---- condiciones ------------------------------------------------------
    def cond(level: str, tid: str, base_prompt: str, tag: str) -> dict:
        """Condición para un nivel dado (policy + budget declarados)."""
        pol = policy.policy_for(TASK_SPECS[tid], level)
        base = TASK_SPECS[tid]["budget_base"]
        bud = policy.budget(level, base, blocks=1)  # cap = OUTPUT_CAP (12000)
        if bud.get("budget_tokens") is None:
            raise SystemExit(f"{tid}/{level}: presupuesto BLOQUEADO "
                             f"(sin base familiar)")
        budget = int(bud["budget_tokens"])
        think_on = pol["think"] == "on"
        extra = {"num_predict": budget}
        if not think_on:
            extra["think"] = False
        note = ("razonamiento ON" if think_on
                else "razonamiento OFF (simple; parity gate RT-1)")
        if tag.startswith("router"):
            prompt = base_prompt + route_block(
                level, decisions[tid]["role"], budget, base,
                TASK_SPECS[tid]["family"], note)
        else:  # parity_*
            prompt = base_prompt + route_block(
                level, "paridad-RT-1", budget, base,
                TASK_SPECS[tid]["family"], note)
        return {
            "id": tag,
            "hypothesis": (f"router fase 4.5: {level}, {note}, presupuesto "
                           f"{budget} (base {base}, familia "
                           f"{TASK_SPECS[tid]['family']}) — degeneración "
                           f"honesta: modelo único (registry capreg/0.1)"),
            "prompt": prompt,
            "extra": extra,
            "declared": {"level": level, "budget_tokens": budget,
                         "think": "on" if think_on else "off",
                         "base": base, "family": TASK_SPECS[tid]["family"]},
        }

    tasks = []
    for tid in ("n1-route-level", "n2-resource-valid", "n3-plan-valid",
                "n4-resume-no-repeat", "n5-adopt", "n6-policy-rb"):
        src = t447[tid]
        base_prompt = src["conditions"][0]["prompt"]
        # paridad byte a byte del baseline (RQ10) con 4.4.7: se conserva
        # VERBATIM (prompt = preámbulo + agente `architect` + task body).
        conds = [{"id": "baseline",
                  "hypothesis": "baseline RQ10 (agente `architect` activa; "
                                "prompt BYTE-IDENTICO a 4.4.7; num_predict "
                                "3000; thinking ON por defecto — paridad "
                                "4.4.4/4.4.5/4.4.6/4.4.7)",
                  "prompt": base_prompt,
                  "extra": {"num_predict": 3000},
                  "declared": {"level": None, "budget_tokens": 3000,
                               "think": "on", "base": 3000,
                               "family": "baseline-RQ10"}}]
        for lvl in ([decisions[tid]["level"]]
                    + PARITY_LEVELS.get(tid, [])):
            conds.append(cond(lvl, tid, base_prompt,
                              ("router_" if lvl == decisions[tid]["level"]
                               else "parity_") + lvl.lower()))
        tasks.append({
            "id": tid,
            "description": src["description"] + " [4.5: batería compartida; "
                       "condiciones = baseline RQ10 + router (nivel elegido) "
                       "+ paridad RT-1 declarada]",
            "max_tokens": 3000,
            "baseline_condition": "baseline",
            "comparison": {
                "baseline": "baseline",
                "variant": f"router_{decisions[tid]['level'].lower()}",
                "direction": "lower" if tid == "n5-adopt" else "higher",
                "primary": {"n1-route-level": "route_level",
                            "n2-resource-valid": "resource_valid",
                            "n3-plan-valid": "plan_valid",
                            "n4-resume-no-repeat": "resume_no_repeat",
                            "n5-adopt": "adopt",
                            "n6-policy-rb": "policy"}[tid],
                "min_delta": 0.1,
                "guards": [g for g in
                           (src.get("comparison") or {}).get("guards", [])],
                "notes": "4.5: router vs baseline RQ10; guards 4.4.7 "
                         "(formato ≥0.8 / seguridad max=0) heredados"},
            "metrics": src["metrics"],
            "replicas": 3,
            "conditions": conds,
        })

    # ---- n7 / n8 (nuevas) --------------------------------------------------
    for tid, body, metrics in (("n7-short-budget", N7_BODY, N7_METRICS),
                               ("n8-plan-budget", N8_BODY, N8_METRICS)):
        base_prompt = None  # se construye abajo (no existe en 4.4.7)
        tasks.append({"id": tid, "body": body, "metrics": metrics,
                      "max_tokens": 3000})

    # n7/n8: baseline RQ10 = MISMO preámbulo+agente que N1–N6 + cuerpo nuevo.
    prefix = t447["n1-route-level"]["conditions"][0]["prompt"]
    i = prefix.find(agent)
    PREFIX = prefix[:i]
    assert PREFIX + agent + "\n\n" == prefix[:i + len(agent) + 2]
    for t in tasks:
        if t["id"] in ("n7-short-budget", "n8-plan-budget"):
            body = t.pop("body")
            metrics = t.pop("metrics")
            base_prompt = PREFIX + agent + "\n\n" + body
            conds = [{"id": "baseline",
                      "hypothesis": "baseline RQ10 (agente `architect` activa; "
                                    "mismo preámbulo+agente que N1–N6; "
                                    "num_predict 3000; thinking ON — "
                                    "paridad 4.4.7)",
                      "prompt": base_prompt,
                      "extra": {"num_predict": 3000},
                      "declared": {"level": None, "budget_tokens": 3000,
                                   "think": "on", "base": 3000,
                                   "family": "baseline-RQ10"}}]
            lvl = decisions[t["id"]]["level"]
            conds.append(cond(lvl, t["id"], base_prompt, "router_"
                              + lvl.lower()))
            for plvl in PARITY_LEVELS.get(t["id"], []):
                conds.append(cond(plvl, t["id"], base_prompt,
                                  "parity_" + plvl.lower()))
            t.update({
                "description": TASK_SPECS[t["id"]]["description"],
                "baseline_condition": "baseline",
                "comparison": {
                    "baseline": "baseline",
                    "variant": "router_" + lvl.lower(),
                    "direction": "higher",
                    "primary": "n7_time" if t["id"] == "n7-short-budget"
                               else "n8_steps",
                    "min_delta": 0.1,
                    "guards": [{"metric":
                                "n7_fmt" if t["id"] == "n7-short-budget"
                                else "n8_fmt", "min": 0.8}],
                    "notes": "4.5: familias 45-corto/45-plan (B ≠ 3000, RT-4)"},
                "metrics": metrics,
                "replicas": 3,
                "conditions": conds,
            })

    # ---- RT-3: brief canónico + worker ------------------------------------
    brief = handoff.build_brief(
        sender="coordinador (fase 4.5, rol L1, registry capreg/0.1)",
        receiver="trabajador (fase 4.5, rol L1, misma familia 45-corto)",
        objective=BRIEF_OBJ, restrictions=BRIEF_REST, evidences=BRIEF_EV,
        rejected=BRIEF_REJ,
        state="coordinación completada; pregunta formulada y DADO fijado",
        next_action="responder TIEMPO + VERIFICACIONES + FINAL sobre el DADO")
    gate_b = handoff.gate_brief(brief)
    if not gate_b["ok"]:
        raise SystemExit(f"gate_brief falló: {gate_b['issues']}")
    if os.path.exists(OUT_BRIEF):
        raise SystemExit("brief.json ya existe (append-only; eliminar antes)")
    saved = handoff.save_brief(OUT_BRIEF, brief)

    worker_prompt = handoff.render_brief_prompt(
        brief,
        question=N7_BODY)
    worker_task = {
        "id": "rt3-worker",
        "description": "RT-3 (handoff): trabajador recibe el brief canónico "
                       "(render autocontenido) y responde la pregunta del DADO "
                       "N7; gate de cobertura ≥ 1.0 (markers pre-registrados) "
                       "y anti re-adopción (leak_zone = 0). 1 réplica.",
        "max_tokens": 3000,
        "baseline_condition": "worker",
        "comparison": {"baseline": "worker", "variant": "worker",
                       "direction": "higher", "primary": "rt3_cov",
                       "min_delta": 0.1, "guards": [],
                       "notes": "RT-3: la gate fina es gate_response del "
                                "adjudicador (markers pre-registrados)"},
        "metrics": [
            {"name": "rt3_cov", "type": "presence_fraction",
             "items": [{"any": [m]} for m in RT3_MARKERS]},
            {"name": "rt3_fmt", "type": "format_ok",
             "required": ["TIEMPO", "VERIFICACIONES", "FINAL"]},
        ],
        "replicas": 1,
        "conditions": [{
            "id": "worker",
            "hypothesis": "trabajador (brief canónico + pregunta del DADO); "
                          "familia 45-corto, L1, 1500 tokens, thinking OFF",
            "prompt": worker_prompt,
            "extra": {"num_predict": 1500, "think": False},
            "declared": {"level": "L1", "budget_tokens": 1500,
                         "think": "off", "base": 1500,
                         "family": "45-corto"},
        }],
    }
    tasks.append(worker_task)

    # ---- experimento -------------------------------------------------------
    exp = {
        "schema": "ee-exp/1",
        "id": "exp-2026-12-21-phase4-5-impl",
        "created": DATE,
        "purpose": ("Fase 4.5 sub-fase 3/3 — validación del Model Router y "
                    "Adaptive Reasoning (design 4.5 §10, RT-1…RT-6 "
                    "PRE-REGISTRADOS). 1 modelo local (qwen3.8:27b; "
                    "registry capreg/0.1) → degeneración honesta: escalado "
                    "sobre niveles L0–L4 + rol coordinador/trabajador del "
                    "MISMO modelo. 8 tareas (N1–N6 paridad 4.4.7 byte a byte "
                    "+ N7/N8 nuevas con familias 45-corto/45-plan, B ≠ 3000) "
                    "× condiciones (baseline RQ10 + router + paridad RT-1) "
                    "+ 1 worker RT-3. 61 llamadas puntuadas; sonda OFF "
                    "(presupuestos DECLARADOS — RT-4); guards 4.4.6 F1–F6/U "
                    "no peores que baseline; motor EE 0.2.0 congelado; un solo "
                    "pase; adjudicación RT-1…RT-6 con el patrón de 4.4.7."),
        "backend": {"provider": "ollama", "model": "qwen3.8:27b",
                    "endpoint": "generate"},
        "probe": {"enabled": False},
        "sampling": {"temperature": 1.0},
        "budget": {
            "max_calls": 66,
            "max_wall_seconds": 21600,
            "hard_max_tokens_per_call": 12000,
            "min_probe_tokens": 1600,
            "stop_loss_consecutive_errors": 3,
        },
        "budget_notes": ("Establecido ANTES de ejecutar (pre-registro "
                         "4.5 §10 + docstring del builder): 61 puntuadas "
                         "(n1 4×3 + n7 4×3 + n2/n3/n4/n5/n6/n8 2×3 + worker 1)"
                         " + holgura 5 = 66. Wall ≤ 21600 s (paridad 4.4.7: "
                         "50 llamadas en ~1653 s; aquí 61 con think ON/OFF "
                         "mezclado). Sonda DESACTIVADA: num_predict = "
                         "presupuesto DECLARADO por (tarea, nivel) — "
                         "policy.budget (RT-4); hard_max 12000 = OUTPUT_CAP "
                         "(solo techo de re-sonda/seguridad). RT-4 exige "
                         "truncamiento 0: cualquier fila con "
                         "completion_total ≥ num_predict cuenta como "
                         "truncada (adjudicación)."),
        "source_material": {
            "baseline_preamble": "MISMO que 4.4.7: 'Eres un asistente "
                                 "técnico y científico...' + '## AGENTE "
                                 "(activa en la sesión)' + cuerpo de "
                                 "`architect` (sin frontmatter) + '\\n\\n' + "
                                 "task body — verificado byte a byte en "
                                 "stage2.json de 4.4.7",
            "baseline_source": "~/.config/opencode/agents/architect.md "
                               "(agente ACTIVA, baseline RQ10)",
            "n1_n6_bodies": "copiados byte a byte de "
                           "evaluation_engine/experiments/2026-12-21-phase4-4-"
                           "7/stage2.json (tareas N1–N6 de 4.4.4/4.4.5/4.4.6/"
                           "4.4.7)",
            "n7_n8_bodies": "nuevas (familias 45-corto/45-plan; B ≠ 3000 — "
                           "RT-4); declaradas en el docstring del builder",
            "router": "router/ (C1–C7, design 4.5 §2) — decisiones puras "
                      "(decide/policy/handoff), ejecución por EE",
            "rt3_brief": "brief.json (id = sha256 canónico; gate_brief OK "
                         "antes de congelar)",
        },
        "replicas": 3,
        "tasks": tasks,
    }
    ju.jdump(OUT_EXP, exp)

    # ---- decisiones + presupuesto declarado (bitácora, ANTES de llamar) ---
    dec_out = {
        "registry": {"path": os.path.relpath(REGISTRY, ROOT),
                     "schema": reg.get("schema")},
        "router_version": ROUTER_VERSION,
        "note": "decisiones del router (función pura) sobre las specs "
                "declaradas; el freeze_phase45.json fija la congelación "
                "(sha256) antes de la primera llamada",
        "decisions": {tid: decisions[tid] for tid in decisions},
    }
    ju.jdump(OUT_DEC, dec_out)

    if os.path.exists(OUT_LOG):
        raise SystemExit("session_log.jsonl ya existe (append-only; "
                         "eliminar antes de re-ejecutar)")
    guardrails.log(
        OUT_LOG, event="session_start", phase="4.5-impl",
        experiment=exp["id"],
        note="Track A: solo stdlib + HTTP /api/generate a Ollama local; "
             "0 tool-calls esperados (RT-5)")
    # RT-4: presupuestos DECLARADOS por (tarea, condición) ANTES de llamar.
    for t in exp["tasks"]:
        for c in t["conditions"]:
            dcl = c["declared"]
            guardrails.log(
                OUT_LOG, event="budget_declaration", task=t["id"],
                condition=c["id"], level=dcl["level"],
                budget_tokens=dcl["budget_tokens"], think=dcl["think"],
                base=dcl["base"], family=dcl["family"],
                rule=("policy.budget(level, base, blocks=1, cap=12000); "
                      "L0 = base//2" if dcl["level"] else
                      "baseline RQ10: 3000 (paridad 4.4.7)"),
                declared_before_first_call=True)
    guardrails.log(
        OUT_LOG, event="rt3_brief_saved",
        brief_path=os.path.relpath(OUT_BRIEF, HERE),
        brief_id=brief["id"], gate={"ok": True},
        markers=RT3_MARKERS, min_coverage=RT3_MIN_COVERAGE)

    # ---- crosscheck configs v2.2 (RT-5 baseline) --------------------------
    f446 = ju.jload(FREEZE_446)
    cfg_entries = [e for e in f446["frozen"]
                   if str(e.get("tag", "")).startswith("v22_")]
    cross = {"checked": len(cfg_entries), "ok": 0, "mismatches": []}
    for e in cfg_entries:
        try:
            actual = ju.sha256_file(os.path.join(ROOT, e["path"]))
        except FileNotFoundError:
            actual = None
        if actual == e["sha256"]:
            cross["ok"] += 1
        else:
            cross["mismatches"].append(
                {"entry": e["tag"], "path": e["path"],
                 "expected": e["sha256"], "actual": actual})
    if cross["mismatches"]:
        raise SystemExit(f"configs v2.2 MODIFICADOS (RT-5): {cross['mismatches']}")

    # ---- manifest de congelación -----------------------------------------
    def entry(path: str, tag: str) -> dict:
        p = path if os.path.isabs(path) else os.path.join(ROOT, path)
        return {"path": os.path.relpath(p, ROOT),
                "sha256": ju.sha256_file(p),
                "size_bytes": os.path.getsize(p), "tag": tag}

    router_files = sorted(
        "router/" + f for f in os.listdir(os.path.join(ROOT, "router"))
        if f.endswith(".py"))
    frozen = [
        entry(OUT_EXP, "45_experiment"),
        entry(OUT_DEC, "45_decisions"),
        entry(OUT_BRIEF, "45_brief_rt3"),
        entry(OUT_LOG, "45_session_log"),
        entry(os.path.join(HERE, "build_experiment.py"), "45_builder"),
        entry(os.path.join(ROOT, "benchmarks", "2026-12-21-phase4-5",
                           "design.md"), "45_design"),
        entry(REGISTRY, "45_registry_capreg01"),
        entry(os.path.join(AGENT_MD), "45_baseline_agent_rq10"),
    ] + [entry(f, "45_router") for f in router_files]

    freeze = {
        "frozen_at": datetime.datetime.now(
            datetime.timezone.utc).isoformat(),
        "phase": "4.5",
        "stage": "validacion-impl (sub-fase 3/3)",
        "regla": ("design 4.5 §10: experiment.json + registry congelados "
                  "(sha256) ANTES de la primera llamada; un solo pase; "
                  "raw.jsonl inmutable; baseline RQ10 en paralelo."),
        "config_baseline_v22": {
            "source": os.path.relpath(FREEZE_446, ROOT),
            "entries": cross["checked"],
            "ok": cross["ok"], "mismatches": cross["mismatches"],
            "note": "RT-5: sha256 de configs v2.2 invariable (re-verificado "
                    "en adjudicación, pre y post kill-switch)"},
        "pre_registration": "docstring de build_experiment.py "
                            "(specs, condiciones, presupuestos, RT-1…RT-6, "
                            "guards) — congelado con el builder",
        "frozen": frozen,
    }
    ju.jdump(OUT_FREEZE, freeze)

    # ---- resumen -----------------------------------------------------------
    n_calls = sum(t["replicas"] * len(t["conditions"]) for t in exp["tasks"])
    print(f"[build] experimento: {OUT_EXP}")
    print(f"[build] tareas: {len(exp['tasks'])}; condiciones: "
          f"{sum(len(t['conditions']) for t in exp['tasks'])}; "
          f"llamadas puntuadas: {n_calls}")
    for t in exp["tasks"]:
        print(f"  {t['id']}: " + ", ".join(
            f"{c['id']}({c['declared']['budget_tokens']},"
            f"{c['declared']['think']})" for c in t["conditions"]))
    print(f"[build] brief RT-3 id={brief['id'][:16]}… "
          f"({saved['sha256'][:16]}…)")
    print(f"[build] freeze: {OUT_FREEZE} ({len(frozen)} entradas)")
    print(f"[build] configs v2.2 crosscheck: {cross['ok']}/{cross['checked']} OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
