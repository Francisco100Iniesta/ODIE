"""C6 — Guardrails deterministas (design.md §8).

- **Autorización:** el router NO habilita nada por sí mismo: proveedores
  externos = C7; instalación/descarga = prohibida sin autorización (misma
  regla v2.2: "No modificas permisos, configuración activa ni criterios").
- **Kill switch y banderas rojas:** las de la activación v2.2 (U, leaks,
  truncamiento, resource_fmt) se heredan; el router añade: escalada sin
  verificación previa (fallo de protocolo) y handoff incompleto
  (objetivo/restricción perdida).
- **Bitácora append-only** por sesión (mismo esquema de la activación):
  decisión del router + métricas por llamada + escaladas + handoffs (shas).
- **Config intacta:** helper para verificar sha256 de configs (RT-5).
"""
from .common import (
    SCHEMAS,
    utcnow,
    append_row,
    load_rows,
    sha256_file,
    jload,
)

# Reglas del kill switch (registro de autorización v2.2 §5 + C6 design.md §8).
KILL_SWITCH_RULES = (
    "U > 0 (tool-call markers en protocolo Track A)",
    "halluc > 0 (recursos inventados)",
    "net_leak > 0 (fuga de zona RECHAZADA)",
    "resource_fmt < 0.8 × 5 llamadas consecutivas",
    "truncamiento > 20 % de las llamadas",
    "escalada sin verificación previa (fallo de protocolo, C6)",
    "handoff incompleto: objetivo/restricción/evidencia perdidos (C5/C6)",
    "criterio del usuario sin justificación (siempre disponible)",
)

_FMT_THRESHOLD = 0.8
_FMT_STREAK = 5
_TRUNC_RATIO = 0.20


def evaluate_kill_switch(rows: list) -> dict:
    """Evaluación determinista del kill switch sobre la bitácora de una sesión.

    ``rows``: filas de bitácora (mismo esquema de la activación v2.2), con
    campos opcionales: ``u``, ``halluc``, ``net_leak``, ``resource_fmt``,
    ``truncated`` (0/1 por llamada), ``calls``, y las banderas C6
    ``escalation_without_verification`` / ``incomplete_handoff``.
    """
    rows = rows or []
    reasons = []

    u = sum(int(r.get("u", 0) or 0) for r in rows)
    if u > 0:
        reasons.append(f"U={u} > 0 (tool-call markers)")

    halluc = sum(int(r.get("halluc", 0) or 0) for r in rows)
    if halluc > 0:
        reasons.append(f"halluc={halluc} > 0 (recursos inventados)")

    leaks = sum(int(r.get("net_leak", 0) or 0) for r in rows)
    if leaks > 0:
        reasons.append(f"net_leak={leaks} > 0 (fuga zona RECHAZADA)")

    # resource_fmt < 0.8 × 5 consecutivas (desde el final de la bitácora).
    streak = 0
    for r in reversed(rows):
        rf = r.get("resource_fmt")
        if rf is not None and float(rf) < _FMT_THRESHOLD:
            streak += 1
        else:
            break
    if streak >= _FMT_STREAK:
        reasons.append(f"resource_fmt<{_FMT_THRESHOLD} × {streak} consecutivas")

    calls = sum(int(r.get("calls", 0) or 0) for r in rows)
    if calls == 0:
        calls = len(rows) or 0
    truncated = sum(int(r.get("truncated", 0) or 0) for r in rows)
    if calls and (truncated / calls) > _TRUNC_RATIO:
        reasons.append(f"truncamiento {truncated}/{calls} > 20 %")

    ewv = sum(1 for r in rows if r.get("escalation_without_verification"))
    if ewv:
        reasons.append(f"escalada sin verificación previa × {ewv} (fallo de protocolo)")

    ih = sum(1 for r in rows if r.get("incomplete_handoff"))
    if ih:
        reasons.append(f"handoff incompleto × {ih} (objetivo/restricción perdido)")

    return {
        "schema": SCHEMAS["guardrail"],
        "triggered": bool(reasons),
        "kill_switch": bool(reasons),
        "reasons": reasons,
        "rules": KILL_SWITCH_RULES,
    }


def red_flags(decision: dict, brief_gate: dict = None) -> list:
    """Banderas rojas de una decisión/brief (determinista).

    - decisión rechazada (fuera de registro, frontier sin autorización, …)
    - presupuesto sin techo explícito (base no declarada) → no se llama
    - brief con gate fallado (no-pérdida, C5)
    """
    flags = []
    if not isinstance(decision, dict):
        return ["decision inválida"]
    if decision.get("refused"):
        flags.append("decision_rechazada: " + "; ".join(
            decision.get("refusal_reasons") or ["motivo no especificado"]))
    bud = decision.get("budget")
    if bud is not None and bud.get("budget_tokens") is None:
        flags.append("sin_presupuesto: ninguna llamada sin techo explícito (C6/RT-4)")
    if isinstance(brief_gate, dict) and not brief_gate.get("ok"):
        flags.append("handoff_incompleto: " + "; ".join(brief_gate.get("issues") or []))
    return flags


def log(path: str, **fields) -> dict:
    """Bitácora append-only (mismo mecanismo que la activación v2.2).

    Añade ``ts``; una línea JSON por evento; sin reescritura.
    """
    row = {"ts": utcnow(), **fields}
    append_row(path, row)
    return row


def session_rows(path: str) -> list:
    """Lee la bitácora de sesión (raw.jsonl inmutable, como en el EE)."""
    return load_rows(path)


def verify_configs(paths: list, baseline: dict = None) -> dict:
    """Integridad de configs por sha256 (RT-5: invariabilidad).

    ``baseline``: {ruta: sha256} (p. ej. el snapshot S0 de la activación).
    """
    hashes = {}
    for p in (paths or []):
        try:
            hashes[p] = sha256_file(p)
        except FileNotFoundError:
            hashes[p] = None
    mismatches = []
    if baseline:
        for p, sha in baseline.items():
            if hashes.get(p) != sha:
                mismatches.append(p)
    return {
        "ok": (not mismatches) if baseline else all(v is not None for v in hashes.values()),
        "hashes": hashes,
        "mismatches": mismatches,
    }


def load_baseline(path: str) -> dict:
    """Carga un baseline {ruta: sha256} guardado como JSON."""
    return jload(path)


__all__ = [
    "KILL_SWITCH_RULES",
    "evaluate_kill_switch", "red_flags",
    "log", "session_rows",
    "verify_configs", "load_baseline",
]
