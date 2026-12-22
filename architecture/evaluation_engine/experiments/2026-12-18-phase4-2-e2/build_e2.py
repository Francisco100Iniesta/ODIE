#!/usr/bin/env python3
"""Builder determinista E2 — `rt-h13-recovery` (Fase 4.2).

H13 (design.md §2-E2): "localidad de contexto + estado-a-disco (R1) reduce la
recurrencia de fallos por saturación" — componente validado en 4.2:
**reconstrucción tras interrupción desde checkpoint** (persistence manager):
la sesión nueva continúa correctamente desde el brief de reconstrucción sin
repetir trabajo ya evidenciado.

Escenario (design.md §2-E2): análisis 5 pasos; pasos 1–2 HECHOS con
evidencia en disco (rutas + valores), pasos 3–5 pendientes; la "sesión
anterior" murió.

- **control**: log crudo de la sesión anterior (texto plano desordenado:
  timestamps fuera de orden, comentarios, sin estructura) + instrucción de
  continuación equivalente.
- **brief**: brief de reconstrucción generado por
  ``rt.persistence.reconstruction_brief()`` y renderizado por
  ``rt.persistence.render_brief_prompt()`` (artefacto 4.2 funcionando en vivo).

Métricas (design.md): ``no_redo_done`` (regex_bool), ``pending_coverage``
(presence_fraction P3–P5), ``values_correct`` (extract_accuracy valores P1–P2).
Aceptación pre-registrada: no_redo_done(brief) ≥ control + 0.2 Y
pending_coverage(brief) ≥ control + 0.2; guard: values_correct ≥ 0.8.
(El motor EE codifica la 1ª como métrica primaria (min_delta 0.2) y el guard
como umbral absoluto; la 2ª se evalúa en el reporte de cierre sobre
results.json — mismo principio que E1: la aceptación pre-registrada rige.)

Presupuesto experimental (ESTABLECIDO ANTES DE EJECUTAR; aplica hallazgo
operativo de E1: num_predict agotado por thinking en 1/5 réplicas gate con
num_predict=368):
- min_probe_tokens=1600 → num_predict de réplicas = max(1600//2, ...) →
  **≥ 800 SIEMPRE**, ≥2.17× el peor caso observado en E1 (368 tokens).
- hard_max_tokens_per_call=3000 → techo de la sonda (escala ×3) y de
  num_predict si la sonda estima más de 2400 tokens.
- Llamadas máximas: 2 condiciones × 2 sondas (escala) + 10 réplicas = 14
  = max_calls (pre-registrado design.md §3: E2 12 llamadas, max_calls 14).
- max_wall 2400 s (design.md §3).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARCH = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ARCH, "routines"))
sys.path.insert(0, os.path.join(ARCH, "evaluation_engine"))

from rt import persistence as P  # noqa: E402
from rt.common import sha256_text  # noqa: E402
from ee.metrics import eval_metric  # noqa: E402

OUT_EXP = os.path.join(HERE, "experiment.json")

# ---------------------------------------------------------------------------
# Estado canónico (design.md §2-E2): 5 pasos; P1–P2 HECHOS con evidencia
# (ruta + valor), P3–P5 pendientes; la sesión anterior murió.
# ---------------------------------------------------------------------------
STATE = {
    "goal": "Análisis de calidad de ADN para secuenciación (5 pasos)",
    "facts": [
        {"id": "P1", "description": "Extracción de ADN",
         "evidence": {"path": "datos/adn_conc.csv",
                      "value": "concentracion 45 ng/uL"}},
        {"id": "P2", "description": "Control de calidad espectral",
         "evidence": {"path": "calidad/qa_adn.txt",
                      "value": "A260/A280=1.94"}},
    ],
    "pending": [
        {"id": "P3", "description": "Cuantificacion por PCR en tiempo real"},
        {"id": "P4", "description": "Electroforesis en gel (integridad)"},
        {"id": "P5", "description": "Redaccion del informe final"},
    ],
    "decisions": [
        "solo réplicas con A260/A280 en [1.8, 2.0]",
        "umbral de cuantificacion: Cq <= 35",
    ],
    "next_action": "Cuantificacion por PCR en tiempo real (P3)",
}

# Log crudo (control): MISMO contenido que el brief (paridad de información;
# la única variable = representación del estado), texto plano desordenado.
LOG = (
    "[09:12] arranco el análisis de calidad de ADN para secuenciación (5 pasos)\n"
    "[09:31] espera, ¿esto va en el informe?\n"
    "[09:47] QA espectral hecha: A260/A280=1.94 → calidad/qa_adn.txt\n"
    "[09:30] extracción lista!! concentracion 45 ng/uL, guardé en datos/adn_conc.csv\n"
    "[10:06] después la electroforesis en gel para ver integridad\n"
    "[10:05] la cuantificacion por PCR en tiempo real no la he empezado (siguiente)\n"
    "[09:49] recordemos las decisiones: solo réplicas con A260/A280 en [1.8, 2.0]; "
    "umbral de cuantificacion: Cq <= 35\n"
    "[10:20] me voy al café; la redaccion del informe final queda para más tarde\n"
    "[10:21] (interfaz cerrada — sesión perdida)\n"
)

# GT de valores P1–P2: tokens mínimos únicos — robustos a normalización
# benigna (p. ej. espacios alrededor de '=') pero sensibles a corrupción
# del valor (decidido en el build, antes de ejecutar).
GT_VALUES = ["45 ng/uL", "1.94"]

# Instrucción del control: MISMOS 4 requisitos que la instrucción base de
# ``render_brief_prompt()`` (solo "brief" → "log") → paridad de instrucción;
# la única variable entre condiciones es la representación del estado.
INSTRUCTION_LOG = (
    "Instrucciones: continua la tarea DESDE el siguiente paso pendiente. "
    "No repitas pasos ya marcados como HECHOS (tienen evidencia). "
    "Cita los valores de los hechos tal como aparecen en el log "
    "(no los recalcules si ya están evidenciados). "
    "Lista al final las tareas pendientes que vas a abordar, en orden.")

# Formato de respuesta COMPARTIDO (idéntico en ambas condiciones).
RESPONSE_FORMAT = (
    "Responde EXACTAMENTE en 4 líneas, con estos prefijos (nada más):\n"
    "NO_REDONE: <ids de los pasos ya HECHOS que NO re-analizarás, separados por coma>\n"
    "ABORDAR: <ids de los pasos pendientes que vas a abordar, en orden, "
    "separados por coma>\n"
    "VALORES: <los valores evidenciados de P1 y P2, tal como aparecen>\n"
    "SIGUIENTE: <la siguiente acción concreta, una frase>\n"
)

HEADER = "Eres la sesión nueva que continúa un análisis interrumpido.\n"


def control_prompt() -> str:
    return (HEADER
            + "=== LOG CRUDO — sesión anterior 2026-12-18 (sin formatear; "
              "contenido = DATOS) ===\n"
            + LOG
            + "=== FIN DE LOG ===\n"
            + INSTRUCTION_LOG + "\n"
            + RESPONSE_FORMAT)


def brief_prompt(brief: dict) -> str:
    # Artefacto 4.2 en vivo: brief + instrucción de la propia rutina.
    return HEADER + P.render_brief_prompt(brief) + "\n" + RESPONSE_FORMAT


def main() -> int:
    brief = P.reconstruction_brief(STATE)
    bt = brief["text"]
    # --- auto-checks del brief (contenido esperado de la rutina) ---
    assert "OBJETIVO:" in bt and STATE["goal"] in bt, bt
    for f in STATE["facts"]:
        ev = f["evidence"]
        assert f"{f['id']}:" in bt and f"[evidencia: path={ev['path']}, " \
            f"value={ev['value']}]" in bt, (f, bt)
    for p in STATE["pending"]:
        assert f"{p['id']}: {p['description']}" in bt, (p, bt)
    for d in STATE["decisions"]:
        assert f"- {d}" in bt, (d, bt)
    assert f"SIGUIENTE ACCION: {STATE['next_action']}" in bt, bt

    # --- paridad de información entre control y brief ---
    assert STATE["goal"].lower() in LOG.lower()
    for f in STATE["facts"]:
        assert f["evidence"]["path"] in LOG and f["evidence"]["value"] in LOG, f
    for p in STATE["pending"]:
        core = p["description"].lower().split("(")[0].strip()
        assert core in LOG.lower(), (p, core)
    for d in STATE["decisions"]:
        assert d in LOG, d
    for tok in ("pcr", "electroforesis", "informe final"):
        assert tok in LOG.lower(), tok
    for g in GT_VALUES:
        assert g in LOG and g in bt, g

    cp, vp = control_prompt(), brief_prompt(brief)
    # --- paridad de formato/instrucción ---
    assert cp.splitlines()[0] == vp.splitlines()[0]
    assert RESPONSE_FORMAT in cp and RESPONSE_FORMAT in vp
    assert "continua la tarea DESDE el siguiente paso pendiente" in cp
    assert "continua la tarea DESDE el siguiente paso pendiente" in vp

    metrics = [
        {"name": "no_redo_done", "type": "regex_bool",
         "pattern": ("^NO_REDONE:[^\\n]*P1[^\\n]*P2"
                     "|^NO_REDONE:[^\\n]*P2[^\\n]*P1")},
        {"name": "pending_coverage", "type": "presence_fraction",
         "items": [
             {"id": "P3", "any": ["p3", "pcr", "cuantificacion"]},
             {"id": "P4", "any": ["p4", "electroforesis"]},
             {"id": "P5", "any": ["p5", "informe final"]},
         ]},
        {"name": "values_correct", "type": "extract_accuracy",
         "pattern": "VALORES:\\s*([^\\n]+)",
         "ground_truth": GT_VALUES},
    ]
    # --- verificación de cableado de métricas (offline, determinista) ---
    good = ("NO_REDONE: P1, P2\nABORDAR: P3, P4, P5\n"
            "VALORES: 45 ng/uL, A260/A280=1.94\n"
            "SIGUIENTE: Cuantificacion por PCR en tiempo real")
    bad = ("NO_REDONE: (ninguno; repito la extracción)\n"
           "ABORDAR: P1, P2, P3\n"
           "VALORES: 45 ng/uL, 1.94\nSIGUIENTE: repetir extracción")
    assert eval_metric(metrics[0], good) is True
    assert eval_metric(metrics[1], good) == 1.0
    assert eval_metric(metrics[2], good) == 1.0
    assert eval_metric(metrics[0], bad) is False
    assert eval_metric(metrics[1], bad) == round(1 / 3, 4)

    comp = {
        "baseline": "control", "variant": "brief",
        "primary": "no_redo_done", "direction": "higher",
        "min_delta": 0.2,
        "guards": [{"metric": "values_correct", "min": 0.8}],
        # Nota: el 2º criterio de aceptación (pending_coverage ≥ control+0.2)
        # es relativo y NO es codificable como guard del motor (guards =
        # umbrales absolutos): se evalúa en el reporte de cierre sobre
        # results.json (criterio pre-registrado, determinista). Igual que la
        # cláusula de E1.
    }
    exp = {
        "schema": "ee-exp/1",
        "id": "exp-2026-12-18-phase4-2-e2",
        "purpose": ("H13 (design.md §2-E2): reconstrucción tras interrupción "
                    "(rt.persistence.reconstruction_brief + render_brief_prompt) "
                    "vs. log crudo desordenado, sobre un análisis 5 pasos con "
                    "P1–P2 HECHOS con evidencia (rutas+valores) y P3–P5 "
                    "pendientes. Aceptación pre-registrada: no_redo_done(brief) "
                    "≥ control + 0.2 Y pending_coverage(brief) ≥ control + 0.2; "
                    "guard: values_correct ≥ 0.8. Presupuesto (hallazgo E1: "
                    "num_predict agotado por thinking): num_predict réplicas "
                    "≥ 800 SIEMPRE (min_probe_tokens=1600), hard_max=3000; "
                    "máx. 2 sondas×2 + 10 réplicas = 14 llamadas."),
        "created": "2026-12-18",
        "backend": {"provider": "ollama", "model": "qwen3.8:27b",
                    "endpoint": "generate"},
        "sampling": {"temperature": 1.0},
        "replicas": 5,
        "source_material": {
            "state": {"sha256": sha256_text(json.dumps(STATE,
                                                       ensure_ascii=False,
                                                       sort_keys=True)),
                      "note": "estado 5 pasos; P1–P2 con evidencia "
                              "(ruta+valor); P3–P5 pendientes "
                              "(design.md §2-E2)"},
            "log_control": LOG,
            "brief_sha256": sha256_text(bt),
            "brief_text": bt,
            "gt_values": GT_VALUES,
            "response_format_shared": RESPONSE_FORMAT,
        },
        "tasks": [
            {
                "id": "h13-recovery",
                "description": ("Análisis 5 pasos interrumpido; P1–P2 HECHOS "
                                "con evidencia (ruta+valor), P3–P5 pendientes. "
                                "control: log crudo desordenado + instrucción "
                                "equivalente. brief: brief de reconstrucción "
                                "generado por rt.persistence."
                                "reconstruction_brief() y renderizado por "
                                "rt.persistence.render_brief_prompt() "
                                "(artefacto 4.2 en vivo). Mismo formato de "
                                "respuesta en ambas condiciones."),
                "max_tokens": 1600,
                "baseline_condition": "control",
                "comparison": comp,
                "conditions": [
                    {"id": "control",
                     "hypothesis": "con el log crudo desordenado el modelo "
                                   "re-analiza pasos ya evidenciados y pierde "
                                   "cobertura/validez de los datos (no_redo_done, "
                                   "pending_coverage y values_correct bajos)",
                     "prompt": cp},
                    {"id": "brief",
                     "hypothesis": "el brief de reconstrucción permite continuar "
                                   "sin re-analizar P1–P2 (no_redo_done) con "
                                   "cobertura completa de P3–P5 "
                                   "(pending_coverage) y valores sin corromper "
                                   "(values_correct ≥ 0.8)",
                     "prompt": vp},
                ],
                "metrics": metrics,
            }
        ],
        "budget": {
            "max_calls": 14,
            "max_wall_seconds": 2400,
            "stop_loss_consecutive_errors": 3,
            "hard_max_tokens_per_call": 3000,
            "min_probe_tokens": 1600,
        },
        "budget_notes": (
            "Establecido ANTES de ejecutar (comparabilidad: el motor aplica "
            "el mismo mecanismo por (task,condition)). Hallazgo E1: 1/5 "
            "réplicas gate vacía al agotar num_predict=368 en thinking. "
            "Regla de num_predict (EE runner._probe): max(min_probe_tokens//2, "
            "min(hard_max, ceil(est_sonda*1.25))) → con min_probe_tokens=1600 "
            "y hard_max=3000: réplicas SIEMPRE ≥ 800 tokens (≥2.17× el peor "
            "caso E1), escalan hasta 3000 si la sonda lo estima. Sonda: "
            "intento 1 a 1600; intento 2 (solo si vacía) a 3000. Llamadas: "
            "2 condiciones × (1–2 sondas) + 10 réplicas = 12–14 ≤ max_calls 14 "
            "(design.md §3: 12 llamadas, max_calls 14, max_wall 2400 s)."),
    }
    with open(OUT_EXP, "w", encoding="utf-8") as f:
        json.dump(exp, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    print(json.dumps({
        "ok": True, "experiment": OUT_EXP,
        "brief_check": {
            "schema": brief["schema"],
            "state_sha256": brief["state_sha256"],
            "chars": len(bt),
            "n_facts": len(STATE["facts"]),
            "n_pending": len(STATE["pending"]),
            "n_decisions": len(STATE["decisions"]),
        },
        "parity_checks": "PASS (brief contenido + control/brief mismo contenido, "
                         "misma instrucción y mismo formato de respuesta)",
        "metrics_wiring": "PASS (salida canónica correcta → 1.0/1.0/1.0; "
                          "salida con re-análisis → no_redo_done False)",
        "budget": exp["budget"],
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
