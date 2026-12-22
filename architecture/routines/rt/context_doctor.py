"""Context Doctor (Fase 4.2) — R6: auditor de contexto determinista.

Principios:
- **Exacto vs. estimado** (requirement 8): todo lo derivado de caracteres
  es ESTIMADO (chars/CHARS_PER_TOKEN); solo lo que la fuente (backend)
  proporciona es EXACTO. Cada salida marca ``measured`` por campo.
- **Ventana nominal ≠ ventana servida** (hallazgo 4.1): el auditor exige la
  ventana MEDIDA (Ollama ``/api/ps`` → 131 072 en este entorno) y marca como
  hallazgo cualquier uso de la nominal.
- No ejecuta nada: produce dict + texto de diagnóstico (para el prompt o
  el informe). Determinista: misma entrada → misma salida.
"""
import re

from .common import CHARS_PER_TOKEN, SCHEMAS, estimate_tokens, measured

STATUS_OK = "ok"
STATUS_WARN = "warn"          # uso > umbral
STATUS_CRITICAL = "critical"  # uso > límite duro
UMBRAL_WARN = 0.8             # umbral de compresión (H23, CE T4)
LIMITE_DURO = 0.95            # por encima: riesgo de fallo por saturación


def audit_window(window_measured: int, window_nominal: int = None) -> dict:
    """Auditoría de ventana. Exacta por construcción (son números enteros)."""
    out = {"measured": window_measured, "nominal": window_nominal,
           "measured_kind": "exact"}
    if window_nominal and window_nominal != window_measured:
        out["finding"] = (
            f"ventana nominal ({window_nominal}) != servida ({window_measured}): "
            "usar SIEMPRE la medida; la nominal no garantiza tokens disponibles")
    return out


def measure_payload(payload: dict, chp: float = CHARS_PER_TOKEN) -> dict:
    """Mide un payload {etiqueta: texto} o [texto]. Estimado (documentado)."""
    if isinstance(payload, (list, tuple)):
        items = {"texto": " ".join(payload)}
    else:
        items = {k: (v.get("text") if isinstance(v, dict) else v)
                 for k, v in payload.items()}
    per = {}
    total_chars = 0
    for k, v in items.items():
        t = (v or "")
        total_chars += len(t)
        per[k] = {"chars": len(t), "words": len(t.split()),
                  "tokens_est": estimate_tokens(len(t), chp)}
    return {"per_item": per, "chars_total": total_chars,
            "tokens_est": estimate_tokens(total_chars, chp),
            "measured": "estimated", "chars_per_token": chp}


def diagnose(window_measured: int, usage_tokens: float,
             payload: dict = None, umbral_warn: float = UMBRAL_WARN,
             limite_duro: float = LIMITE_DURO) -> dict:
    """Diagnóstico determinista del estado del contexto.

    ``usage_tokens``: uso actual. Si proviene del backend → exacto; si el
    caller lo calculó por caracteres → pasar ``usage_source="estimated"``.
    Estados:
    - ``ok``      : uso ≤ umbral_warn × ventana
    - ``warn``    : umbral_warn < uso ≤ limite_duro → COMPRIMIR (H23)
    - ``critical``: uso > limite_duro → riesgo de saturación (H13)
    """
    ratio = round(usage_tokens / window_measured, 4) if window_measured else None
    if ratio is None:
        status = STATUS_CRITICAL
        reason = "ventana medida ausente"
    elif ratio > limite_duro:
        status = STATUS_CRITICAL
        reason = f"uso {ratio:.0%} > límite duro {limite_duro:.0%}"
    elif ratio > umbral_warn:
        status = STATUS_WARN
        reason = (f"uso {ratio:.0%} > umbral {umbral_warn:.0%} → "
                  "comprimir por capas (H23)")
    else:
        status = STATUS_OK
        reason = f"uso {ratio:.0%} ≤ umbral {umbral_warn:.0%}"
    headroom = (round(window_measured - usage_tokens, 1)
                if window_measured else None)
    out = {
        "schema": SCHEMAS["doctor"],
        "status": status,
        "window_measured": window_measured,
        "window_measured_kind": "exact",
        "usage_tokens": usage_tokens,
        "usage_ratio": ratio,
        "headroom_tokens": headroom,
        "headroom_kind": "exact" if headroom is not None else "n/a",
        "umbral_warn": umbral_warn, "limite_duro": limite_duro,
        "reason": reason,
        "actions": [] if status == STATUS_OK
        else (["comprimir_por_capas_h23"] if status == STATUS_WARN
              else ["comprimir_por_capas_h23", "descartar_history_suminarizable"]),
    }
    if payload is not None:
        m = measure_payload(payload)
        out["payload"] = dict(m, measured="estimated")
    return out


def report_text(diag: dict) -> str:
    """Render determinista del diagnóstico (para prompt o informe)."""
    lines = [
        "AUDITORIA DE CONTEXTO (determinista):",
        f"- ventana servida (exacta): {diag['window_measured']} tokens",
        f"- uso actual: {diag['usage_tokens']} tokens "
        f"({diag['usage_ratio'] if diag['usage_ratio'] is not None else 'n/d'})",
        f"- headroom: {diag['headroom_tokens']} tokens",
        f"- estado: {diag['status'].upper()} — {diag['reason']}",
    ]
    for a in diag["actions"]:
        lines.append(f"- acción requerida: {a}")
    p = diag.get("payload")
    if p:
        lines.append("- payload (ESTIMADO por caracteres):")
        for k, v in p["per_item"].items():
            lines.append(f"    {k}: {v['chars']} chars ≈ {v['tokens_est']} tokens")
    return "\n".join(lines)


def check_nominal_vs_measured(usage_assumed: float,
                              window_nominal: int,
                              window_measured: int) -> dict:
    """Hallazgo 4.1: trabajar con la ventana nominal sobrestima el headroom.

    Compara los ratios calculados contra cada ventana y marca la diferencia.
    Determinista. Útil para el informe de seguridad/limitaciones.
    """
    r_nom = round(usage_assumed / window_nominal, 4) if window_nominal else None
    r_med = round(usage_assumed / window_measured, 4) if window_measured else None
    return {"ratio_vs_nominal": r_nom, "ratio_vs_measured": r_med,
            "nominal_overstates_headroom": bool(
                r_nom is not None and r_med is not None
                and window_nominal > window_measured),
            "advice": "usar la ventana medida (EE /api/ps)"}
