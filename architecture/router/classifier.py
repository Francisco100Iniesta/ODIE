"""C2 — ComplexityClassifier (design.md §4, req. 4).

**Reutiliza** ``rt.reasoning_budget.classify_complexity`` (flags
``multi_step``/``units``/``justify``; regla determinista simple/complex) y
añade la dimensión de **dominio** — DECLARADA por la tarea, no inferida por
heurística vaga (el clasificador es DADO, no un adivinador — coherente con
la zona-consciente de v2.2).

Salida: ``{level, flags, domain, recommended_level, reason, ...}`` — función
pura, serializable, testeable (mismo patrón que ``rt``).

Mapa de nivel (design.md §4; los umbrales los fija la VALIDACIÓN, no el
diseño — pre-registrado RT-1):
- ``general`` simple → L1 · complex → L2
- ``programacion`` simple → L1 · complex → L3 (sin verificador) / L2 (con
  verificador declarado: "empieza en L2 con escalado a L3 si el verificador
  falla", req. 6)
- ``estadistica`` simple → L2 · complex (multi_paso + unidades) → L3
- ``ciencia`` / ``bioinformatica`` simple → L2 · complex (multi-paso) → L3 ·
  con hipótesis de contraste o diseño experimental declarado → L4
- Con **verificador declarado** (tests, regex de salida): el nivel puede
  empezar en L2 con escalado a L3 si el verificador falla (piso L2).
"""
# Los dominios válidos se declaran aquí (single source para C2/C4):
DOMAINS = ("ciencia", "programacion", "estadistica", "bioinformatica", "general")

from .common import level_index  # noqa: E402
from .common import reasoning_budget as rb  # noqa: E402

# Mapa base (dominio, complejidad) → nivel (sin ajustes de verificador/hipótesis).
# ``programacion`` NO va aquí: design §4 lo clave en el VERIFICADOR (no en la
# complejidad): con casos de prueba declarados → L2+; sin verificador → L3.
_BASE_MAP = {
    ("general", "simple"): "L1",
    ("general", "complex"): "L2",
    ("estadistica", "simple"): "L2",
    ("estadistica", "complex"): "L3",
    ("ciencia", "simple"): "L2",
    ("ciencia", "complex"): "L3",
    ("bioinformatica", "simple"): "L2",
    ("bioinformatica", "complex"): "L3",
}


def classify(task: dict) -> dict:
    """Clasificación determinista de una tarea → nivel recomendado (L0–L4).

    ``task``: {description, multi_step?, units?, justify?, words?,
               domain?, verifier?, hypothesis?}
    - ``domain``: declarado por la tarea (si no, ``general`` — no se adivina).
    - ``verifier``: True si existe verificador determinista (tests/regex).
    - ``hypothesis``: True si hay hipótesis de contraste / diseño experimental.
    """
    task = task or {}
    c = rb.classify_complexity(task)

    domain = task.get("domain")
    if domain not in DOMAINS:
        domain = "general"
        domain_note = ("dominio no declarado/no reconocido → general "
                       "(C2: el dominio lo declara la tarea, no se infiere)")
    else:
        domain_note = None

    verifier = bool(task.get("verifier"))
    hypothesis = bool(task.get("hypothesis"))

    level, reason = _recommend(domain, c["level"], verifier, hypothesis)

    return {
        "level": c["level"],
        "flags": c["flags"],
        "words": c["words"],
        "complexity_reason": c["reason"],
        "domain": domain,
        "domain_note": domain_note,
        "verifier": verifier,
        "hypothesis": hypothesis,
        "recommended_level": level,
        "reason": f"{domain}/{c['level']} → {level}: {reason}",
    }


def _recommend(domain: str, clevel: str, verifier: bool, hypothesis: bool):
    """Mapa determinista + ajustes.

    - ``programacion``: se clave en el VERIFICADOR (design §4), no en la
      complejidad: con casos de prueba declarados → L2 (escalable a L3 si el
      verificador falla, req. 6); sin verificador → L3 (auto-verificación por
      razonamiento de mayor nivel).
    - Hipótesis de contraste / diseño experimental declarado → L4 (ciencia/bioinfo).
    - Verificador declarado en otros dominios → piso L2 (escalable a L3).
    """
    if domain == "programacion":
        if verifier:
            return ("L2",
                    "programacion con verificador declarado → L2 "
                    "(escalable a L3 si el verificador falla, req. 6)")
        return ("L3",
                "programacion sin verificador → L3 "
                "(sin verificador determinista: razonamiento de mayor nivel)")

    base = _BASE_MAP.get((domain, clevel), "L2")
    parts = [f"mapa base {domain}/{clevel} → {base}"]

    # Hipótesis de contraste / diseño experimental declarado → L4 (ciencia/bioinfo).
    if domain in ("ciencia", "bioinformatica") and clevel == "complex" and hypothesis:
        base = "L4"
        parts.append("hipótesis/diseño experimental declarado → L4")

    # Verificador declarado: el nivel puede empezar en L2 con escalado a L3
    # (design.md §4) → piso L2.
    if verifier and level_index(base) < level_index("L2"):
        base = "L2"
        parts.append("verificador declarado → piso L2 (escalado a L3 si falla)")

    return base, "; ".join(parts)


__all__ = ["DOMAINS", "classify"]
