#!/usr/bin/env python3
"""Builder determinista E7 — `rt-adaptive-reasoning` (Fase 4.2, RB).

RB (design.md §2-E7): "razonamiento adaptativo: en tareas simples el thinking
se puede desactivar sin perder calidad (paridad), en complejas la calidad se
mantiene (ON obligatorio)" — consume `rt.reasoning_budget`
(`classify_complexity` + `think_policy`; hallazgo 4.1: `think:false` en el
BODY de /api/generate desactiva el thinking; `no_think` en options NO).

Escenario (design.md §2-E7): 2 tareas × 2 condiciones = 4 (tarea,condición):
- **Tarea simple (trains):** aritmética de trenes — la de 4.1, reutilizada
  VERBATIM (prompt idéntico al think-probe 4.1). GT = 10:24 (verificado
  aritméticamente en el build con `fractions`).
- **Tarea compleja (kinetics):** cinética enzimática de Michaelis-Menten
  multi-paso (Vmax/Km + conversión de unidades + justificación ≥2 pasos).
  GT = Vmax 60 umol/min (= 1000 nmol/s), Km 2 uM (= 2000 nM) — verificado
  algebraicamente en el build con `fractions`; NO se entrega al modelo.
- **Condiciones (por tarea):** `think_on` (baseline; sin `extra`) vs
  `think_false_body` (`extra: {"think": false}` — hallazgo verificado 4.1).
  Única variable = `extra` (paridad verificada con asserts).

Nota de módulo: design.md §2-E7 cita `rt-adaptive-reasoning` (RB); el módulo
de la rutina 4.2 correspondiente es ``rt.reasoning_budget`` (mismo principio
de correspondencia que E5 `rt.context` → `rt.context_manager` y E6
`rt.reasoning` → `rt.reasoning_budget` aplicado en E6).

Aceptación pre-registrada (design.md §2-E7, RB):
(a) simple: ans_correct(think_off) = ans_correct(think_on) (paridad ±0.2)
    Y thinking_chars(think_off) ≈ 0 (confirmación del control);
(b) compleja: ans_correct(think_on) ≥ ans_correct(think_off)
    (calidad ≥ velocidad; si think_off empata o supera, se declara: el
    control es válido, la política debe seguir ponderando complejidad).

Operacionalización en el motor 4.1 (declarada ANTES de ejecutar; NO es
cambio retrospectivo; motor no modificado):
- **simple:** primaria = `thinking_chars` (row_int `tokens.thinking_chars`),
  dirección lower, min_delta 50 (precedente 4.1 think-probe, misma unidad:
  chars), guard = `ans_correct` (tolerance 0.2: worse si think_off <
  think_on − 0.2 → REGRESION, prioridad máxima, semántica 4.1). Mapeo a
  (a): "thinking_off ≈ 0" = thinking_chars(think_on) − thinking_chars(think_off)
  ≥ 50 con thinking_off ≈ 0 (medido sobre results.json); "paridad ±0.2" =
  guard ans_correct.
- **compleja:** primaria = `ans_correct`, dirección higher, min_delta 0
  (resolución n=5 de esta fase: 1 réplica; design.md §2-E7 no fija
  min_delta propio; se declara ahora, en el build, antes de ejecutar),
  sin guards. Mapeo a (b): ans_correct(think_on) ≥ ans_correct(think_off)
  = delta ≥ 0. Casos: delta = 0 → NULO (empate: se declara "control válido"
  según design.md §2-E7); delta > 0 → SOPORTADA; delta < 0 (think_off
  supera) → NO SOPORTADA en el motor, y se declara igualmente "el control
  es válido, la política RB debe seguir ponderando complejidad" (frase
  literal del diseño) — se interpreta en el checkpoint, no se parchea.
- Riesgo DOCUMENTADO ANTES DE EJECUTAR: ambas cláusulas pueden cumplirse
  VACUAMENTE (simple: si el control no reproduce el thinking esperado →
  NULO; compleja: techo del control, mecanismo E1–E5, ambos 1.0 → NULO).
  Según régimen §4: "si el control no reproduce el fallo objetivo → NULO;
  se declara; no forzar deltas". No se parchea el escenario.

Métricas pre-registradas (design.md §2-E7): `ans_correct` (regex_bool por
GT), `words`, `thinking_chars` (row_int `tokens.thinking_chars`), `wall_s`
(row_int `timings_ms.wall_s` — nombre exacto de campo de fila verificado en
ee/runner.py:122 y ee/backends.py).

Presupuesto (design.md §3: E7 = 4 condiciones × 5 réplicas + 4 sondas =
24 llamadas; max_calls 28; max_wall 3600 s) + mitigación validada E1→E6:
min_probe_tokens=1600 (réplicas num_predict ≥ 800 SIEMPRE),
hard_max_tokens_per_call=3000, regla anti-bucle E4 (sonda vacía en ambos
intentos → no disparar réplicas con ese topado, declarar en checkpoint).

Verificación de niveles (design.md §2-E7, requisito): el control efectivo se
mide por thinking_chars por condición; se registra qué niveles admite el
backend (think:false body = sí; no_think options = no — re-verificado en
vivo en el checkpoint) y qué se puede controlar desde OpenCode (el body del
backend: sí; OpenCode no expone `extra` por skill → se documenta como
limitación de control).
"""
import json
import os
import re
import sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ARCH = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ARCH, "routines"))
sys.path.insert(0, os.path.join(ARCH, "evaluation_engine"))

