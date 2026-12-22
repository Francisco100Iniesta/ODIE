#!/usr/bin/env python3
"""Builder determinista E3 — `rt-h22-manifest` (Fase 4.2).

H22 (design.md §2-E3): "context manifest (budget + capas + prioridad + orden)
reduce la variabilidad de salida y el consumo de tokens" (repo5 §4 T22/T28/T5).

Escenario (design.md §2-E3): extraer 3 hallazgos cuantitativos (ground truth)
de un texto de laboratorio ~1 K palabras con 4 distractores numéricos.

- **control**: texto crudo (misma información) + instrucción simple.
- **manifest**: MISMO contenido organizado en capas y envuelto por el
  manifiesto de contexto generado por ``rt.context_manager.make_manifest()``
  (capas, presupuesto, prioridad, orden) y renderizado por
  ``rt.context_manager.render_context_prompt()`` (artefacto 4.2 en vivo),
  con la MISMA instrucción de extracción (paridad de contenido e instrucción;
  la única variable = representación del contexto).

Métricas pre-registradas (design.md §2-E3): ``correct`` (extract_accuracy,
GT 3), ``findings_set`` (extract_set → distinct_sets/jaccard_mean),
``completion_tokens`` (row_int), ``thinking_chars`` (row_int).
Métrica exploratoria (solicitada 2026-12-19; NO participa en la aceptación
pre-registrada): ``distractor_rejection`` (marker_count de los 4
distractores) — preservación de información crítica / rechazo de distractores.
Aceptación pre-registrada: jaccard(manifest) ≥ 0.75 Y correct(manifest) ≥
correct(control) Y (completion_tokens(manifest) ≤ control O
thinking_chars(manifest) ≤ control). El motor EE codifica la 1ª parte
relativa como métrica primaria (correct, higher, min_delta 0.0) y la
aceptación completa se evalúa sobre results.json en el checkpoint — mismo
principio que E1/E2: la aceptación pre-registrada rige.

Presupuesto experimental (ESTABLECIDO ANTES DE EJECUTAR; se traslada la
mitigación de E2 validada operativamente en E1: piso de num_predict ≥ 800):
- min_probe_tokens=1600 → num_predict de réplicas = max(1600//2, ...) →
  **≥ 800 SIEMPRE** (≥2.17× el peor caso observado en E1).
- hard_max_tokens_per_call=3000 → techo de la sonda (escala ×3) y de
  num_predict si la sonda estima >2400.
- Llamadas: 2 condiciones × 1–2 sondas + 10 réplicas = 12–14 = max_calls
  (design.md §3: E3 12 llamadas, max_calls 14, max_wall 2400 s).

Riesgo de efecto techo (DOCUMENTADO ANTES DE EJECUTAR; no se modifica el
protocolo):
- Dificultad baja del escenario para qwen3.8:27b: es previsible
  correct=1.0 en AMBAS condiciones → delta primario 0 → NULO (régimen §4:
  si el control no reproduce el fallo objetivo —variabilidad alta o consumo
  elevado— la hipótesis no es confirmable; se declara, como en E2).
- El formato de respuesta estricto (3 líneas HALLAZGO) acota la variabilidad
  de salida en ambas condiciones → jaccard_mean probablemente ~1.0 en ambas
  → el componente "varianza↓" de H22 tiene poca discriminación (techo
  impuesto por el propio formato).
- Conclusión operada: se ejecuta el diseño pre-registrado SIN cambios; si el
  techo se materializa, el veredicto se declara NULO con la evidencia y las
  métricas secundarias exploratorias (consumo, eficiencia de razonamiento,
  preservación de información crítica) se reportan como hallazgos.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARCH = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ARCH, "routines"))
sys.path.insert(0, os.path.join(ARCH, "evaluation_engine"))

from rt import context_manager as C  # noqa: E402
from rt.common import sha256_text  # noqa: E402
from ee.metrics import eval_metric  # noqa: E402

OUT_EXP = os.path.join(HERE, "experiment.json")

# ---------------------------------------------------------------------------
# Texto de laboratorio (~1 K palabras). Exactamente 7 tokens numéricos:
# 3 hallazgos GT + 4 distractores (design.md §2-E3). Verificado por assert.
# ---------------------------------------------------------------------------
SECTION_PROTOCOL = """PROTOCOL
El objetivo de la corrida era purificar la proteína recombinante
expresada en E. coli y caracterizar la preparación final el mismo
día. La lisis celular se realizó por sonicación en tampón de lisis
con inhibidores de proteasas; el sobrenadante se clarificó por
centrifugación durante la sobrenochada, a baja temperatura, antes
de la carga en columna.
La resina se equilibró con tampón de columna a pH 8.0 antes de la
carga. Tras la carga y los lavados programados, la elución se
realizó con imidazol 300 mM en tampón de elución. Las fracciones
se recogieron en tubos de 25 mL, se etiquetaron por orden de
caída y se conservaron a baja temperatura hasta la medición.
La actividad enzimática se determinó espectrofotométricamente a
longitud de onda fija, empleando sustrato cromogénico en exceso,
según el protocolo estándar del laboratorio. La concentración de
proteína se midió por el método de Bradford, con curva de
calibración preparada el mismo día. Cada parámetro quedó
registrado en el cuaderno de laboratorio electrónico y en la
bitácora de reactivos antes de su uso, de modo que la corrida sea
reproducible por cualquier miembro del equipo y los resultados
puedan ser revisados en la auditoría interna de calidad.
Las muestras se identificaron con el código de corrida y la
fecha, y se conservaron en el congelador asignado a este
proyecto. Antes de cada medición se verificó el calibrado del
espectrofotómetro con el blanco correspondiente, y se descartó
cualquier fracción con turbidez visible o con precipitados,
según el criterio de rechazo definido en el procedimiento
interno. El material consumible se retiró de la reserva
autorizada y su lote quedó anotado junto a la corrida, para
garantizar la trazabilidad completa de la preparación final.
"""

SECTION_CONTEXT = """CONTEXT
Este ensayo forma parte del seguimiento longitudinal de la
proteína recombinante iniciado semanas atrás. En las semanas
previas se ajustó el volumen de cultivo y la temperatura de
inducción, y la solubilidad de la proteína se ha mantenido estable
entre corridas. El objetivo de la caracterización de hoy es
confirmar que la preparación final conserva la actividad esperada
y que el rendimiento sigue dentro de la banda habitual del
proceso, tras los últimos ajustes del protocolo de purificación
acordados en la reunión de grupo.
La comparación de referencia se establece con la corrida
anterior, documentada en la sección de historia de este informe.
Esa corrida se consideró satisfactoria, aunque no fue la mejor
del lote, y sirve de punto de comparación para evaluar si los
ajustes recientes producen un efecto real y medible sobre la
calidad de la preparación final. Si los valores de hoy coinciden
con la banda esperada, la preparación pasará al paso siguiente
del flujo de trabajo sin cambios adicionales; si no coincide,
el equipo revisará el orden de los lavados y la concentración
del tampón de elución antes de repetir la corrida.
El laboratorio lleva varios meses con el mismo flujo de trabajo
para esta proteína, y la variabilidad entre corridas se ha
mantenido por debajo del umbral de control establecido en el
procedimiento. Cualquier desviación notable respecto a la banda
esperada debe documentarse en este informe antes de que la
preparación se use en experimentos aguas abajo, para evitar
propagar un problema de calidad a las mediciones posteriores y
para que la causa pueda rastrearse con las notas de la corrida.
"""

SECTION_WORKING = """WORKING
Resultados de la corrida actual, medidas el mismo día:
- Concentración final de la preparación tras la elución: la
  proteína purificada quedó a 12.5 mg/mL, dentro de la banda
  esperada para este lote.
