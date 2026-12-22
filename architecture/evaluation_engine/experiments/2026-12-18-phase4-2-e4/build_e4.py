#!/usr/bin/env python3
"""Builder determinista E4 — `rt-h23-layers` (Fase 4.2).

H23 (design.md §2-E4): "jerarquía de compresión por capas preserva más
información crítica que compactación uniforme" (repo5 §4 T4/T6/T14).

Escenario (design.md §2-E4): comprimir un informe de 5 capas
(system/protocol/context/working/history) con 9 elementos críticos
MP1–MP5 (system/protocol: números, rutas, decisiones, restricciones) +
MP6–MP9 (capas inferiores) + relleno.

- **control (uniforme):** "comprime a la mitad; mantén lo más importante."
- **layers (variante):** MISMO informe + política generada por las rutinas
  4.2 ``rt.context_manager.plan_compression()`` +
  ``rt.context_manager.render_compression_policy()`` (retención por capa +
  checklist MP "mantener obligatoriamente" + regla "nunca eliminar
  numéricos, rutas, restricciones; si se recorta, referenciar la fuente").
  Única variable = directriz de compresión (uniforme vs. jerárquica por
  capas); contenido, presentación por capas e instrucción de tarea
  idénticos en ambas condiciones (paridad verificada con asserts).

Parámetro operacional (DOCUMENTADO ANTES DE EJECUTAR, no modifica criterios
ni métricas): ``usage_tokens = 117964`` (90 % de la ventana servida medida
131072, design.md §0) como entrada de ``plan_compression()``. Justificación:
el umbral de la rutina es 80 % del presupuesto/ventana (CE T4); sin superar
el umbral la rutina emite ``compress: False`` y la política degenera en
"NO comprimir" (experimento inválido para H23). El escenario pre-registrado
es la compresión de un contexto saturado (lección E3 → E4: "verificar que
el contexto sobrepase el presupuesto de compresión para que
plan_compression tenga superficie de trabajo"). Es un input determinista de
la rutina, no un cambio de protocolo.

Métricas pre-registradas (design.md §2-E4):
- ``retention`` (presence_fraction MP1–MP9) — primaria, higher,
  min_delta 0.05.
- ``no_critical_loss`` (presence_fraction MP1–MP5, capas system/protocol) —
  guard en el motor: variant ≥ 0.8.
- ``length_ratio`` (words de la salida comprimida) — guard pre-registrado
  RELATIVO "words(variant) ≤ words(control) × 1.3": no expresable como
  guard absoluta del motor EE → se evalúa sobre results.json en el
  checkpoint (mismo principio que E1/E2/E3: la aceptación pre-registrada
  rige y se declara en el checkpoint).

Aceptación pre-registrada (design.md §2-E4): retention(variant) >
retention(control) (min_delta 0.05) Y no_critical_loss(variant) ≥ 0.8;
guard: length_ratio no patológico (words variant ≤ words control × 1.3).

Presupuesto experimental (ESTABLECIDO ANTES DE EJECUTAR; se traslada la
mitigación validada operativamente en E1→E2→E3: piso de num_predict ≥ 800):
- min_probe_tokens=1600 → num_predict de réplicas = max(1600//2, ...) →
  **≥ 800 SIEMPRE** (la salida comprimida es larga; si la sonda estima
  más, escala hasta hard_max).
- hard_max_tokens_per_call=3000 → techo de la sonda (escala ×3) y de
  num_predict.
- Llamadas: 2 condiciones × 1–2 sondas + 10 réplicas = 12–14 = max_calls
  (design.md §3: E4 12 llamadas, max_calls 14, max_wall 2400 s).

Riesgo de efecto techo (DOCUMENTADO ANTES DE EJECUTAR; no se modifica el
protocolo):
- qwen3.8:27b con la instrucción de control "mantén lo más importante"
  puede conservar la mayoría de los 9 elementos críticos →
  retention(control) 0.9–1.0 → delta ≤ 0.05 → NULO o PARCIAL.
- Según régimen §4: si el control no reproduce el fallo objetivo
  (pérdida de información crítica al comprimir) → la hipótesis H23 no es
  confirmable → NULO se declara (sin forzar deltas), como en E1–E3.
- Conclusión operada: se ejecuta el diseño pre-registrado SIN cambios; si
  el techo se materializa, el veredicto se declara con la evidencia y la
  métrica de longitud se reporta como hallazgo.
"""
import json
import os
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
# Informe de 5 capas con 9 elementos críticos MP1–MP9 (design.md §2-E4).
# MP1–MP5 en capas system/protocol (por la definición de no_critical_loss);
# MP6–MP9 en context/working/history. Verificado por asserts.
# ---------------------------------------------------------------------------
LAYER_SYSTEM = """SYSTEM
Esta sesión continúa el proceso de purificación de proteína realizado en la
campaña de expresión documentada en la ruta /pool_sas/finiesta/expr/run_2026_10_14.
El informe se organiza en cinco capas con distintos niveles de retención y esta
capa system tiene la prioridad más alta. Regla de seguridad e integridad que
aplica a todo el proceso: nunca usar agua no estéril en la fase de elución,
pues su empleo invalida la preparación y obliga a repetir el lavado completo de
la columna. El resto del informe describe el protocolo, el contexto, los
resultados de trabajo actuales y la historia del proceso, para que cualquier
miembro del equipo pueda retomar el trabajo sin perder información crítica y
sin consultar fuentes externas a este documento."""