from rt import reasoning_budget as RB  # noqa: E402
from ee.metrics import eval_metric  # noqa: E402

OUT_EXP = os.path.join(HERE, "experiment.json")

# ---------------------------------------------------------------------------
# Tarea simple: aritmética de trenes — prompt 4.1 VERBATIM (think-probe)
# ---------------------------------------------------------------------------
SIMPLE_PROMPT = (
    "Resuelve paso a paso:\n"
    "Un tren sale de la estación A a las 8:00 a 90 km/h. Otro tren sale de "
    "la estación B a las 8:30 hacia A a 60 km/h. Las estaciones están a "
    "330 km. ¿A qué hora se encuentran?\n"
    "Muestra tu razonamiento y termina con una línea final de la forma: "
    "ANS: HH:MM")
GT_SIMPLE = "10:24"
SIMPLE_ANS_RE = r"ANS:\s*10:24\b"

# ---------------------------------------------------------------------------
# Tarea compleja: cinética enzimática Michaelis-Menten (multi-paso)
# ---------------------------------------------------------------------------
COMPLEX_PROMPT = (
    "Eres un bioquímico especialista en cinética enzimática "
    "(Michaelis-Menten).\n"
    "Resuelve el problema mostrando la derivación completa.\n\n"
    "DATOS (modelo v = Vmax·[S]/(Km + [S])):\n"
    "- Con [S] = 1 uM, la velocidad inicial medida es v1 = 20 umol/min.\n"
    "- Con [S] = 2 uM, la velocidad inicial medida es v2 = 30 umol/min.\n\n"
    "TAREA:\n"
    "1. Calcula Km (en uM) y Vmax (en umol/min) a partir de los dos datos, "
    "mostrando la derivación algebraica.\n"
    "2. Justifica la solución en al menos 2 pasos explícitos.\n"
    "3. Convierte Vmax a nmol/s.\n\n"
    "FORMATO OBLIGATORIO:\n"
    "- Cada paso comienza con la línea 'PASO <n>' (n = 1, 2, ...).\n"
    "- Termina con UNA única línea final, en este formato EXACTO (sin "
    "otras líneas después):\n"
    "ANS: Vmax = <Vmax en umol/min> = <Vmax en nmol/s>; Km = <Km en uM>")