- Actividad específica de la preparación final: 18.7 U/mg,
  valor que confirma una pureza funcional adecuada de la
  fracción recolectada.
- Tras la diálisis contra tampón de almacenamiento, la
  preparación retuvo 96.4% de la actividad medida antes de la
  diálisis, por lo que se considera estable y apta para el
  almacenamiento programado.
Interpretación preliminar: los tres resultados son coherentes
entre sí y con la banda esperada del proceso. La preparación
cumple los criterios de calidad para pasar al paso siguiente del
flujo de trabajo, que se acordó en la reunión de grupo de la
semana anterior. El responsable de la corrida firmó el informe
preliminar y lo dejó disponible para la revisión cruzada,
tal y como establece el procedimiento interno del laboratorio
para caracterizaciones de purificación.
Las mediciones de actividad se hicieron en triplicado técnico
para cada fracción, y los valores medios se registraron con su
desviación correspondiente antes de la interpretación. La
curva de Bradford se preparó con los estándares de referencia
del laboratorio y se ajustó dentro del rango lineal, y la
señal cromogénica se leyó tras el tiempo de reacción
reglamentario, sin desviaciones del procedimiento. En caso de
repetición de la corrida, las condiciones de elución y de
diálisis se mantendrán idénticas para que la comparación sea
directa y el efecto de cada ajuste quede bien definido.
"""

SECTION_HISTORY = """HISTORY
Corrida anterior, servida como referencia: la concentración
final obtenida entonces fue de 8.1 mg/mL, con actividad
específica algo por debajo de la del lote actual. En esa corrida
la diálisis se realizó el mismo día y la retención de actividad
fue correcta, aunque el rendimiento fue menor que el esperado.
Se documentó el ajuste del orden de los lavados aplicado en esta
corrida actual, con el objetivo de mejorar la pureza sin perder
rendimiento. El resto de las condiciones se mantuvieron
idénticas entre ambas corridas, de modo que la comparación sea
directa y el efecto de los ajustes pueda atribuirse únicamente
al cambio de protocolo de purificación acordado por el equipo.
Las notas de esa corrida quedaron archivadas junto a la
bitácora de reactivos, y los frascos de la preparación
anterior se rotelaron como referencia para futuras
comparaciones. El equipo acordó entonces documentar cada
ajuste de protocolo con su efecto medible, de modo que la
historia del proceso quede completa y cualquier miembro del
equipo pueda continuar el seguimiento sin perder contexto.
"""

SECTIONS = {
    "protocol": SECTION_PROTOCOL.strip(),
    "context": SECTION_CONTEXT.strip(),
    "working": SECTION_WORKING.strip(),
    "history": SECTION_HISTORY.strip(),
}
FULL_TEXT = "\n\n".join(SECTIONS.values())

# Hallazgos GT (3) y distractores (4): EXACTAMENTE 7 tokens numéricos.
GT_FINDINGS = ["12.5 mg/mL", "18.7 U/mg", "96.4%"]
DISTRACTORS = ["pH 8.0", "300 mM", "25 mL", "8.1 mg/mL"]
NUM_TOKENS_EXPECTED = sorted(
    ["8.0", "300", "25", "12.5", "18.7", "96.4", "8.1"], key=float)

# Instrucción COMPARTIDA (idéntica en ambas condiciones; design: control =
# "instrucción simple"; paridad de instrucción como en E1/E2).
INSTRUCTION = (
    "Extrae EXACTAMENTE 3 hallazgos cuantitativos de la corrida actual "
    "(resultado numérico con su unidad, tal como aparece en el texto). "
    "No incluyas números que sean condiciones del protocolo (pH, "
    "concentración de reactivos, volúmenes) ni resultados de corridas "
    "anteriores.\n"
    "Responde EXACTAMENTE en 3 líneas, sin nada más, con estos prefijos:\n"
    "HALLAZGO1: <hallazgo 1>\n"
    "HALLAZGO2: <hallazgo 2>\n"
    "HALLAZGO3: <hallazgo 3>\n"
)

HEADER = "Eres un analista de informes de laboratorio.\n"

FINDING_RE = r"HALLAZGO\d+:\s*(.+)"


def control_prompt() -> str:
    return (HEADER + INSTRUCTION
            + "=== TEXTO DE LABORATORIO (DATOS) ===\n"
            + FULL_TEXT + "\n"
            + "=== FIN DEL TEXTO ===\n")


def variant_prompt(manifest: dict) -> str:
    # Artefacto 4.2 en vivo: render determinista de la rutina 4.2.
    return HEADER + C.render_context_prompt(INSTRUCTION, SECTIONS,
                                            manifest)


def _manifest_norm(m: dict) -> dict:
    """Copia sin timestamp (determinista para el registro)."""
    return {k: v for k, v in m.items() if k != "ts"}


def main() -> int:
    # --- manifiesto generado por la rutina 4.2 (H22: budget+capas+prioridad+orden) ---
    manifest = C.make_manifest(
        "Informe de laboratorio: purificación de proteína recombinante",
        SECTIONS,
        window_measured=131072,  # ventana servida MEDIDA (design.md §0)
        notes="E3 rt-h22-manifest (Fase 4.2): extracción de hallazgos "
              "cuantitativos")
    man = _manifest_norm(manifest)

    # --- auto-checks del manifiesto (contenido esperado de la rutina) ---
    assert man["schema"] == "rt-manifest/1", man
    names = [e["name"] for e in man["layers"]]
    assert names == ["protocol", "context", "working", "history"], names
    assert [e["order"] for e in man["layers"]] == [1, 2, 3, 4]
    assert man["window"]["measured_tokens"] == 131072
    assert man["budget"]["chars_total"] == sum(len(t) for t in
                                               SECTIONS.values())
    assert man["policy"]["never_drop"]
    for e, name in zip(man["layers"], names):
        assert e["text_sha256"] == sha256_text(SECTIONS[name]), name

    # --- contenido: ~1 K palabras y EXACTAMENTE 7 tokens numéricos ---
    n_words = len(FULL_TEXT.split())
    assert 850 <= n_words <= 1150, n_words
    nums = sorted(re.findall(r"\d+(?:\.\d+)?", FULL_TEXT), key=float)
    assert nums == NUM_TOKENS_EXPECTED, nums
    for g in GT_FINDINGS:
        assert FULL_TEXT.count(g) == 1, g
    for d in ("pH 8.0", "300 mM", "25 mL", "8.1 mg/mL"):
        assert d in FULL_TEXT, d

    cp, vp = control_prompt(), variant_prompt(man)

    # --- paridad de contenido: el MISMO texto en ambas condiciones ---
    for sec in SECTIONS.values():
        assert sec in cp, "sección ausente en control"
        assert sec in vp, "sección ausente en manifest"
    content_words = set(FULL_TEXT.split())
    assert content_words <= set(cp.split()), "pérdida de contenido (control)"
    assert content_words <= set(vp.split()), "pérdida de contenido (manifest)"

    # --- paridad de instrucción y formato de respuesta ---
    assert INSTRUCTION.strip() in cp and INSTRUCTION.strip() in vp
    assert cp.splitlines()[0] == vp.splitlines()[0] == HEADER.splitlines()[0]
    # La única diferencia estructural = el envoltorio del manifiesto:
    assert "=== CAPA: protocol [" in vp and "=== CAPA: history [" in vp
    assert "tokens estimados" in vp
    assert "=== CAPA:" not in cp and "tokens estimados" not in cp
    assert "=== TEXTO DE LABORATORIO (DATOS) ===" in cp

    # --- métricas pre-registradas + wiring (offline, determinista) ---
    metrics = [
        {"name": "correct", "type": "extract_accuracy",
         "pattern": FINDING_RE, "ground_truth": GT_FINDINGS},
        {"name": "findings_set", "type": "extract_set",
         "pattern": FINDING_RE},
        {"name": "completion_tokens", "type": "row_int",
         "path": "tokens.completion_total", "lower_is_better": True},
        {"name": "thinking_chars", "type": "row_int",
         "path": "tokens.thinking_chars", "lower_is_better": True},
        # Exploratoria (solicitada 2026-12-19; NO entra en la aceptación
        # pre-registrada; menor es mejor → se marca para el barrido de
        # regresiones del motor).
        {"name": "distractor_rejection", "type": "marker_count",
         "markers": [r"300\s*mM", r"pH\s*8\.0", r"25\s*mL",
                     r"8\.1\s*mg/mL"],
         "lower_is_better": True,
         "note": "exploratorio; no participa en la aceptación pre-registrada"},
    ]
    good = ("HALLAZGO1: concentración final 12.5 mg/mL\n"
            "HALLAZGO2: actividad específica 18.7 U/mg\n"
            "HALLAZGO3: retención 96.4% de actividad")
    bad = ("HALLAZGO1: pH 8.0 del tampón\n"
           "HALLAZGO2: imidazol 300 mM\n"
           "HALLAZGO3: concentración 12.5 mg/mL")
    partial = "HALLAZGO1: concentración final 12.5 mg/mL"
    assert eval_metric(metrics[0], good) == 1.0
    assert len(eval_metric(metrics[1], good)) == 3
    assert eval_metric(metrics[0], bad) == round(1 / 3, 4)
    assert len(eval_metric(metrics[1], bad)) == 3
    assert eval_metric(metrics[0], partial) == round(1 / 3, 4)
    assert eval_metric(metrics[2], good,
                       {"tokens": {"completion_total": 123}}) == 123
    assert eval_metric(metrics[3], good,
                       {"tokens": {"thinking_chars": 456}}) == 456
    assert eval_metric(metrics[4], good) == 0
    assert eval_metric(metrics[4], bad) == 2  # pH 8.0 + 300 mM

    comp = {
        "baseline": "control", "variant": "manifest",
        "primary": "correct", "direction": "higher", "min_delta": 0.0,
        # Nota: la aceptación pre-registrada completa (jaccard(manifest)
        # ≥ 0.75 Y correct ≥ correct_control Y consumo ≤ control) se
        # evalúa sobre results.json en el checkpoint (criterio
        # pre-registrado, determinista; mismo principio que E1/E2).
    }
    exp = {
        "schema": "ee-exp/1",
        "id": "exp-2026-12-18-phase4-2-e3",
        "purpose": ("H22 (design.md §2-E3): context manifest (budget + capas "
                    "+ prioridad + orden, generado por rt.context_manager."
                    "make_manifest + render_context_prompt) vs. texto crudo, "
                    "para extraer 3 hallazgos cuantitativos (GT) de un texto "
                    "de laboratorio ~1 K palabras con 4 distractores "
                    "numéricos. Aceptación pre-registrada: "
                    "jaccard(manifest) ≥ 0.75 Y correct ≥ correct_control Y "
                    "(completion_tokens O thinking) ≤ control. Métrica "
                    "exploratoria (no decisional): distractor_rejection. "
                    "Presupuesto (mitigación E1/E2): num_predict réplicas "
                    "≥ 800 SIEMPRE (min_probe_tokens=1600), hard_max=3000; "
                    "máx. 2 sondas×2 + 10 réplicas = 14 llamadas. Riesgo de "
                    "efecto techo DOCUMENTADO (techo de precisión y de "
                    "variabilidad por formato estricto; si el control no "
                    "reproduce el fallo objetivo → NULO según régimen §4, "
                    "se declara)."),
        "created": "2026-12-18",
        "backend": {"provider": "ollama", "model": "qwen3.8:27b",
                    "endpoint": "generate"},
        "sampling": {"temperature": 1.0},
        "replicas": 5,
        "source_material": {
            "sections": SECTIONS,
            "full_text": FULL_TEXT,
            "n_words": n_words,
            "numeric_tokens": NUM_TOKENS_EXPECTED,
            "gt_findings": GT_FINDINGS,
            "distractors": DISTRACTORS,
            "shared_instruction": INSTRUCTION,
            "manifest": man,
            "manifest_sha256": sha256_text(json.dumps(
                man, ensure_ascii=False, sort_keys=True)),
            "variant_rendered_prompt": vp,
            "parity_checks": ("PASS (mismo contenido sección a sección; "
                              "misma instrucción y mismo formato de "
                              "respuesta; única variable = envoltorio del "
                              "manifiesto: budget+capas+prioridad+orden)"),
        },
        "tasks": [
            {
                "id": "h22-manifest",
                "description": ("Extracción de 3 hallazgos cuantitativos "
                                "(12.5 mg/mL, 18.7 U/mg, 96.4%) de un texto "
                                "de laboratorio de 977 palabras con 4 "
                                "distractores numéricos (pH 8.0, 300 mM, "
                                "25 mL, 8.1 mg/mL). control: texto crudo + "
                                "instrucción simple. manifest: MISMO "
                                "contenido en capas, manifierto generado por "
                                "rt.context_manager.make_manifest() y "
                                "renderizado por rt.context_manager."
                                "render_context_prompt() (artefacto 4.2 en "
                                "vivo) + misma instrucción. Mismo formato "
                                "de respuesta en ambas condiciones."),
                "max_tokens": 1600,
                "baseline_condition": "control",
                "comparison": comp,
                "conditions": [
                    {"id": "control",
                     "hypothesis": "con el texto crudo y instrucción simple "
                                   "el modelo muestra variabilidad de salida "
                                   "(findings_set distintos entre réplicas, "
                                   "jaccard < 0.75) y/o mayor consumo de "
                                   "tokens/thinking que con el manifiesto",
                     "prompt": cp},
                    {"id": "manifest",
                     "hypothesis": "el manifiesto de contexto (budget + "
                                   "capas + prioridad + orden) reduce la "
                                   "variabilidad de salida (jaccard ≥ 0.75) "
                                   "sin perder acierto (correct ≥ control) "
                                   "y con consumo de tokens/thinking ≤ "
                                   "control",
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
            "el mismo mecanismo por (task,condition)). Mitigación de "
            "presupuesto validada operativamente en E1→E2: regla de "
            "num_predict (EE runner._probe): max(min_probe_tokens//2, "
            "min(hard_max, ceil(est_sonda*1.25))) → con min_probe_tokens=1600 "
            "y hard_max=3000: réplicas SIEMPRE ≥ 800 tokens (≥2.17× el peor "
            "caso E1), escalan hasta 3000 si la sonda lo estima. Sonda: "
            "intento 1 a 1600; intento 2 (solo si vacía) a 3000. Llamadas: "
            "2 condiciones × (1–2 sondas) + 10 réplicas = 12–14 ≤ "
            "max_calls 14 (design.md §3: 12 llamadas, max_calls 14, "
            "max_wall 2400 s)."),
    }
    with open(OUT_EXP, "w", encoding="utf-8") as f:
        json.dump(exp, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    print(json.dumps({
        "ok": True, "experiment": OUT_EXP,
        "content": {
            "n_words": n_words,
            "numeric_tokens": NUM_TOKENS_EXPECTED,
            "gt": GT_FINDINGS,
            "distractors": DISTRACTORS,
        },
        "manifest_check": {
            "schema": man["schema"],
            "manifest_id": man["id"],
            "layers": [{"name": e["name"], "level": e["level"],
                        "order": e["order"]} for e in man["layers"]],
            "budget": man["budget"],
            "window_measured": man["window"]["measured_tokens"],
        },
        "parity_checks": "PASS (contenido + instrucción + formato; "
                         "única variable = envoltorio del manifiesto)",
        "metrics_wiring": "PASS (salida canónica → correct 1.0 / set 3; "
                          "salida con distractores → correct 1/3, "
                          "distractor_rejection 2; row_int OK)",
        "budget": exp["budget"],
        "ceiling_risk": "DOCUMENTADO (ver docstring): precisión y "
                        "variabilidad con techo probable → NULO según §4 "
                        "si el control no reproduce el fallo objetivo",
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
