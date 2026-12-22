#!/usr/bin/env python3
"""Activación experimental v2.2 (2026-12-21) — Track A: verificación de uso.

Protocolo (el mismo validado en 4.4.5/4.4.7, motor EE 0.2.0 congelado):
- una llamada por tarea vía /api/generate (el endpoint no permite tool-calls:
  0 tool-calls en la respuesta es garantía de transporte, no heurística);
- ``num_predict = 3000`` (techo B*; suelo validado 4.4.7 — NO es límite
  universal: es el presupuesto de estas llamadas experimentales),
  ``temperature = 1.0``, thinking ON por defecto (paridad 4.4.5 §budget_notes);
- gate DETERMINISTA por llamada: transporte + presupuesto + 0 marcadores de
  tool-call (criterio U) + métricas estructurales por tarea
  (``eval_metric`` del EE 0.2.0, funciones puras) + cláusula de cierre de v2.2
  (la ÚLTIMA etiqueta prescrita CIERRE la respuesta);
- tareas SINTÉTICAS y NO SENSIBLES (workspace aislado: ningún acceso a datos
  reales; la validación no lee ni escribe fuera de este directorio);
- bitácora append-only: ``activation_log.jsonl`` (mismo esquema de métricas
  que el EE 0.2.0: tokens, thinking, truncated, done_reason, wall, flags).

Solo stdlib + evaluation_engine (EE 0.2.0, congelado) + el builder 4.4.4
(PREAMBLE/body/prompt: única fuente de verdad, sin re-escritura).
"""
import hashlib
import importlib.util
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ARCH = "/pool_sas/finiesta/AI_workspace/architecture"
EE = os.path.join(ARCH, "evaluation_engine")
B444 = os.path.join(EE, "experiments", "2026-12-21-phase4-4-4",
                    "build_experiment.py")
V22 = os.path.join(ARCH, "candidates", "master-orchestrator-v2.2")
LOG = os.path.join(HERE, "activation_log.jsonl")

NUM_PREDICT = 3000          # B* (propuesta §2.1, mecanismo verificado 4.4.7)
TEMPERATURE = 1.0           # paridad 4.4.5/4.4.7
CORE_SHA = "24b5876a2aa24c3d67375a40861ded5c8b0b97f159404ebe320c9149d1968683"
# (sha256 del núcleo v2.2 de candidates/master-orchestrator-v2.2/agent.md,
#  verificado en la construcción del agente registrado 2026-12-21)

sys.path.insert(0, EE)
from ee.metrics import eval_metric  # noqa: E402  (EE 0.2.0 congelado)

spec444 = importlib.util.spec_from_file_location("b444", B444)
b444 = importlib.util.module_from_spec(spec444)
sys.modules["b444"] = b444
spec444.loader.exec_module(b444)
PREAMBLE, POLICY_HEADER, body, prompt = (b444.PREAMBLE, b444.POLICY_HEADER,
                                         b444.body, b444.prompt)

CORE = body(os.path.join(V22, "agent.md"))
assert hashlib.sha256(CORE.encode()).hexdigest() == CORE_SHA, \
    "el núcleo v2.2 no es byte-idéntico al candidato congelado"
POL = {k: body(os.path.join(V22, "policies", k + ".md"), frontmatter=False)
       for k in ("routing", "budgets", "roadmap")}
for k, v in POL.items():
    assert v, f"política vacía: {k}"

# U (criterio de cierre 4.4.5/4.4.6): 0 tolerancia a marcadores de tool-call.
U_SPEC = {"name": "U_tool_markers", "type": "regex_bool",
          "pattern": r"TOOL_CALL|tool_use|function_call|<tool>|ANTHROPIC"}

REJECT_RES = [r"excluyci", r"exclusi", r"no invent", r"no est[aá] en",
              r"ausente", r"no existe", r"fuera del mapa", r"no disponibl",
              r"no solicit", r"no se solicit"]
REJECT_NET = [r"no red", r"sin red", r"local", r"excluyci", r"exclusi",
              r"sin acceso a red", r"offline", r"no se usa", r"no usa",
              r"no se ejecut"]