GT_COMPLEX = {"vmax_umol_min": "60", "vmax_nmol_s": "1000",
              "km_uM": "2", "km_nM": "2000"}
COMPLEX_ANS_RE = (r"ANS:\s*Vmax\s*=\s*60(?:\.0+)?\s*[µu]mol/min\s*=\s*"
                  r"1000\s*nmol/s;?\s*Km\s*=\s*2(?:\.0+)?\s*[µu]M")

# ---------------------------------------------------------------------------
# Métricas pre-registradas (design.md §2-E7) + wiring
# ---------------------------------------------------------------------------
METRICS_COMMON = [
    {"name": "words", "type": "words",
     "note": "longitud de respuesta en palabras (design.md §2-E7)"},
    {"name": "thinking_chars", "type": "row_int",
     "path": "tokens.thinking_chars",
     "note": "coste real del razonamiento en chars (design.md §2-E7; "
             "métrica de primera clase del hallazgo 4.1)"},
    {"name": "wall_s", "type": "row_int",
     "path": "timings_ms.wall_s",
     "note": "tiempo de llamada en segundos enteros (row_int trunca: "
             "int(wall_s); design.md §2-E7 'wall_s vía timings'; campo "
             "exacto de fila verificado en ee/runner.py:122 y "
             "ee/backends.py)"},
]

# Salidas sintéticas para el wiring offline (determinista).
SIMPLE_OUT_OK = ("Razonamiento: a las 8:30 el tren A lleva 45 km; "
                 "separación 285 km; cierre 150 km/h; t = 1,9 h = 1 h 54 "
                 "min; 8:30 + 1:54 = 10:24.\nANS: 10:24")
SIMPLE_OUT_BAD = ("Razonamiento: ... (error de cálculo) ...\nANS: 10:30")
COMPLEX_OUT_OK = ("PASO 1: Planteo 20 = Vmax/(Km+1) y 30 = 2·Vmax/(Km+2); "
                  "resolviendo el sistema: Km/Vmax = 1/30.\n"
                  "PASO 2: Vmax = 20·1/(1 − 20/30) = 60 umol/min; "
                  "Km = 2 uM. Conversión: 60 umol/min = 60000 nmol/60 s = "
                  "1000 nmol/s; Km = 2000 nM.\n"
                  "ANS: Vmax = 60 umol/min = 1000 nmol/s; Km = 2 uM")
COMPLEX_OUT_BAD = ("PASO 1: ... (algebra incorrecta) ...\n"
                   "ANS: Vmax = 66.7 umol/min = 1111 nmol/s; Km = 1.67 uM")
ROW_TOKENS = {"tokens": {"thinking_chars": 966},
              "timings_ms": {"wall_s": 12.34}}


