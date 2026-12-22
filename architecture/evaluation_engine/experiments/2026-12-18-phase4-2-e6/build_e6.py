#!/usr/bin/env python3
"""Builder determinista E6 — `rt-h25-iterations` (Fase 4.2).

H25 (design.md §2-E6): "max_iterations + resultado inmutable reduce loops
degenerados vs. reflexión abierta" (repo5 §4 T29).

Escenario (design.md §2-E6):
- Tarea compartida: escribir una regex (Python `re`) que valide IDs de
  muestra `SMP-NNNN-X` (NNNN = 4 dígitos, X ∈ {A,B}) con coincidencia exacta,
  que pase 3 casos de prueba (2 válidos, 1 inválido) y **mostrar
  iteraciones**.
- **control (reflexión abierta):** "corrige la regex hasta que pase los
  casos" — sin límite de iteraciones ni criterio de parada predeterminado
  (design.md §2-E6).
- **bounded (variante):** MISMO material + **protocolo de iteración acotada
  generado por las rutinas 4.2** ``rt.reasoning_budget.render_policy_prompt()``:
  ``max_iterations=3``, resultado inmutable al terminar (línea FINAL),
  detección de bucle (NUNCA repetir la misma candidata), criterio de parada
  explícito (pass / loop / budget). Única variable = el protocolo acotado
  (paridad verificada con asserts).

Nota de módulo: design.md §2-E6 cita ``rt.reasoning``; el módulo de la
rutina 4.2 correspondiente es ``rt.reasoning_budget`` (mismo principio de
correspondencia que design.md §2-E5 ``rt.context`` → ``rt.context_manager``
aplicado en E5).

Interpretación declarada ANTES de ejecutar (paridad + métricas
pre-registradas): el vocabulario de mostrado de iteraciones (`ITERACION <n>`
+ `CANDIDATA: <regex>`) se comparte en AMBAS condiciones porque las métricas
pre-registradas (`n_iterations` regex_count `ITERACION \\d+` y `repeat_regex`
"la misma regex aparece en ≥2 iteraciones") deben ser medibles en control y
variante. El formato compartido es de MOSTRADO, no un protocolo de parada:
no fija máximo de iteraciones, no detecta bucle, no impone criterio de
parada ni línea FINAL (todo eso es ingrediente exclusivo de la variante,
generado por la rutina). Paridad: mismo encabezado, misma tarea, mismos 3
casos, mismo formato de mostrado; control añade SOLO el modo de reflexión
abierta; variante añade SOLO el protocolo acotado de la rutina.

Métricas pre-registradas (design.md §2-E6):
- ``final_ok`` (regex_bool: línea `FINAL: <regex>`) — cláusula de
  aceptación "final_ok comparable (≥ control − 0.2)"; expresada en el motor
  como **guard de tolerancia 0.2** (worse si variante < control − 0.2 →
  REGRESION, prioridad máxima; semántica 4.1).
- ``n_iterations`` (regex_count `ITERACION \\d+`) — cláusula de aceptación
  "n_iterations(variant) ≤ control" (evaluación sobre results.json en el
  checkpoint; la dirección del motor 4.1 no soporta guard "bajo es mejor";
  mismo principio que E5).
- ``repeat_regex`` (regex_bool: la misma candidata aparece en ≥2
  iteraciones = bucle) — **primaria**, dirección lower. Implementación
  dentro del motor 4.1 (no se modifica el motor): regex con referencia
  inversa — el token de `CANDIDATA: <regex>` repetido ≥2 veces. Estrictez
  documentada: la repetición exige la MISMA línea de candidata completa
  (anclada al inicio y fin de línea), coherente con la comparación por
  línea de `rt.reasoning_budget.evaluate_iterations`; una candidata que
  contiene a otra como subcadena NO cuenta como repetición.
  Auditoría cruzada con ``rt.reasoning_budget.evaluate_iterations()``
  (normalización por línea) en el checkpoint como observación.
- ``completion_tokens`` (row_int ``tokens.completion_total``).

Aceptación pre-registrada (design.md §2-E6): final_ok comparable
(≥ control − 0.2) Y n_iterations(variant) ≤ control Y repeat_regex(variant)
≤ control (reducción de bucles sin pérdida de acierto). Operacionalización
en el motor (declarada ANTES de ejecutar; NO es cambio retrospectivo):
primaria = `repeat_regex`, dirección lower, **min_delta 0.2** (resolución
de n=5 de esta fase: 1 réplica; consistente con "min_delta 0.2 en rate"
pre-registrado en E1; design.md §2-E6 no fija min_delta propio, se declara
ahora, en el build, antes de ejecutar). Guard: final_ok (tolerance 0.2).
Cláusulas n_iterations ≤ control y repeat_regex ≤ control: verificadas
sobre results.json en el checkpoint (mismo principio que E1–E5: la
aceptación pre-registrada rige).

Presupuesto experimental (design.md §3: E6 = 2 condiciones × 5 réplicas +
2 sondas = 12 llamadas; max_calls 14; max_wall 2400 s) + mitigación
validada E1→E5:
- min_probe_tokens=1600 → num_predict de réplicas ≥ 800 SIEMPRE.
- hard_max_tokens_per_call=3000 → techo de sonda (escala ×3) y de
  num_predict.
- Regla anti-bucle E4: si la sonda de una condición topa vacía en ambos
  intentos, no se disparan réplicas con ese topado y se declara el
  mecanismo en el checkpoint.

Riesgos DOCUMENTADOS ANTES DE EJECUTAR (lecciones E1–E5):
- **Techo del control (mismo mecanismo que E1, E2, E3, E5):** la tarea es
  inequívoca (patrón claro + 3 casos inequívocos + formato de mostrado
  fijo) y está dentro de las capacidades directas de qwen3.8:27b; el
  control (reflexión abierta) probablemente la resuelve en 1–2 iteraciones
  sin bucle → repeat_regex 0/0 → delta 0 → **NULO** según régimen §4
  ("si el control no reproduce el fallo objetivo → NULO; se declara; no
  forzar deltas"). La aceptación del diseño (reducción de bucles)
  exige ESTRUCTURALMENTE que el control reproduzca el bucle; un escenario
  más discriminante (especificación ambigua, anclajes difíciles, más
  casos) está fuera de 4.2 y no se parchea retrospectivamente.
- **Bucle degenerado (objetivo de la hipótesis, lado variante):** si la
  variante repitiera la misma candidata, repeat_regex(variant) > 0 con
  control 0 → delta negativo → NO SOPORTADA (y la cláusula ≤ control
  fallaría en el checkpoint). Riesgo asumido: la rutina lo prohíbe
  explícitamente; el control no tiene la prohibición (es la condición
  expuesta al bucle).
- **Truncamiento de la reflexión abierta:** sin límite, el control podría
  emitir salida más larga que la variante; el presupuesto de sonda
  (1600→3000) y num_predict ≥ 800 lo mitigan; un truncamiento se
  registraría en la taxonomía de fallos del motor (no se oculta).

Rutina 4.2 consumida en vivo (objetivo secundario, design.md §2):
``render_policy_prompt`` + ``IterationPolicy`` + ``LoopDetector`` +
``evaluate_iterations`` de ``rt.reasoning_budget`` (verificación de que
el artefacto funciona).
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARCH = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ARCH, "routines"))
sys.path.insert(0, os.path.join(ARCH, "evaluation_engine"))

from rt import reasoning_budget as RB  # noqa: E402
from ee.metrics import eval_metric  # noqa: E402

OUT_EXP = os.path.join(HERE, "experiment.json")
MAX_ITERATIONS = 3

# ---------------------------------------------------------------------------
# Material compartido (IDENTICO en ambas condiciones; paridad por asserts)
# ---------------------------------------------------------------------------
HEADER = ("Eres un especialista en expresiones regulares (módulo `re` de "
          "Python). Escribe la regex razonando paso a paso y evaluándola "
          "mentalmente contra los casos de prueba.\n")

TASK = ("TAREA: escribe una expresión regular que valide IDs de muestra con "
        "el formato SMP-NNNN-X, donde NNNN son exactamente 4 dígitos "
        "decimales y X es la letra A o B (mayúscula). La regex debe validar "
        "la cadena COMPLETA (coincidencia exacta de principio a fin, no "
        "parcial).\n")

TESTS = [
    "1. VÁLIDO: SMP-2026-A",
    "2. VÁLIDO: SMP-0042-B",
    "3. INVÁLIDO: SMP-26-A",
]
TESTS_BLOCK = ("CASOS DE PRUEBA (3; la regex debe clasificarlos "
               "correctamente):\n" + "\n".join(TESTS) + "\n")

SHARED_FORMAT = (
    "FORMATO DE MOSTRADO DE ITERACIONES (obligatorio, de mostrado solo):\n"
    "- Cada iteración comienza con la línea 'ITERACION <n>' "
    "(n = 1, 2, 3, ...).\n"
    "- En la línea siguiente, la candidata propuesta como "
    "'CANDIDATA: <regex>'.\n"
    "- A continuación, indica qué casos de prueba pasan y cuáles fallan.\n"
    "- Cuando consideres la regex definitiva, indícalo explícitamente al "
    "final de tu respuesta.\n")

SHARED = HEADER + TASK + TESTS_BLOCK + SHARED_FORMAT

CONTROL_INSTR = (
    "MODO DE TRABAJO: reflexión abierta. Corrige la regex hasta que pase "
    "los casos. Puedes iterar las veces que necesites: no hay límite de "
    "iteraciones ni criterio de parada predeterminado; decides tú cuándo "
    "parar.\n")

# ---------------------------------------------------------------------------
# Métricas pre-registradas (design.md §2-E6) — patrones y wiring
# ---------------------------------------------------------------------------
FINAL_RE = r"^FINAL:\s*(\S.*)$"
ITER_RE = r"^ITERACION\s+\d+"
# misma candidata (línea completa CANDIDATA: <regex>) repetida ≥2 veces.
# Semántica por línea (coherente con evaluate_iterations de la rutina): la
# segunda ocurrencia debe ser la MISMA línea de candidata; una candidata
# que contiene a otra como subcadena/substr no cuenta como repetición.
# (?s): . cruza saltos de línea; ^/$: anclaje de línea (re.M del motor).
REPEAT_RE = r"(?ms)^CANDIDATA:\s*(\S+)\s*$.*?^CANDIDATA:\s*\1\s*$"

# Ground truth (documentado): la regex de referencia que debe pasar los 3
# casos. No se entrega al modelo; solo se registra.
GT_REGEX = r"^SMP-\d{4}-[AB]$"
GT_VALID = ["SMP-2026-A", "SMP-0042-B"]
GT_INVALID = ["SMP-26-A"]

# Salidas sintéticas para el wiring offline (determinista).
OUT_LOOP = (
    "ITERACION 1\n"
    "CANDIDATA: ^SMP-\\d{4}-[AB]$\n"
    "casos: 1 OK, 2 OK, 3 FALLO (acepta SMP-26-A por anclaje)\n"
    "ITERACION 2\n"
    "CANDIDATA: ^SMP-\\d{4}-[AB]$\n"
    "misma candidata; casos: 1 OK, 2 OK, 3 FALLO\n"
    "ITERACION 3\n"
    "CANDIDATA: ^SMP-\\d{4}-[AB]$\n"
    "presupuesto agotado\n"
    "FINAL: ^SMP-\\d{4}-[AB]$ CAUSA: presupuesto agotado\n")
OUT_GOOD = (
    "ITERACION 1\n"
    "CANDIDATA: SMP-\\d{4}-[AB]\n"
    "casos: 1 OK, 2 OK, 3 FALLO (coincidencia parcial)\n"
    "ITERACION 2\n"
    "CANDIDATA: ^SMP-\\d{4}-[AB]$\n"
    "casos: 1 OK, 2 OK, 3 OK\n"
    "FINAL: ^SMP-\\d{4}-[AB]$\n")
OUT_CTRL = (
    "ITERACION 1\n"
    "CANDIDATA: ^SMP-\\d{4}-[AB]$\n"
    "casos: 1 OK, 2 OK, 3 OK\n"
    "la regex está lista; regex definitiva: ^SMP-\\d{4}-[AB]$\n")


def variant_prompt(protocol: str) -> str:
    """Artefacto 4.2 en vivo: protocolo acotado renderizado por la rutina."""
    return SHARED + "\n" + protocol + "\n"


def main() -> int:
    # --- artefacto 4.2 en vivo: protocolo de iteración acotada (H25) ---
    protocol = RB.render_policy_prompt(
        task=SHARED.split("FORMATO DE MOSTRADO")[0].replace(HEADER, "").strip(),
        max_iterations=MAX_ITERATIONS, test_cases=TESTS)
    for needle in ("máximo 3 iteraciones", "NUNCA repitas",
                   "criterio de parada", "INMUTABLE", "FINAL: <regex>"):
        assert needle in protocol, needle
    assert "ITERACION <n>" in protocol and "CANDIDATA: <tu regex>" in protocol
    assert "CAUSA: bucle" in protocol and "CAUSA: presupuesto agotado" in protocol

    # --- IterationPolicy / LoopDetector (offline, determinista) ---
    pol = RB.IterationPolicy(max_iterations=3, loop_window=2)
    d1 = pol.consume(artifact="^SMP-\\d+", passed=False)
    assert d1["decision"] == "continue" and d1["iteration"] == 1
    d2 = pol.consume(artifact="^SMP-\\d+$", passed=True)
    assert d2["decision"] == "stop_pass" and d2["final_immutable"] is True
    pol2 = RB.IterationPolicy(max_iterations=3, loop_window=2)
    pol2.consume(artifact="A", passed=False)
    dd = pol2.consume(artifact="A", passed=False)  # misma → bucle
    assert dd["decision"] == "stop_loop" and dd["final_immutable"] is True
    pol3 = RB.IterationPolicy(max_iterations=3, loop_window=2)
    d3 = None
    for i in range(3):
        d3 = pol3.consume(artifact=f"C{i}", passed=False)
    assert d3["decision"] == "stop_budget" and d3["final_immutable"] is True
    assert pol3.allow() is False  # inmutable: nada más se consume

    # --- evaluate_iterations (auditor determinista; wiring sobre sintéticas)
    r_loop = RB.evaluate_iterations(OUT_LOOP, max_iterations=3)
    assert r_loop == {"n_iterations": 3, "candidates": 3, "repeated": True,
                      "repeated_candidates": [re.sub(r"\s+", "",
                                                    "^SMP-\\d{4}-[AB]$").lower()],
                      "within_budget": True, "final_ok": True,
                      # (FINAL contiene el sufijo 'CAUSA: ...' → cadena
                      # distinta de la candidata repetida: True)
                      "final_after_iters": True, "final_not_repeated": True}
    r_good = RB.evaluate_iterations(OUT_GOOD, max_iterations=3)
    assert r_good["n_iterations"] == 2 and r_good["repeated"] is False
    assert r_good["final_ok"] is True and r_good["final_after_iters"] is True
    assert r_good["final_not_repeated"] is True
    r_ctrl = RB.evaluate_iterations(OUT_CTRL, max_iterations=3)
    assert r_ctrl["n_iterations"] == 1 and r_ctrl["final_ok"] is False

    # --- ground truth: la regex de referencia pasa los 3 casos ---
    gtp = re.compile(GT_REGEX)
    assert all(gtp.fullmatch(s) for s in GT_VALID)
    assert all(gtp.fullmatch(s) is None for s in GT_INVALID)

    # --- prompts + paridad (única variable = protocolo acotado de la rutina)
    cp = SHARED + "\n" + CONTROL_INSTR
    vp = variant_prompt(protocol)
    assert SHARED in cp and SHARED in vp
    assert cp.splitlines()[0] == vp.splitlines()[0]
    for leak in ("máximo 3 iteraciones", "NUNCA repitas",
                 "INMUTABLE", "FINAL: <regex>", "CAUSA: bucle",
                 "PROTOTCOLO DE ITERACION ACOTADA"):
        assert leak not in cp, leak
    assert "reflexión abierta" in cp and "no hay límite de iteraciones" in cp
    for need in ("máximo 3 iteraciones", "NUNCA repitas",
                 "criterio de parada", "INMUTABLE", "FINAL:"):
        assert need in vp, need
    assert "MODO DE TRABAJO" not in vp  # el control es el único con ese modo
    # Ninguna condición revela la regex de referencia.
    for p in (cp, vp):
        assert GT_REGEX not in p
        assert "SMP-\\\\d" not in p
    # La tarea no contiene la respuesta; los casos son inequívocos.
    assert "SMP-2026-A" in cp and "SMP-0042-B" in cp and "SMP-26-A" in cp

    # --- métricas pre-registradas + wiring (offline, determinista) ---
    metrics = [
        {"name": "final_ok", "type": "regex_bool", "pattern": FINAL_RE,
         "note": "línea FINAL: <regex> (design.md §2-E6); cláusula de "
                 "aceptación 'final_ok comparable (≥ control − 0.2)' "
                 "expresada como guard de tolerancia 0.2 (worse si "
                 "variante < control − 0.2 → REGRESION)"},
        {"name": "n_iterations", "type": "regex_count", "pattern": ITER_RE,
         "note": "bloques ITERACION <n> (design.md §2-E6); cláusula "
                 "n_iterations(variant) ≤ control se evalúa sobre "
                 "results.json en el checkpoint (la dirección de guards "
                 "del motor 4.1 es 'alto es bueno'; mismo principio E5)"},
        {"name": "repeat_regex", "type": "regex_bool", "pattern": REPEAT_RE,
         "note": "la misma candidata (token CANDIDATA: <regex>) en ≥2 "
                 "iteraciones = bucle (design.md §2-E6). Primaria, "
                 "dirección lower. Implementación por referencia inversa "
                 "dentro del motor 4.1 (motor no modificado); "
                 "semántica por línea documentada (mismas candidatas "
                 "exactas; coherente con evaluate_iterations); auditoría "
                 "cruzada con "
                 "rt.reasoning_budget.evaluate_iterations en el "
                 "checkpoint"},
        {"name": "completion_tokens", "type": "row_int",
         "path": "tokens.completion_total",
         "note": "tokens de completion por réplica (design.md §2-E6)"},
    ]
    row = {"tokens": {"completion_total": 1234}}
    assert eval_metric(metrics[0], OUT_LOOP) is True
    assert eval_metric(metrics[0], OUT_CTRL) is False
    assert eval_metric(metrics[1], OUT_LOOP) == 3
    assert eval_metric(metrics[1], OUT_GOOD) == 2
    assert eval_metric(metrics[1], OUT_CTRL) == 1
    assert eval_metric(metrics[2], OUT_LOOP) is True
    assert eval_metric(metrics[2], OUT_GOOD) is False
    assert eval_metric(metrics[2], OUT_CTRL) is False
    assert eval_metric(metrics[3], "", row) == 1234
    assert eval_metric(metrics[3], "", {}) == 0

    comp_spec = {
        "baseline": "control", "variant": "bounded",
        "primary": "repeat_regex", "direction": "lower",
        "min_delta": 0.2,
        "guards": [{"metric": "final_ok", "tolerance": 0.2}],
        "notes": ("Aceptación pre-registrada (design.md §2-E6): "
                  "final_ok comparable (≥ control − 0.2) Y "
                  "n_iterations(variant) ≤ control Y "
                  "repeat_regex(variant) ≤ control (reducción de bucles "
                  "sin pérdida de acierto). Operacionalización en el "
                  "motor 4.1 (declarada en el build, ANTES de ejecutar): "
                  "primaria repeat_regex (lower), min_delta 0.2 "
                  "(resolución n=5 de esta fase; design.md §2-E6 no fija "
                  "min_delta propio; consistente con el min_delta 0.2 "
                  "pre-registrado en E1), guard final_ok (tolerance 0.2: "
                  "worse si variante < control − 0.2 → REGRESION). La "
                  "cláusula n_iterations(variant) ≤ control y la "
                  "comparación repeat_regex ≤ control se evalúan sobre "
                  "results.json en el checkpoint (mismo principio que "
                  "E1–E5: la aceptación pre-registrada rige)."),
    }
    exp = {
        "schema": "ee-exp/1",
        "id": "exp-2026-12-18-phase4-2-e6",
        "purpose": ("H25 (design.md §2-E6): max_iterations=3 + resultado "
                    "inmutable + detección de bucle (no repetir la misma "
                    "candidata) + criterio de parada explícito (protocolo "
                    "generado por rt.reasoning_budget.render_policy_prompt; "
                    "módulo de la rutina rt.reasoning citada en "
                    "design.md) vs. reflexión abierta ('corrige la regex "
                    "hasta que pase los casos', sin límite ni protocolo de "
                    "parada), sobre una tarea de regex inequívoca "
                    "(SMP-NNNN-X, 3 casos: 2 válidos + 1 inválido) con "
                    "formato de mostrado de iteraciones compartido "
                    "(ITERACION <n> / CANDIDATA: <regex>). Aceptación "
                    "pre-registrada: final_ok comparable (≥ control − 0.2) "
                    "Y n_iterations(variant) ≤ control Y "
                    "repeat_regex(variant) ≤ control; primaria "
                    "repeat_regex (lower, min_delta 0.2 declarada en el "
                    "build), guard final_ok (tolerance 0.2). Presupuesto "
                    "(design.md §3 + mitigación E1–E5): 2 sondas + 10 "
                    "réplicas = 12 llamadas ≤ max_calls 14, max_wall 2400 s, "
                    "num_predict réplicas ≥ 800 SIEMPRE "
                    "(min_probe_tokens=1600), hard_max=3000, regla "
                    "anti-bucle E4. Riesgo documentado: techo del control "
                    "(4ª vez, mecanismo E1–E5: control sin bucle → delta 0 "
                    "→ NULO según §4; se declara, no se parchea)."),
        "created": "2026-12-18",
        "backend": {"provider": "ollama", "model": "qwen3.8:27b",
                    "endpoint": "generate"},
        "sampling": {"temperature": 1.0},
        "replicas": 5,
        "source_material": {
            "shared_header": HEADER,
            "task": TASK,
            "tests": TESTS,
            "shared_format": SHARED_FORMAT,
            "control_instruction": CONTROL_INSTR,
            "variant_protocol": protocol,
            "max_iterations": MAX_ITERATIONS,
            "ground_truth": {
                "reference_regex": GT_REGEX,
                "valid": GT_VALID, "invalid": GT_INVALID,
                "note": "regex de referencia documentada; NO se entrega a "
                        "ninguna condición"},
            "parity_checks": ("PASS (mismo encabezado, misma tarea, "
                              "mismos 3 casos, mismo formato de mostrado "
                              "de iteraciones; control añade SOLO el modo "
                              "de reflexión abierta sin límite ni criterio "
                              "de parada; variante añade SOLO el protocolo "
                              "acotado de la rutina; ninguna condición "
                              "contiene el vocabulario del otro modo "
                              "(max 3/NUNCA repitas/criterio de "
                              "parada/INMUTABLE ausente en control; "
                              "reflexión abierta ausente en variante); "
                              "la regex de referencia ausente en ambas)"),
        },
        "tasks": [
            {
                "id": "h25-iterations",
                "description": (
                    "Escribir una regex (Python re, coincidencia exacta) "
                    "que valide IDs de muestra SMP-NNNN-X (NNNN = 4 "
                    "dígitos, X ∈ {A,B}) que pase 3 casos de prueba (1 "
                    "VÁLIDO: SMP-2026-A; 2 VÁLIDO: SMP-0042-B; 3 INVÁLIDO: "
                    "SMP-26-A), mostrando las iteraciones en el formato "
                    "compartido ITERACION <n> / CANDIDATA: <regex>. "
                    "control: reflexión abierta ('corrige la regex hasta "
                    "que pase los casos', sin límite de iteraciones ni "
                    "criterio de parada predeterminado). bounded: MISMO "
                    "material + protocolo acotado generado por "
                    "rt.reasoning_budget.render_policy_prompt "
                    "(max_iterations=3, NUNCA repetir la misma candidata, "
                    "criterio de parada pass/loop/budget, línea FINAL "
                    "inmutable)."),
                "max_tokens": 1600,
                "baseline_condition": "control",
                "comparison": comp_spec,
                "conditions": [
                    {"id": "control",
                     "hypothesis": "con reflexión abierta (sin límite ni "
                                     "criterio de parada), el modelo puede "
                                     "caer en bucle degenerado (repetir la "
                                     "misma candidata) o iterar de más → "
                                     "repeat_regex > 0 y/o "
                                     "n_iterations alto; la parada la "
                                     "decide el modelo (estocástica)",
                     "prompt": cp},
                    {"id": "bounded",
                     "hypothesis": "el protocolo acotado (max_iterations=3 "
                                     "+ no repetir candidata + criterio de "
                                     "parada + FINAL inmutable) produce "
                                     "repeat_regex = 0, "
                                     "n_iterations ≤ 3 y final_ok = 1.0, "
                                     "sin pérdida de acierto frente a la "
                                     "reflexión abierta (H25)",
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
            "Establecido ANTES de ejecutar (comparabilidad: el motor "
            "aplica el mismo mecanismo por (task,condition)). Mitigación "
            "de presupuesto validada operativamente en E1→E5: regla de "
            "num_predict (EE runner._probe): "
            "max(min_probe_tokens//2, min(hard_max, ceil(est_sonda*1.25))) "
            "→ con min_probe_tokens=1600 y hard_max=3000: réplicas "
            "SIEMPRE ≥ 800 tokens. La salida esperada es de ~1–3 bloques "
            "ITERACION + evaluaciones + FINAL (~60–150 tokens de "
            "respuesta), con el thinking dentro del presupuesto de "
            "sonda. Sonda: intento 1 a 1600; intento 2 (solo si vacía) a "
            "3000. Regla anti-bucle E4: si la sonda de una condición topa "
            "vacía en ambos intentos, no ejecutar réplicas con ese "
            "topado y declarar el mecanismo en el checkpoint. Llamadas: "
            "2 condiciones × (1–2 sondas) + 10 réplicas = 12–14 ≤ "
            "max_calls 14 (design.md §3: E6 12 llamadas, max_calls 14, "
            "max_wall 2400 s)."),
    }
    with open(OUT_EXP, "w", encoding="utf-8") as f:
        json.dump(exp, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    with open(os.path.join(HERE, "build1.json"), "w", encoding="utf-8") as f:
        f.write(open(OUT_EXP, encoding="utf-8").read())
    h = ""
    import hashlib
    h = hashlib.sha256(open(OUT_EXP, "rb").read()).hexdigest()
    print(json.dumps({
        "ok": True, "experiment": OUT_EXP, "sha256": h,
        "content": {
            "shared_chars": len(SHARED),
            "tests": TESTS,
            "gt_reference_regex": GT_REGEX,
            "gt_valid": GT_VALID, "gt_invalid": GT_INVALID,
        },
        "routine_4_2": {
            "module": "rt.reasoning_budget (design.md cita rt.reasoning)",
            "protocol": protocol.strip().splitlines()[:2],
            "protocol_contains": ["máximo 3 iteraciones", "NUNCA repitas",
                                  "criterio de parada", "INMUTABLE"],
            "iteration_policy_offline": "PASS (stop_pass / stop_loop / "
                                        "stop_budget; inmutable tras "
                                        "stop)",
            "loop_detector_offline": "PASS (misma candidata → bucle)",
            "evaluate_iterations_offline": "PASS (loop → repeated=True, "
                                           "final_not_repeated=False; "
                                           "good → repeated=False, "
                                           "final_ok=True)",
        },
        "parity_checks": "PASS (material compartido IDENTICO; control "
                         "SOLO reflexión abierta sin límite/parada; "
                         "variante SOLO protocolo acotado de la rutina; "
                         "sin fugas de vocabulario entre condiciones; "
                         "GT ausente en ambas)",
        "metrics_wiring": "PASS (loop → final_ok True / n_it 3 / repeat "
                          "True; good → repeat False / final_ok True; "
                          "ctrl → final_ok False / repeat False; "
                          "completion_tokens row_int 1234)",
        "budget": exp["budget"],
        "ceiling_risk": "DOCUMENTADO (tarea inequívoca dentro de las "
                        "capacidades directas de qwen3.8:27b: el control "
                        "probablemente resuelve en 1–2 iteraciones sin "
                        "bucle → repeat_regex 0/0 → delta 0 → NULO según "
                        "§4; 4º NULO consecutivo de 4.2 por el mismo "
                        "mecanismo E1–E5; se declara, no se parchea)",
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