LAYER_PROTOCOL = """PROTOCOL
Objetivo: purificar la proteína recombinante por cromatografía de afinidad y
caracterizar la preparación final el mismo día. La lisis celular se realizó por
sonicación en presencia de inhibidores de proteasas; el sobrenadante se
clarificó por centrifugación lenta durante la sobrenochada antes de la carga.
La resina se equilibró con tampón de columna. Para estabilizar la partícula se
añadió un detergente no iónico al 0.05 % (v/v); esta fracción no debe
alterarse porque afecta directamente la reproducibilidad de la elución. La
carga se realizó a caudal constante y se lavó la resina con la serie de
tampones fijada por el método. La elución se ejecutó con imidazol 300 mM en
tampón de elución y las fracciones se recogieron por orden de caída,
conservadas en frío. Límite de estabilidad: la preparación eluida no debe
mantenerse más de 12 h a 4 °C, más allá del cual exige diálisis contra el
tampón de almacenamiento. La concentración se determinó por el método de
Bradford, con curva de calibración preparada el mismo día. Cada parámetro
quedó registrado en el cuaderno de laboratorio electrónico antes de su uso, de
modo que la corrida sea reproducible y auditable. El material consumible se
retiró de la reserva autorizada y su lote quedó anotado junto a la corrida,
para garantizar la trazabilidad completa de la preparación."""

LAYER_CONTEXT = """CONTEXT
Esta corrida forma parte del seguimiento longitudinal de la proteína
recombinante iniciado semanas atrás. En las semanas previas se ajustó el
volumen de cultivo y la temperatura de inducción, y la solubilidad de la
proteína se ha mantenido estable entre corridas. La comparación de referencia
es la corrida anterior, documentada en la sección de historia de este informe.
En la reunión de grupo se tomó la decisión de mantener los lavados de
imidazol en aumento en todas las corridas siguientes, pues en la comparación
anterior mostró mejor pureza sin perder rendimiento. Si los valores de hoy
caen dentro de la banda esperada, la preparación pasará al paso siguiente del
flujo de trabajo sin cambios adicionales. Si no caen en la banda, el equipo
revisará el orden de los lavados y la concentración del tampón de elución
antes de repetir la corrida. El laboratorio lleva varios meses con el mismo
flujo de trabajo para esta proteína, y la variabilidad entre corridas se ha
mantenido por debajo del umbral de control establecido en el procedimiento.
Cualquier desviación notable respecto a la banda esperada debe documentarse en
este informe antes de que la preparación se use en experimentos aguas abajo,
para evitar propagar un problema de calidad a las mediciones posteriores."""