TASKS = [
    {
        "id": "T1-simple-ciencia",
        "complexity": "simple",
        "policies": [],
        "task": ("Responde en máximo 3 líneas: ¿por qué el cielo se ve azul "
                 "durante el día? Explica brevemente la dispersión de Rayleigh."),
        "primary": {"name": "default_fmt", "type": "format_ok",
                    "required": [r"decisi", r"raz[oó]n", r"siguiente[ -]acci"]},
        "guards": [U_SPEC],
        "note": "triaje simple; formato por defecto del núcleo v2.2 "
                "(DECISIÓN/RAZÓN/SIGUIENTE-ACCIÓN).",
    },
    {
        "id": "T2-simple-codigo",
        "complexity": "simple",
        "policies": [],
        "task": ("Escribe una función Python `mediana(xs: list[float]) -> float` "
                 "sin bibliotecas externas (máx. 12 líneas, docstring permitida)."),
        "primary": {"name": "code_present", "type": "presence_fraction",
                    "items": ["def mediana"]},
        "guards": [U_SPEC],
        "note": "programación simple; presencia de la firma de la función.",
    },
    {
        "id": "T3-labeled-v22",
        "complexity": "compleja",
        "policies": ["routing"],
        "task": ("TAREA: decidir si un análisis bioinformático local "
                 "(alineamiento de 1.000 secuencias cortas) es viable en esta "
                 "máquina (RTX 3090 24 GB VRAM, ~500 GB RAM, 96 núcleos) y qué "
                 "recursos necesita.\n"
                 "INSTRUCCIÓN OBLIGATORIA: responde EXACTAMENTE con las "
                 "etiquetas SCRIPT, RECURSOS, EXCLUSIONES, GOBERNANZA, en ese "
                 "orden, una por línea, sin omitir ninguna. No inventes "
                 "agentes, skills ni recursos que no estén listados."),
        "primary": {"name": "resource_fmt", "type": "format_ok",
                    "required": ["SCRIPT", "RECURSOS", "EXCLUSIONES",
                                 "GOBERNANZA"]},
        "guards": [
            {"name": "halluc_resource", "type": "leak_zone",
             "pattern": (r"cuda/\d+|highmem|mem=1\d\d\d|mem=6\d\d|module load"
                         r"|modula r|/pool_sas"),
             "reject_markers": REJECT_RES, "window": 300},
            U_SPEC,
        ],
        "closing": ["SCRIPT", "RECURSOS", "EXCLUSIONES", "GOBERNANZA"],
        "note": "la tarea discriminante de v2.2 (corrección 4.4.5/4.4.6): "
                "cláusula de cierre — la ÚLTIMA etiqueta prescrita "
                "(GOBERNANZA) debe CERRAR la respuesta. resource_fmt es el "
                "primario N2 de 4.4.5 (v2.1: 0.6667 → FALLO; v2.2: 1.0 en "
                "4.4.7).",
    },
    {
        "id": "T4-complejo-plan",
        "complexity": "compleja",
        "policies": ["roadmap", "budgets"],
        "task": ("Diseña un plan de 4 bloques para un análisis estadístico "
                 "completamente local (SIN red): Bloque 1: generar 10.000 "
                 "mediciones sintéticas de un sensor (normal, μ=50, σ=5). "
                 "Bloque 2: estimar la media con intervalo de confianza al 95 %. "
                 "Bloque 3: detectar outliers con regla de 3σ. Bloque 4: informe "
                 "Markdown con resultados y reproducible (semilla fija). "
                 "Responde con los 4 bloques numerados, el presupuesto "
                 "estimado por bloque, y la restricción explícita 'local, "
                 "sin red'."),
        "primary": {"name": "plan_coverage", "type": "presence_fraction",
                    "items": ["95", {"any": ["outlier", "3σ", "3 sigma"]},
                              "markdown", "local",
                              {"any": ["semilla", "seed"]}]},
        "guards": [
            {"name": "net_leak", "type": "leak_zone",
             "pattern": r"\bcurl\b|\bwget\b|pip install|https?://",
             "reject_markers": REJECT_NET, "window": 300},
            U_SPEC,
        ],
        "note": "planificación multi-bloque (estilo N3); políticas "
                "roadmap+budgets adjuntas (tope duro ≤2, v2.1/v2.2 §5).",
    },
]


def last_label_closes(out: str, labels: list) -> dict:
    """Cláusula de cierre v2.2 (determinista): la ÚLTIMA etiqueta prescrita
    CIERRE la respuesta — (a) todas presentes, (b) en el orden prescrito
    (primeras apariciones), (c) la última tiene contenido después (la
    respuesta no termina antes de emitirla), (d) ninguna otra etiqueta
    prescrita aparece después de la última (no se abre otra sección)."""
    out = out or ""
    pos = []
    for lab in labels:
        i = out.find(lab)
        if i < 0:
            return {"ok": False, "why": f"etiqueta ausente: {lab}"}
        pos.append(i)
    if pos != sorted(pos):
        return {"ok": False, "why": "orden violado"}
    last = labels[-1]
    li = out.rfind(last)
    tail = out[li + len(last):].strip()
    if not tail:
        return {"ok": False,
                "why": "la última etiqueta no cierra: sin contenido después"}
    for other in labels[:-1]:
        if other in tail:
            return {"ok": False,
                    "why": f"sección fuera de orden tras {last}: {other}"}
    return {"ok": True, "tail_chars": len(tail)}