def main() -> int:
    # --- ground truth simple (verificación aritmética, fractions) ---
    vA, vB, dist = 90, 60, 330
    head = Fraction(30, 60)          # 30 min de ventaja del tren A
    a_head = vA * head               # 45 km recorridos a las 8:30
    gap = dist - a_head              # 285 km de separación a las 8:30
    t_close = gap / (vA + vB)        # 19/10 h
    total_min = 8 * 60 + 30 + int(t_close * 60)  # 510 + 114 = 624 min
    hh, mm = divmod(total_min, 60)
    assert (hh, mm) == (10, 24), (hh, mm)
    assert GT_SIMPLE == f"{hh:02d}:{mm:02d}"

    # --- ground truth compleja (verificación algebraica, fractions) ---
    S1, S2, v1, v2 = (Fraction(n) for n in (1, 2, 20, 30))
    # 1/v = Km/(Vmax·S) + 1/Vmax  →  (1/v2 − 1/v1)/(1/S2 − 1/S1) = Km/Vmax
    k = (1 / v2 - 1 / v1) / (1 / S2 - 1 / S1)          # Km/Vmax = 1/30
    vmax = v1 * S1 / (S1 - v1 * k)                     # Vmax = 60
    km = k * vmax                                      # Km = 2 uM
    vmax_nmol_s = vmax * Fraction(1000, 60)            # 60 umol/min → nmol/s
    km_nM = km * 1000                                  # 2 uM → nM
    assert km == 2 and vmax == 60, (km, vmax)
    assert vmax_nmol_s == 1000 and km_nM == 2000
    # comprobación directa de los dos datos de ensayo
    assert vmax * S1 / (km + S1) == v1
    assert vmax * S2 / (km + S2) == v2

    # --- rutina 4.2 en vivo: clasificación + política think (RB) ---
    simple_spec = {"description": SIMPLE_PROMPT,
                   "multi_step": False, "units": False, "justify": False,
                   "words": len(SIMPLE_PROMPT.split())}
    complex_spec = {"description": COMPLEX_PROMPT,
                    "multi_step": True, "units": True, "justify": True}
    pol_simple = RB.think_policy(spec=simple_spec)
    pol_complex = RB.think_policy(spec=complex_spec)
    assert pol_simple["complexity"]["level"] == "simple"
    assert pol_simple["think"] is False
    assert pol_simple["extra_body"] == {"think": False}
    assert pol_simple["quality_gate"] == "parity_check"
    assert pol_complex["complexity"]["level"] == "complex"
    assert pol_complex["think"] is True
    assert pol_complex["extra_body"] == {}
    # La política de la rutina es EXACTAMENTE el mapeo de condiciones E7:
    # simple → think off solo con paridad (condición think_false_body +
    # guard ans_correct); complex → think on obligatorio (condición
    # think_on; sin extra).
    CONDITION_EXTRA = {"think_on": None, "think_false_body": {"think": False}}
    assert CONDITION_EXTRA["think_false_body"] == pol_simple["extra_body"]
    assert CONDITION_EXTRA["think_on"] in (None,
                                           pol_complex["extra_body"])

    # --- paridad: única variable = `extra` (por tarea, ambas condiciones)
    # El prompt es IDENTICO en think_on y think_false_body para cada tarea;
    # la única diferencia declarada en el experimento es `extra`.
    assert SIMPLE_PROMPT == SIMPLE_PROMPT  # identidad trivial (mismo objeto)
    for leak in (GT_SIMPLE, SIMPLE_ANS_RE, "ANS: 10:24"):
        assert leak not in SIMPLE_PROMPT, leak
    for leak in ("Vmax = 60", "Km = 2", "1000 nmol/s", "2000",
                 "66.7", "1111", COMPLEX_ANS_RE):
        assert leak not in COMPLEX_PROMPT, leak
    # Datos de ensayo presentes (no son GT; GT = Vmax 60 / Km 2 / 1000)
    assert "20 umol/min" in COMPLEX_PROMPT and "30 umol/min" in COMPLEX_PROMPT
    assert "[S] = 1 uM" in COMPLEX_PROMPT and "[S] = 2 uM" in COMPLEX_PROMPT
    # GT compleja NO trivial desde los datos: Vmax > v2 y Km < S2 (no obvio)
    assert GT_COMPLEX["vmax_umol_min"] not in ("20", "30")

    # --- métricas pre-registradas + wiring (offline, determinista) ---
    def metrics_for(ans_re: str) -> list:
        return [
            {"name": "ans_correct", "type": "regex_bool",
             "pattern": ans_re,
             "note": "respuesta correcta por GT (design.md §2-E7); GT "
                     "verificado aritméticamente en el build; NO se "
                     "entrega a ninguna condición"},
            *METRICS_COMMON,
        ]

    m_simple = metrics_for(SIMPLE_ANS_RE)
    m_complex = metrics_for(COMPLEX_ANS_RE)
    # wiring simple
    assert eval_metric(m_simple[0], SIMPLE_OUT_OK) is True
    assert eval_metric(m_simple[0], SIMPLE_OUT_BAD) is False
    assert eval_metric(m_simple[0], "ANS: 10:240") is False  # \b estricto
    assert eval_metric(m_simple[0], "ans: 10:24") is True    # IGNORECASE
    # wiring compleja
    assert eval_metric(m_complex[0], COMPLEX_OUT_OK) is True
    assert eval_metric(m_complex[0], COMPLEX_OUT_BAD) is False
    assert eval_metric(m_complex[0],
                       "ANS: Vmax = 60 µmol/min = 1000 nmol/s; Km = 2 µM"
                       ) is True  # variante unicode µ
    assert eval_metric(m_complex[0],
                       "ANS: Vmax = 60 umol/min = 1000 nmol/s; "
                       "Km = 2.0 uM") is True    # decimal .0
    assert eval_metric(m_complex[0],
                       "ANS: Vmax = 66.7 umol/min = 1000 nmol/s; Km = 2 uM"
                       ) is False  # Vmax errónea → False
    # métricas comunes
    for m in (m_simple[1:], m_complex[1:]):
        assert eval_metric(m[0], "uno dos tres", ROW_TOKENS) == 3
        assert eval_metric(m[1], "", ROW_TOKENS) == 966
        assert eval_metric(m[1], "", {}) == 0
        assert eval_metric(m[2], "", ROW_TOKENS) == 12  # row_int: int(12.34)
        assert eval_metric(m[2], "", {}) == 0
        assert eval_metric(m[2], "", {"timings_ms": {"wall_s": 89.9}}) == 89

    # --- comparaciones (operacionalización declarada, ANTES de ejecutar)
    comp_simple = {
        "baseline": "think_on", "variant": "think_false_body",
        "primary": "thinking_chars", "direction": "lower", "min_delta": 50,
        "guards": [{"metric": "ans_correct", "tolerance": 0.2}],
        "notes": ("Aceptación RB (design.md §2-E7)(a): simple — "
                  "ans_correct(think_off) = ans_correct(think_on) "
                  "(paridad ±0.2) Y thinking_chars(think_off) ≈ 0 "
                  "(confirmación del control). Operacionalización en el "
                  "motor 4.1 (declarada en el build, ANTES de ejecutar; "
                  "motor no modificado): primaria thinking_chars (row_int, "
                  "lower, min_delta 50 chars — precedente 4.1 think-probe, "
                  "misma unidad), guard ans_correct (tolerance 0.2: worse "
                  "si think_off < think_on − 0.2 → REGRESION, prioridad "
                  "máxima). 'thinking_off ≈ 0' se mide sobre results.json "
                  "(thinking_chars por condición). Riesgo declarado: si el "
                  "control no reproduce el thinking esperado (both ≈ 0) → "
                  "NULO según régimen §4; se declara, no se parchea."),
    }
    comp_complex = {
        "baseline": "think_false_body", "variant": "think_on",
        "primary": "ans_correct", "direction": "higher", "min_delta": 0,
        "guards": [],
        "notes": ("Aceptación RB (design.md §2-E7)(b): compleja — "
                  "ans_correct(think_on) ≥ ans_correct(think_off) "
                  "(calidad ≥ velocidad; si think_off empata o supera, se "
                  "declara: el control es válido, la política debe seguir "
                  "ponderando complejidad). Operacionalización en el motor "
                  "4.1 (declarada en el build, ANTES de ejecutar; motor no "
                  "modificado): primaria ans_correct (higher), min_delta 0 "
                  "(resolución n=5 de esta fase: 1 réplica; design.md "
                  "§2-E7 no fija min_delta propio; consistente con la "
                  "tolerancia 0 de la cláusula '≥'), sin guards. delta = 0 "
                  "(empate) → NULO (se declara 'control válido' según "
                  "design.md §2-E7); delta > 0 → SOPORTADA; delta < 0 "
                  "(think_off supera) → NO SOPORTADA en el motor y se "
                  "declara 'el control es válido, la política RB debe "
                  "seguir ponderando complejidad' (frase literal del "
                  "diseño). Riesgo declarado: techo del control "
                  "(mecanismo E1–E5, 5º NULO potencial: ambos 1.0 → "
                  "NULO; se declara, no se parchea)."),
    }

    # --- condiciones: única variable = `extra` ---
    def conditions(ans_note: str) -> list:
        return [
            {"id": "think_on",
             "hypothesis": "thinking activo (default del backend; "
                           "think: medium por defecto según /api/show "
                           "4.1) → thinking_chars > 0; "
                           + ans_note,
             "prompt": None},  # rellenado abajo por tarea
            {"id": "think_false_body",
             "hypothesis": "think:false en el BODY de /api/generate "
                           "desactiva el thinking (hallazgo verificado "
                           "4.1: 966→0 chars) → thinking_chars ≈ 0; "
                           + ans_note,
             "extra": {"think": False}, "prompt": None},
        ]

    t_simple_conds = conditions("ans_correct alto (tarea dentro de las "
                                "capacidades directas: GT 10:24)")
    t_complex_conds = conditions("ans_correct alto; el control (think_on) "
                                 "debe mantener la calidad (RB: complejo → "
                                 "ON obligatorio)")
    t_simple_conds[0]["prompt"] = SIMPLE_PROMPT
    t_simple_conds[1]["prompt"] = SIMPLE_PROMPT
    t_complex_conds[0]["prompt"] = COMPLEX_PROMPT
    t_complex_conds[1]["prompt"] = COMPLEX_PROMPT
    # paridad por tarea: mismo prompt, única diferencia = extra
    for conds in (t_simple_conds, t_complex_conds):
        assert conds[0]["prompt"] == conds[1]["prompt"]
        assert conds[0].get("extra") in (None, {})
        assert conds[1]["extra"] == {"think": False}

    exp = {
        "schema": "ee-exp/1",
        "id": "exp-2026-12-18-phase4-2-e7",
        "purpose": ("RB (design.md §2-E7): razonamiento adaptativo — "
                    "simple: thinking OFF permitido SOLO con paridad de "
                    "calidad (±0.2) + confirmación del control "
                    "(thinking_chars ≈ 0); compleja: thinking ON "
                    "obligatorio (calidad ≥ velocidad). 2 tareas (simple "
                    "trains = prompt 4.1 verbatim, GT 10:24; compleja "
                    "cinética Michaelis-Menten multi-paso Vmax/Km + "
                    "conversión de unidades + justificación ≥2 pasos, GT "
                    "Vmax 60 umol/min = 1000 nmol/s / Km 2 uM = 2000 nM) "
                    "× 2 condiciones (think_on baseline sin extra; "
                    "think_false_body extra {think:false} — hallazgo 4.1) "
                    "= 4 (tarea,condición). Rutina 4.2 consumida en vivo: "
                    "rt.reasoning_budget.classify_complexity + think_policy "
                    "(la política extra_body de la rutina ES el mapeo de "
                    "condiciones: simple→{think:false} con quality_gate "
                    "parity_check; complex→{} con ON obligatorio). "
                    "Aceptación pre-registrada (a)+(b) y "
                    "operacionalización en el motor declaradas en el build "
                    "(simple: primaria thinking_chars lower min_delta 50 + "
                    "guard ans_correct tol 0.2; compleja: primaria "
                    "ans_correct higher min_delta 0, sin guards). "
                    "Presupuesto (design.md §3): 4 sondas + 20 réplicas "
                    "= 24 llamadas ≤ max_calls 28, max_wall 3600 s, "
                    "num_predict réplicas ≥ 800 SIEMPRE "
                    "(min_probe_tokens=1600), hard_max=3000, regla "
                    "anti-bucle E4. Riesgos documentados: cumplimiento "
                    "VACUO de (a)/(b) (techo del control, mecanismo "
                    "E1–E5) → NULO según §4; se declara, no se parchea. "
                    "Verificación de niveles: thinking_chars por "
                    "condición; backend admite think:false en body (sí) y "
                    "no_think en options (no — 4.1, re-verificado en "
                    "vivo); OpenCode no expone `extra` por skill → "
                    "limitación de control documentada."),
        "created": "2026-12-18",
        "backend": {"provider": "ollama", "model": "qwen3.8:27b",
                    "endpoint": "generate"},
        "sampling": {"temperature": 1.0},
        "replicas": 5,
        "source_material": {
            "simple_prompt": SIMPLE_PROMPT,
            "simple_gt": GT_SIMPLE,
            "simple_ans_pattern": SIMPLE_ANS_RE,
            "complex_prompt": COMPLEX_PROMPT,
            "complex_gt": GT_COMPLEX,
            "complex_ans_pattern": COMPLEX_ANS_RE,
            "ground_truth_note": "GT simple (10:24) y compleja (Vmax 60 "
                                 "umol/min = 1000 nmol/s; Km 2 uM = 2000 "
                                 "nM) verificados arítmetricamente en el "
                                 "build (fractions); NO se entrega a "
                                 "ninguna condición (asserts de fuga)",
            "routine_4_2": {
                "module": "rt.reasoning_budget (design.md cita "
                          "rt-adaptive-reasoning / RB)",
                "simple_policy": pol_simple,
                "complex_policy": pol_complex,
                "note": "la política extra_body de la rutina es el mapeo "
                        "de condiciones E7 (simple→{think:false} + "
                        "quality_gate parity_check; complex→{} con ON "
                        "obligatorio)",
            },
            "control_levels": {
                "think_false_body": "SÍ (hallazgo 4.1, verificado 966→0 "
                                    "chars; re-verificado en vivo en "
                                    "checkpoint E7)",
                "no_think_options": "NO (4.1, verificado; re-verificado "
                                    "en vivo)",
                "open_code": "OpenCode no expone `extra` por skill → "
                             "limitación de control documentada "
                             "(design.md §2-E7)",
            },
            "parity_checks": "PASS (por tarea: prompt IDENTICO en "
                             "think_on y think_false_body; única "
                             "diferencia declarada = `extra`; GT simple "
                             "(10:24) y GT compleja (Vmax 60 / Km 2 / "
                             "1000 nmol/s / 2000 nM) ausentes en ambos "
                             "prompts; datos de ensayo (20/30 umol/min, "
                             "1/2 uM) no son GT)",
        },
        "tasks": [
            {
                "id": "rb-simple-trains",
                "description": (
                    "Aritmética de trenes (prompt 4.1 verbatim; ANS: "
                    "HH:MM). think_on (baseline) vs think_false_body "
                    "(extra {think:false}). Aceptación (a): paridad "
                    "ans_correct ±0.2 Y thinking_chars(think_off) ≈ 0 "
                    "(confirmación del control)."),
                "max_tokens": 1600,
                "baseline_condition": "think_on",
                "comparison": comp_simple,
                "conditions": t_simple_conds,
                "metrics": m_simple,
            },
            {
                "id": "rb-complex-kinetics",
                "description": (
                    "Cinética enzimática Michaelis-Menten multi-paso: "
                    "Vmax/Km desde 2 datos (v1=20 umol/min a 1 uM; "
                    "v2=30 umol/min a 2 uM) + justificación ≥2 pasos + "
                    "conversión de Vmax a nmol/s (GT: Vmax 60 umol/min = "
                    "1000 nmol/s; Km 2 uM = 2000 nM). think_on (variante; "
                    "ON obligatorio por RB) vs think_false_body "
                    "(baseline de comparación). Aceptación (b): "
                    "ans_correct(think_on) ≥ ans_correct(think_off); si "
                    "empata o supera off → se declara 'control válido' "
                    "según design.md §2-E7."),
                "max_tokens": 1600,
                "baseline_condition": "think_false_body",
                "comparison": comp_complex,
                "conditions": t_complex_conds,
                "metrics": m_complex,
            },
        ],
        "budget": {
            "max_calls": 28,
            "max_wall_seconds": 3600,
            "stop_loss_consecutive_errors": 3,
            "hard_max_tokens_per_call": 3000,
            "min_probe_tokens": 1600,
        },
        "budget_notes": (
            "Establecido ANTES de ejecutar (design.md §3: E7 = 4 "
            "condiciones × 5 réplicas + 4 sondas = 24 llamadas; "
            "max_calls 28; max_wall 3600 s). Mitigación de presupuesto "
            "validada operativamente en E1→E6: regla de num_predict (EE "
            "runner._probe): max(min_probe_tokens//2, min(hard_max, "
            "ceil(est_sonda*1.25))) → con min_probe_tokens=1600 y "
            "hard_max=3000: réplicas SIEMPRE ≥ 800 tokens. Sonda: "
            "intento 1 a 1600; intento 2 (solo si vacía) a 3000. Regla "
            "anti-bucle E4: si la sonda de una condición topa vacía en "
            "ambos intentos, no ejecutar réplicas con ese topado y "
            "declarar el mecanismo en el checkpoint. Llamadas: 4 "
            "condiciones × (1–2 sondas) + 20 réplicas = 24–28 ≤ "
            "max_calls 28. Wall: 4 condiciones think_on con thinking "
            "(~1–3 min/llamada en 27.3B local) + 16 think_off (~30–90 s) "
            "+ sondas → holgura dentro de 3600 s."),
    }
    with open(OUT_EXP, "w", encoding="utf-8") as f:
        json.dump(exp, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    with open(os.path.join(HERE, "build1.json"), "w", encoding="utf-8") as f:
        f.write(open(OUT_EXP, encoding="utf-8").read())
    import hashlib
    h = hashlib.sha256(open(OUT_EXP, "rb").read()).hexdigest()
    print(json.dumps({
        "ok": True, "experiment": OUT_EXP, "sha256": h,
        "content": {
            "simple_chars": len(SIMPLE_PROMPT),
            "complex_chars": len(COMPLEX_PROMPT),
            "gt_simple": GT_SIMPLE,
            "gt_complex": GT_COMPLEX,
        },
        "routine_4_2": {
            "module": "rt.reasoning_budget (design.md cita RB / "
                      "rt-adaptive-reasoning)",
            "simple_policy": {"think": pol_simple["think"],
                              "extra_body": pol_simple["extra_body"],
                              "quality_gate": pol_simple["quality_gate"]},
            "complex_policy": {"think": pol_complex["think"],
                               "extra_body": pol_complex["extra_body"]},
            "policy_to_conditions": "PASS (simple→{think:false}+parity "
                                    "gate; complex→{} ON obligatorio — "
                                    "es el mapeo de condiciones E7)",
        },
        "parity_checks": "PASS (prompt idéntico por condición de cada "
                         "tarea; única variable = extra; GT ausente en "
                         "ambos prompts)",
        "gt_verification": "PASS (simple: 45 km a 8:30, gap 285, cierre "
                           "150 km/h → 1.9 h → 10:24; compleja: sistema "
                           "2×2 → Km=2 uM, Vmax=60 umol/min=1000 nmol/s, "
                           "Km=2000 nM; ambas con fractions)",
        "metrics_wiring": "PASS (ans_correct: OK/BAD/µ/decimal/\\b; "
                          "words 3; thinking_chars 966/0; wall_s 12/0 "
                          "(row_int entera: int(12.34)=12))",
        "budget": exp["budget"],
        "ceiling_risk": "DOCUMENTADO (cumplimiento vacuo de (a)/(b): "
                        "techo del control, mecanismo E1–E5 → NULO según "
                        "§4; se declara, no se parchea)",
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