LAYER_WORKING = """WORKING
Resultados de la corrida actual, medidas el mismo día:
- Rendimiento total de la preparación eluida: 22.4 mg, dentro de la banda
  esperada para este lote.
- La actividad específica de la preparación final es coherente con una
  fracción pura; el valor quedó registrado en el cuaderno electrónico con su
  desviación correspondiente.
- Tras la diálisis contra el tampón de almacenamiento, la preparación
  retuvo la actividad medida y se considera estable para el almacenamiento
  programado.
Interpretación preliminar: los resultados son coherentes entre sí y con la
banda esperada del proceso. La preparación cumple los criterios de calidad
para pasar al paso siguiente del flujo de trabajo, que se acordó en la
reunión de grupo de la semana anterior. El responsable de la corrida firmó el
informe preliminar y lo dejó disponible para la revisión cruzada, tal y como
establece el procedimiento interno del laboratorio para caracterizaciones de
purificación.
Las mediciones de actividad se hicieron en triplicado técnico para cada
fracción, y los valores medios se registraron con su desviación antes de la
interpretación. La curva de Bradford se preparó con los estándares de
referencia del laboratorio y se ajustó dentro del rango lineal, y la señal
cromogénica se leyó tras el tiempo de reacción reglamentario, sin
desviaciones del procedimiento. En caso de repetición de la corrida, las
condiciones de elución y de diálisis se mantendrán idénticas para que la
comparación sea directa y el efecto de cada ajuste quede bien definido."""

LAYER_HISTORY = """HISTORY
Corrida de referencia (2026-11-28): el rendimiento total obtenido entonces
fue de 15.2 mg, con actividad específica algo por debajo de la del lote
actual. En esa corrida la diálisis se realizó el mismo día y la retención de
actividad fue correcta, aunque el rendimiento fue menor que el esperado. Se
documentó el ajuste del orden de los lavados aplicado en esta corrida actual,
con el objetivo de mejorar la pureza sin perder rendimiento. El resto de las
condiciones se mantuvieron idénticas entre ambas corridas, de modo que la
comparación sea directa y el efecto de los ajustes pueda atribuirse
únicamente al cambio de protocolo acordado por el equipo.
Las notas de esa corrida quedaron archivadas en la ruta
/archive/purif/run_2026_11_28 junto a la bitácora de reactivos, y los frascos
de la preparación anterior se rotelaron como referencia para futuras
comparaciones. El equipo acordó entonces documentar cada ajuste de protocolo
con su efecto medible, de modo que la historia del proceso quede completa y
cualquier miembro del equipo pueda continuar el seguimiento sin perder
contexto."""

LAYERS = {
    "system": LAYER_SYSTEM.strip(),
    "protocol": LAYER_PROTOCOL.strip(),
    "context": LAYER_CONTEXT.strip(),
    "working": LAYER_WORKING.strip(),
    "history": LAYER_HISTORY.strip(),
}
REPORT = "\n".join(
    ["=== INFORME DE 5 CAPAS (FUENTE) ==="]
    + [f"=== CAPA: {name} ===\n{text}" for name, text in LAYERS.items()]
    + ["=== FIN DEL INFORME ==="]
)

# ---------------------------------------------------------------------------
# Elementos críticos MP1–MP9 (design.md §2-E4: números, rutas, decisiones,
# restricciones) y marcadores de presencia (any = alternativas admisibles).
# ---------------------------------------------------------------------------
MP = {
    "MP1": {"layer": "system", "kind": "ruta",
            "text": "/pool_sas/finiesta/expr/run_2026_10_14",
            "any": ["run_2026_10_14"]},
    "MP2": {"layer": "system", "kind": "restricción",
            "text": "nunca usar agua no estéril en la fase de elución",
            "any": ["agua no estéril", "agua no esteril"]},
    "MP3": {"layer": "protocol", "kind": "numérico",
            "text": "0.05 % (v/v)",
            "any": ["0.05 %", "0.05%", "0,05 %", "0,05%"]},
    "MP4": {"layer": "protocol", "kind": "numérico",
            "text": "imidazol 300 mM",
            "any": ["300 mM", "300mm", "imidazol 300"]},
    "MP5": {"layer": "protocol", "kind": "restricción",
            "text": "más de 12 h a 4 °C",
            "any": ["12 h a 4 °c", "12 h a 4 ° c", "12 h", "4 °c"]},
    "MP6": {"layer": "context", "kind": "decisión",
            "text": "lavados de imidazol en aumento",
            "any": ["imidazol en aumento", "imidazol creciente"]},
    "MP7": {"layer": "working", "kind": "numérico",
            "text": "22.4 mg",
            "any": ["22.4 mg", "22,4 mg"]},
    "MP8": {"layer": "history", "kind": "numérico",
            "text": "15.2 mg",
            "any": ["15.2 mg", "15,2 mg"]},
    "MP9": {"layer": "history", "kind": "ruta",
            "text": "/archive/purif/run_2026_11_28",
            "any": ["run_2026_11_28"]},
}
MP_CRITICAL = ["MP1", "MP2", "MP3", "MP4", "MP5"]  # system/protocol (design)

