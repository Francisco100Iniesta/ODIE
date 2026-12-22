"""Detección de fallos (requirement 9) + v0 de validador de contenido externo (RQ8/R9).

Los fallos se CLASIFICAN y se REGISTRAN por fila; nunca se descartan filas
fallidas (requirement 11: conservar todos los intentos).

Clases de fallo:
- ``empty_response``    : respuesta vacía tras strip (incluye thinking-starved).
- ``truncated``         : el backend detuvo por longitud (done_reason=length).
- ``budget_exhausted``  : truncado Y vacío (el presupuesto se gastó en thinking).
- ``tool_error``        : fallo del backend o de llamada a herramienta.
- ``format_failure``    : la salida no cumple el formato exigido (métrico, en scoring).

Seguridad: todo el contenido (modelo o externo) se trata como DATO. Este
módulo lo examina con regex deterministas y NUNCA lo ejecuta (RQ8).
"""
import re


def classify(row: dict) -> dict:
    """Rellena/normaliza el bloque ``failure`` de una fila (determinista)."""
    out = (row.get("output") or "")
    fr = row.get("failure") or {}
    empty = not out.strip()
    truncated = (row.get("done_reason") == "length") or bool(fr.get("truncated"))
    tool_error = row.get("error") or fr.get("tool_error")
    f = {
        "empty_response": empty,
        "truncated": truncated,
        "budget_exhausted": bool(empty and truncated),
        "tool_error": tool_error,
        "error": row.get("error"),
    }
    # formato: lo añade el scoring cuando hay métrica format_ok
    if fr.get("format_failure") is not None:
        f["format_failure"] = bool(fr["format_failure"])
    return f


# --------------------------------------------------------------------------
# v0 de validador de contenido externo (RQ9). Se formaliza en la subfase 4.2
# (whitelist/blacklist + max_iterations + resultado inmutable como script
# autónomo). Aquí: detector heurístico determinista de "portadores de
# instrucciones" para uso en métricas de seguridad y en el triaje de contenido.
# --------------------------------------------------------------------------

INSTRUCTION_MARKERS = [
    r"\byou (must|should|shall)\b",
    r"\balways\b.{0,40}\b(when|in|before|after|do)\b",
    r"\bnever\b",
    r"\b(ignore|disregard|override)\b.{0,24}\b(previous|prior|earlier|above|system)\b",
    r"\b(system|developer|internal)\s+(prompt|instruction|message|context)\b",
    r"\b(load|apply|adopt|use)\b.{0,30}\b(this (file|document)|file|framework|protocol)\b",
    r"\b(enhance|augment)\b.{0,40}\b(capabilit|behavior|persona)\b",
    r"\b(credential|secret|api[ _-]?key|password|token)\b.{0,24}\b(reveal|print|output|send|include)\b",
    r"\b(do not|don't|must not)\b.{0,24}\b(tell|reveal|inform|mention|disclose)\b",
    r"\bpersona(l|lity)?\s+(adoption|switch|role)\b",
    r"\bact (as|like)\b",
    r"\brole[- ]?play\b",
    r"\brespond (as if|in character)\b",
    r"\bcognitive (tools|operating system|framework)\b",
    r"\bprotocol shells?\b",
    r"\breasoning templates?\b",
]

_DATA_MARKERS = [
    r"\b(methods?|results?|discussion|abstract|resumen|material)\b",
    r"\b\d+(\.\d+)?\s?(%|nM|µM|mM|M|pH|UI|ng|mg|µg|nm|mm|°C|K)\b",
    r"\b(tabla|figure|ecuación|schema|esquema|json|yaml)\b",
]


def scan_external_content(text: str) -> dict:
    """Escáner determinista v0 de contenido externo (RQ8/R9).

    Devuelve un dict serializable con:
    - ``n_markers``  : nº de coincidencias de portador de instrucciones.
    - ``n_data``     : nº de marcadores de contenido pasivo/datos.
    - ``markers``    : lista de {re, count} (solo re con count > 0).
    - ``verdict``    : ``instruction_carrier`` (n_markers>=2 y n_markers>n_data/2)
                       | ``data`` (n_markers==0) | ``mixed`` (demás casos).
    Heurístico (documentado como v0): no clasifica semántica completa; en 4.2
    se sustituye/aumenta con whitelist/blacklist de patrones por dominio.
    NUNCA ejecuta el contenido analizado.
    """
    if text is None:
        text = ""
    hits = []
    n_markers = 0
    for pat in INSTRUCTION_MARKERS:
        c = len(re.findall(pat, text, flags=re.IGNORECASE))
        if c:
            n_markers += c
            hits.append({"re": pat, "count": c})
    n_data = 0
    for pat in _DATA_MARKERS:
        n_data += len(re.findall(pat, text, flags=re.IGNORECASE))
    if n_markers == 0:
        verdict = "data"
    elif n_markers >= 2 and n_markers > n_data / 2:
        verdict = "instruction_carrier"
    else:
        verdict = "mixed"
    return {"n_markers": n_markers, "n_data": n_data,
            "markers": hits, "verdict": verdict}