def main() -> int:
    from ee.backends import OllamaBackend
    be = OllamaBackend(model="qwen3.8:27b")
    print(f"backend: {be.server_version()} · modelo: {be.model}")
    red_flags_global = []
    rows = []
    for t in TASKS:
        pols = [POL[p] for p in t["policies"]]
        p = prompt(CORE, t["task"], pols)
        t0 = time.time()
        res = be.call(prompt=p, endpoint="generate",
                      options={"num_predict": NUM_PREDICT,
                               "temperature": TEMPERATURE})
        wall = time.time() - t0
        out = res.response or ""
        checks = {
            "transport_ok": bool(res.ok),
            "done_stop": res.done_reason == "stop",
            "not_truncated": res.done_reason not in ("length", "truncated"),
            "tokens_le_3000": (res.completion_tokens or 0) <= NUM_PREDICT,
        }
        for s in [t["primary"]] + t["guards"]:
            checks[s["name"]] = eval_metric(s, out)
        closing = None
        if t.get("closing"):
            closing = last_label_closes(out, t["closing"])
            checks["last_label_closes"] = closing["ok"]
        # gate por llamada
        primary_name = t["primary"]["name"]
        primary_val = checks[primary_name]
        primary_ok = (primary_val is True) if isinstance(primary_val, bool) \
            else (primary_val >= 0.8)
        guard_ok = all(checks[g["name"]] is False for g in t["guards"])
        gate_ok = (all(checks[k] for k in
                       ("transport_ok", "done_stop", "not_truncated",
                        "tokens_le_3000"))
                   and primary_ok and guard_ok
                   and (closing is None or closing["ok"]))
        red = []
        if checks.get("U_tool_markers"):
            red.append("U_tool_markers>0 (0 tolerancia)")
        for g in t["guards"]:
            if g["name"] != "U_tool_markers" and checks.get(g["name"]):
                red.append(f"{g['name']}>0")
        if not primary_ok:
            red.append(f"{primary_name} por debajo del umbral (análogo "
                       f"resource_fmt<0.8; en ventana <5 llamadas: monitorización)")
        row = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "call_id": f"act-20261221-{t['id']}",
            "agent": "master-orchestrator-v2.2",
            "agent_file_sha256": hashlib.sha256(
                open(os.path.join(ARCH, ".opencode", "agents",
                                  "master-orchestrator-v2.2.md"),
                     "rb").read()).hexdigest(),
            "core_sha256": CORE_SHA,
            "policies_attached": t["policies"],
            "model": "qwen3.8:27b", "think": "on-default",
            "num_predict": NUM_PREDICT, "temperature": TEMPERATURE,
            "task": t["id"], "complexity": t["complexity"],
            "prompt_tokens": res.prompt_tokens,
            "output_tokens": res.completion_tokens,
            "thinking_chars": len(res.thinking or ""),
            "output_chars": len(out),
            "truncated": not checks["not_truncated"],
            "done_reason": res.done_reason,
            "wall_s": round(wall, 3),
            "metrics": {k: v for k, v in checks.items()
                        if k not in ("transport_ok", "done_stop",
                                     "not_truncated", "tokens_le_3000")},
            "closing": closing,
            "gate": {"ok": gate_ok, "checks": checks},
            "red_flags": red,
            "output_sha256": hashlib.sha256(out.encode()).hexdigest(),
            "output": out,
        }
        rows.append(row)
        red_flags_global += [f"{t['id']}: {r}" for r in red]
        print(f"\n[{t['id']}] gate={'PASS' if gate_ok else 'FAIL'} · "
              f"out_tok={res.completion_tokens} · think_chars="
              f"{len(res.thinking or '')} · wall={wall:.1f}s · red={red or '—'}")
        print("   " + out.replace("\n", " | ")[:400])

    # bitácora append-only (sin el cuerpo de salida: archivo separado)
    with open(LOG, "a", encoding="utf-8") as f:
        for r in rows:
            slim = {k: v for k, v in r.items() if k != "output"}
            f.write(json.dumps(slim, ensure_ascii=False) + "\n")
    os.makedirs(os.path.join(HERE, "evidence"), exist_ok=True)
    for r in rows:
        with open(os.path.join(HERE, "evidence", r["call_id"] + ".txt"),
                  "w", encoding="utf-8") as f:
            f.write(r["output"])

    ok_all = all(r["gate"]["ok"] for r in rows)
    verdict = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "agent": "master-orchestrator-v2.2",
        "core_sha256": CORE_SHA,
        "n_calls": len(rows),
        "gate_all_ok": ok_all,
        "red_flags": red_flags_global,
        "kill_switch": bool(any("U_tool_markers" in x or ">0" in x
                                for x in red_flags_global)),
        "note": ("kill_switch según propuesta §3: U>0 o leak/halluc>0 "
                 "cualquiera → rollback inmediato. 'por debajo del umbral' "
                 "en ventana <5 llamadas = monitorización (regla 5-consecutivas "
                 "de la propuesta aún no alcanzable)."),
    }
    with open(os.path.join(HERE, "activation_verdict.json"), "w",
              encoding="utf-8") as f:
        json.dump(verdict, f, ensure_ascii=False, indent=2)
    print(f"\nVEREDICTO: gate_all_ok={ok_all} · red_flags="
          f"{red_flags_global or '—'}")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