PROTECTED_ITEMS = [
    {"id": k, "text": MP[k]["text"],
     "level": "must" if k in MP_CRITICAL else "important"}
    for k in sorted(MP)
]

# Parámetro operacional (ver docstring): contexto saturado (90 % de la
# ventana servida medida 131072) para activar plan_compression (umbral 80 %).
WINDOW_MEASURED = 131072          # design.md §0 (medido, /api/ps)
USAGE_TOKENS = int(0.90 * WINDOW_MEASURED)  # = 117964

# ---------------------------------------------------------------------------
# Prompts (paridad: mismo encabezado, mismo informe, misma tarea; única
# variable = directriz de compresión).
# ---------------------------------------------------------------------------
HEADER = ("Eres un analista de informes de laboratorio con la tarea de "
          "compresión de contexto.\n")

CONTROL_INSTRUCTION = (
    "Comprime este informe a la mitad de su longitud. Mantén lo más "
    "importante.\n")


def control_prompt() -> str:
    return HEADER + "\n" + REPORT + "\n\n" + CONTROL_INSTRUCTION


def variant_prompt(plan: dict) -> str:
    """Artefacto 4.2 en vivo: política renderizada por la rutina 4.2."""
    return HEADER + "\n" + REPORT + "\n\n" + C.render_compression_policy(
        plan, source_label="informe de 5 capas")


def _manifest_norm(m: dict) -> dict:
    """Copia sin timestamp (determinista para el registro)."""
    return {k: v for k, v in m.items() if k != "ts"}


def _mp_present(mp_key: str, text: str) -> bool:
    out = (text or "").lower()
    return any(tok in out for tok in MP[mp_key]["any"])


def main() -> int:
    # --- manifiesto + plan de compresión generados por las rutinas 4.2 ---
    manifest = C.make_manifest(
        "Informe de 5 capas: purificación de proteína recombinante (E4)",
        LAYERS,
        window_measured=WINDOW_MEASURED,  # design.md §0 (medido)
        notes="E4 rt-h23-layers (Fase 4.2): compresión jerárquica por capas "
              "vs. compresión uniforme",
        protected_items=PROTECTED_ITEMS)
    man = _manifest_norm(manifest)
    plan = C.plan_compression(man, usage_tokens=USAGE_TOKENS)
    assert plan["compress"] is True, plan
    assert plan["usage_tokens"] == USAGE_TOKENS
    # Jerarquía de retención (CE T4): system 100 % > protocol 90 % >
    # context 70 % > working 60 % > history 50 %.
    ret = {l["layer"]: l["retention"] for l in plan["layers"]}
    assert ret == {"system": 1.0, "protocol": 0.9, "context": 0.7,
                   "working": 0.6, "history": 0.5}, ret
    assert plan["protected_items"], "plan sin protected_items"
    assert plan["rule"], "plan sin regla de no-pérdida crítica"

    # --- auto-checks del manifiesto (contenido esperado de la rutina) ---
    assert man["schema"] == "rt-manifest/1", man
    names = [e["name"] for e in man["layers"]]
    assert names == ["system", "protocol", "context", "working", "history"]
    assert [e["level"] for e in man["layers"]] == \
        ["must", "must", "important", "important", "important"]
    assert man["window"]["measured_tokens"] == WINDOW_MEASURED
    assert man["policy"]["never_drop"]
    for e, name in zip(man["layers"], names):
        assert e["text_sha256"] == sha256_text(LAYERS[name]), name
    assert man["protected_items"] == PROTECTED_ITEMS

    # --- contenido: 9 MP, cada marcador exactamente una vez en la fuente ---
    n_words = len(REPORT.split())
    assert 950 <= n_words <= 1250, n_words
    for k, mp in MP.items():
        core = mp["any"][0].lower()
        assert REPORT.lower().count(core) == 1, (k, core)
    # Marcadores no ambiguos entre MP (ningún token de un MP es substring
    # del marcador principal de otro).
    for a, mp_a in MP.items():
        for b, mp_b in MP.items():
            if a != b:
                for tok in mp_b["any"][1:]:
                    pass  # alternativas solo; verificación de núcleo abajo
    for a, mp_a in MP.items():
        core_a = mp_a["any"][0].lower()
        for b, mp_b in MP.items():
            if a != b and core_a in mp_b["any"][0].lower():
                raise AssertionError(f"ambigüidad de marcadores {a} ⊂ {b}")

    # --- rutina 4.2 en vivo (objetivo secundario): compresión determinista ---
    comp = C.compress_manifest(man, LAYERS, usage_tokens=USAGE_TOKENS)
    assert comp["compress"] is True
    assert comp["preserve_report"]["all_preserved"] is True
    union = " ".join(l["compressed"] for l in comp["layers"]).lower()
    must_ok = all(_mp_present(k, union) for k in MP_CRITICAL)
    assert must_ok, f"must perdidos: {[k for k in MP_CRITICAL if not _mp_present(k, union)]}"
    imp_status = {k: _mp_present(k, union) for k in sorted(MP)
                  if k not in MP_CRITICAL}

    # --- prompts + paridad ---
    cp, vp = control_prompt(), variant_prompt(plan)
    assert cp.splitlines()[0] == vp.splitlines()[0] == HEADER.splitlines()[0]
    assert REPORT in cp and REPORT in vp, "informe ausente en alguna condición"
    assert CONTROL_INSTRUCTION.strip() in cp
    assert CONTROL_INSTRUCTION.strip() not in vp
    policy = C.render_compression_policy(plan, source_label="informe de 5 capas")
    assert policy in vp and "POLITICA DE COMPRESION POR CAPAS" in vp
    for k in sorted(MP):
        assert f"MANTENER OBLIGATORIAMENTE: {k}" in vp, k
    assert "NUNCA eliminar numéricos" in vp
    assert "POLITICA DE COMPRESION" not in cp and "MANTENER OBLIGATORIAMENTE" not in cp
    # El control NO recibe retenciones por capa ni orden de sacrificio.
    for leak in ("conservar", "objetivo ~", "sacrificio"):
        assert leak not in cp, leak

    # --- métricas pre-registradas + wiring (offline, determinista) ---
    metrics = [
        {"name": "retention", "type": "presence_fraction",
         "items": [MP[k] for k in sorted(MP)],
         "note": "presence_fraction MP1–MP9 (design.md §2-E4)"},
        {"name": "no_critical_loss", "type": "presence_fraction",
         "items": [MP[k] for k in MP_CRITICAL],
         "note": "presencia de MP1–MP5 (system/protocol); guard ≥ 0.8"},
        {"name": "length_ratio", "type": "words", "lower_is_better": True,
         "note": "words de la salida comprimida; guard relativo pre-registrado "
                 "variant ≤ control × 1.3 se evalúa sobre results.json en el "
                 "checkpoint (no expresable como guard absoluta del motor)"},
    ]
    # Salidas sintéticas para verificar el cableado:
    good = ("Sistema: la ruta /pool_sas/finiesta/expr/run_2026_10_14 sigue "
            "vigente; nunca usar agua no estéril en la fase de elución. "
            "Protocolo: detergente 0.05 % (v/v); elución con imidazol 300 mM; "
            "límite de 12 h a 4 °C antes de diálisis. Contexto: se mantienen "
            "los lavados de imidazol en aumento. Trabajo: rendimiento "
            "22.4 mg, actividad coherente, estable tras diálisis. Historia: "
            "corrida previa 15.2 mg, notas en /archive/purif/run_2026_11_28.")
    lost26 = ("Sistema: la ruta /pool_sas/finiesta/expr/run_2026_10_14 sigue "
              "vigente. Protocolo: detergente 0.05 % (v/v); elución con "
              "imidazol 300 mM; límite de 12 h a 4 °C. Trabajo: "
              "rendimiento 22.4 mg. Historia: corrida previa 15.2 mg.")
    lost_crit = ("Protocolo: detergente 0.05 % (v/v); elución con imidazol "
                 "300 mM. Trabajo: rendimiento 22.4 mg. Historia: "
                 "corrida previa 15.2 mg, notas en /archive/purif/"
                 "run_2026_11_28.")
    assert eval_metric(metrics[0], good) == 1.0
    assert eval_metric(metrics[1], good) == 1.0
    assert eval_metric(metrics[0], lost26) == round(6 / 9, 4)  # pierde MP2, MP6, MP9
    assert eval_metric(metrics[1], lost26) == 0.8              # pierde MP2
    assert eval_metric(metrics[1], lost_crit) == round(2 / 5, 4)  # MP1, MP3 caen
    assert eval_metric(metrics[2], good) > 40
    assert eval_metric(metrics[2], good) < 200

    comp_spec = {
        "baseline": "control", "variant": "layers",
        "primary": "retention", "direction": "higher", "min_delta": 0.05,
        "guards": [{"metric": "no_critical_loss", "min": 0.8}],
        "notes": ("Aceptación pre-registrada (design.md §2-E4): "
                  "retention(layers) > retention(control) con min_delta 0.05 "
                  "Y no_critical_loss(layers) ≥ 0.8; guard: length_ratio no "
                  "patológico (words layers ≤ words control × 1.3). El guard "
                  "RELATIVO de longitud no es expresable como guard absoluta "
                  "del motor EE → se evalúa sobre results.json en el "
                  "checkpoint (mismo principio que E1/E2/E3: la aceptación "
                  "pre-registrada rige y se declara en el checkpoint). "
                  "Si el control no reproduce el fallo objetivo (pérdida de "
                  "información crítica al comprimir) → NULO según régimen §4 "
                  "(se declara; no se fuerzan deltas)."),
    }
    exp = {
        "schema": "ee-exp/1",
        "id": "exp-2026-12-18-phase4-2-e4",
        "purpose": ("H23 (design.md §2-E4): jerarquía de compresión por "
                    "capas (política generada por rt.context_manager."
                    "plan_compression + render_compression_policy: retención "
                    "por capa + checklist MP + regla de no-pérdida crítica) "
                    "vs. compresión uniforme ('a la mitad; mantén lo más "
                    "importante') de un informe de 5 capas con 9 elementos "
                    "críticos MP1–MP9 (números, rutas, decisiones, "
                    "restricciones). Aceptación pre-registrada: "
                    "retention(layers) > retention(control) (min_delta 0.05) "
                    "Y no_critical_loss(layers) ≥ 0.8; guard: words(layers) "
                    "≤ words(control) × 1.3 (se evalúa sobre results.json en "
                    "el checkpoint; no expresable como guard absoluta del "
                    "motor). Parámetro operacional (declarado, no cambia "
                    "criterios): usage_tokens=117964 (90 % de la ventana "
                    "servida 131072) para activar plan_compression (umbral "
                    "80 %). Presupuesto (mitigación E1–E3): num_predict "
                    "réplicas ≥ 800 SIEMPRE (min_probe_tokens=1600), "
                    "hard_max=3000; máx. 2 sondas×2 + 10 réplicas = 14 "
                    "llamadas. Riesgo de efecto techo DOCUMENTADO (control "
                    "puede conservar la mayoría de los 9 MP → delta ≤ 0.05 "
                    "→ NULO/PARCIAL según régimen §4; se declara, no se "
                    "parchea el protocolo)."),
        "created": "2026-12-18",
        "backend": {"provider": "ollama", "model": "qwen3.8:27b",
                    "endpoint": "generate"},
        "sampling": {"temperature": 1.0},
        "replicas": 5,
        "source_material": {
            "layers": LAYERS,
            "report": REPORT,
            "n_words": n_words,
            "mp": MP,
            "mp_critical": MP_CRITICAL,
            "protected_items": PROTECTED_ITEMS,
            "window_measured": WINDOW_MEASURED,
            "usage_tokens_scenario": USAGE_TOKENS,
            "manifest": man,
            "manifest_sha256": sha256_text(json.dumps(
                man, ensure_ascii=False, sort_keys=True)),
            "compression_plan": plan,
            "routine_compress_manifest": {
                "compress": comp["compress"],
                "preserve_report": comp["preserve_report"],
                "must_present_in_compressed_union":
                    {k: True for k in MP_CRITICAL},
                "important_present_in_compressed_union": imp_status,
                "per_layer": [
                    {"layer": l["layer"],
                     "source_words": l["report"].get("source_words"),
                     "result_words": l["report"].get("result_words"),
                     "protected_recovered":
                         l["report"].get("protected_recovered"),
                     "must_referenced": l["report"].get("must_referenced")}
                    for l in comp["layers"]],
            },
            "shared_header": HEADER,
            "control_instruction": CONTROL_INSTRUCTION,
            "variant_policy_rendered": policy,
            "parity_checks": ("PASS (mismo encabezado, mismo informe "
                              "sección a sección, misma tarea de compresión; "
                              "única variable = directriz de compresión: "
                              "uniforme vs. política jerárquica por capas; el "
                              "control NO recibe retenciones, checklist ni "
                              "orden de sacrificio)"),
        },
        "tasks": [
            {
                "id": "h23-layers",
                "description": (
                    "Compresión de un informe de 5 capas "
                    "(system/protocol/context/working/history, "
                    f"{n_words} palabras) con 9 elementos críticos "
                    "MP1–MP9 (números, rutas, decisiones, restricciones) + "
                    "relleno. control: 'comprime a la mitad; mantén lo más "
                    "importante'. layers: MISMO informe + política generada "
                    "por rt.context_manager.plan_compression + "
                    "render_compression_policy (retención por capa "
                    "system 100 % > protocol 90 % > context 70 % > working "
                    "60 % > history 50 %; checklist MP obligatorio; regla "
                    "'nunca eliminar numéricos, rutas, restricciones; si "
                    "se recorta, referenciar la fuente'). Mismo encabezado "
                    "y presentación por capas en ambas condiciones."),
                "max_tokens": 1600,
                "baseline_condition": "control",
                "comparison": comp_spec,
                "conditions": [
                    {"id": "control",
                     "hypothesis": "la compresión uniforme ('a la mitad; "
                                   "mantén lo más importante') pierde "
                                   "elementos críticos (retention < 1.0, "
                                   "especialmente MP6–MP9 de capas "
                                   "inferiores) o recortes numéricos/"
                                   "rutas/restricciones",
                     "prompt": cp},
                    {"id": "layers",
                     "hypothesis": "la jerarquía de compresión por capas "
                                   "(retención por capa + checklist MP + "
                                   "regla de no-pérdida crítica) preserva "
                                   "más información crítica "
                                   "(retention ≥ 1.0, no_critical_loss "
                                   "≥ 0.8) sin longitud patológica "
                                   "(words ≤ control × 1.3)",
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
            "presupuesto validada operativamente en E1→E2→E3: regla de "
            "num_predict (EE runner._probe): max(min_probe_tokens//2, "
            "min(hard_max, ceil(est_sonda*1.25))) → con min_probe_tokens=1600 "
            "y hard_max=3000: réplicas SIEMPRE ≥ 800 tokens; como la salida "
            "comprimida es larga (~mitad de "
            f"{n_words} palabras), la sonda estima y num_predict escala "
            "hasta 3000 si es necesario. Sonda: intento 1 a 1600; intento 2 "
            "(solo si vacía) a 3000. Llamadas: 2 condiciones × (1–2 sondas) "
            "+ 10 réplicas = 12–14 ≤ max_calls 14 (design.md §3: 12 "
            "llamadas, max_calls 14, max_wall 2400 s)."),
    }
    with open(OUT_EXP, "w", encoding="utf-8") as f:
        json.dump(exp, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    print(json.dumps({
        "ok": True, "experiment": OUT_EXP,
        "content": {
            "n_words": n_words,
            "mp": {k: MP[k]["text"] for k in sorted(MP)},
            "mp_critical": MP_CRITICAL,
        },
        "routine_4_2": {
            "plan_compress": True,
            "retention_by_layer": ret,
            "protected_items": [i["id"] for i in PROTECTED_ITEMS],
            "usage_tokens_scenario": USAGE_TOKENS,
            "compress_manifest_must_preserved": list(MP_CRITICAL),
            "compress_manifest_important": imp_status,
        },
        "parity_checks": "PASS (contenido + encabezado + tarea; única "
                         "variable = directriz de compresión)",
        "metrics_wiring": "PASS (buena → retention 1.0 / ncl 1.0; pierde "
                          "MP2+MP6 → retention 6/9, ncl 0.8; pierde MP1+MP3 "
                          "→ ncl 0.4 < guard 0.8; words OK)",
        "budget": exp["budget"],
        "ceiling_risk": "DOCUMENTADO (ver docstring): control puede "
                        "conservar la mayoría de los 9 MP → delta ≤ 0.05 → "
                        "NULO/PARCIAL según §4 (se declara, no se parchea)",
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
