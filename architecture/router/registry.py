"""C1 — CapabilityRegistry (design.md §3, req. 3).

Fuente: ``benchmarks/2026-12-21-phase4-5/registry_v0.1.json`` (medido
2026-12-21; solo datos medidos o citados a evidencia local real — NUNCA
catálogo).

Reglas del registro (design.md §3):
- ``context_window_effective`` ≠ nominal: el presupuesto de contexto del
  router usa SOLO la ventana demostrada (H8 pendiente → ``effective: null``
  → sin presupuesto de contexto absoluto, se marca como flag).
- Un modelo es ``available`` solo con ``status`` verificado (hoy: sesión
  con ``/api/ps`` + ``/api/show``; registrado en ``evidence``).
- **Append-only por versión**: una entrada nueva es una NUEVA versión
  (``registry_v0.2.json``…); nunca se reescribe una versión existente.
- Solo lectura por defecto: el router NO modifica el registro.
"""
import os
import re

_HERE = os.path.dirname(os.path.abspath(__file__))
_ARCH = os.path.dirname(_HERE)
DEFAULT_REGISTRY = os.path.join(
    _ARCH, "benchmarks", "2026-12-21-phase4-5", "registry_v0.1.json")

from .common import (  # noqa: E402
    jload, jdump, sha256_file, TamperError,
)

SCHEMA = "capreg/0.1"
_STATUSES = ("available", "blocked", "frontier")


def load(path: str = None) -> dict:
    """Carga y valida el registro (solo lectura).

    ``path``: opcional (por defecto el v0.1 de la Fase 4.5).
    """
    p = path or DEFAULT_REGISTRY
    reg = jload(p)
    issues = validate(reg)
    if issues:
        raise ValueError("registry inválido: " + "; ".join(issues))
    return reg


def validate(reg: dict) -> list:
    """Validación determinista del schema capreg/0.1 (lista de issues)."""
    issues = []
    if not isinstance(reg, dict):
        return ["registry no es un objeto JSON"]
    if reg.get("schema") != SCHEMA:
        issues.append(f"schema != {SCHEMA}")
    models = reg.get("models")
    if not isinstance(models, list) or not models:
        issues.append("models vacío o no es lista")
    for m in (models or []):
        if not isinstance(m, dict) or not m.get("id"):
            issues.append("modelo sin id")
            continue
        if m.get("status") not in _STATUSES:
            issues.append(f"status inválido en {m.get('id')}: {m.get('status')!r}")
    if reg.get("frontier", {}).get("enabled") is True and not reg.get("frontier", {}).get("authorizations"):
        issues.append("frontier.enabled=true sin autorizations (C7)")
    return issues


def available_models(reg: dict) -> list:
    """Modelos con ``status == available`` (DADO del registro, no suposición)."""
    return [m for m in reg.get("models", []) if m.get("status") == "available"]


def get_model(reg: dict, model_id: str) -> dict:
    """Modelo por id (KeyError si no está)."""
    for m in reg.get("models", []):
        if m.get("id") == model_id:
            return m
    raise KeyError(model_id)


def fits_machine(reg: dict, model: dict) -> dict:
    """Comprobación de recursos contra la envolvente medida (design.md §6, req. 4).

    Determinista y conservadora: sin datos medidos → ``ok: false``
    (no se asume disponibilidad).
    """
    mach = reg.get("machine", {}) or {}
    vram_avail = (mach.get("gpu", {}) or {}).get("vram_gb")
    size_gb = model.get("size_gb")
    if vram_avail is None or size_gb is None:
        return {"ok": False,
                "reason": "VRAM/size no medidos: sin datos no se asume disponibilidad"}
    ok = float(size_gb) <= float(vram_avail)
    return {"ok": bool(ok),
            "reason": (f"size {size_gb} GB {'≤' if ok else '>'} VRAM {vram_avail} GB"
                       f" (medido {mach.get('measured', 'n/d')})")}


def context_budget(reg: dict, model_id: str) -> dict:
    """Presupuesto de contexto: SOLO la ventana demostrada (H8) — nunca el nominal.

    ``effective: null`` (H8 pendiente) → ``usable_budget: None``: el router
    no fija techo absoluto de contexto hasta que el probe lo demuestre.
    """
    m = get_model(reg, model_id)
    ctx = m.get("context", {}) or {}
    eff = ctx.get("effective")
    return {
        "effective": eff,
        "nominal": ctx.get("nominal"),
        "usable_budget": eff if eff is not None else None,
        "rule": "ventana demostrada (H8); el nominal NO se usa como presupuesto "
                "(design.md §3/§13)",
    }


def next_version_path(path: str = None) -> str:
    """Ruta de la siguiente versión (append-only por versión, design.md §3)."""
    p = path or DEFAULT_REGISTRY
    d = os.path.dirname(p) or "."
    base = os.path.basename(p)
    m = re.match(r"registry_v(\d+)\.(\d+)\.json$", base)
    if not m:
        raise ValueError(f"nombre de versión no reconocido: {base}")
    return os.path.join(d, f"registry_v{m.group(1)}.{int(m.group(2)) + 1}.json")


def save_new_version(reg: dict, new_model: dict, path: str = None) -> dict:
    """Registra un modelo como NUEVA versión (NUNCA reescribe la anterior).

    ``new_model`` debe cumplir el schema capreg/0.1 por entrada (id, status,
    evidence, measured). Si ya existe el id → error (append-only, sin
    silenciar sustituciones).
    """
    if reg.get("schema") != SCHEMA:
        raise ValueError(f"schema != {SCHEMA}")
    if not isinstance(new_model, dict) or not new_model.get("id"):
        raise ValueError("new_model sin id")
    for m in reg.get("models", []):
        if m.get("id") == new_model.get("id"):
            raise ValueError(f"modelo ya en el registro: {new_model.get('id')} "
                             "(append-only: usa otra versión solo con entrada nueva)")
    new_reg = dict(reg)
    new_reg["models"] = list(reg.get("models", [])) + [new_model]
    # versión incrementada (p. ej. "0.1" → "0.2")
    v = str(reg.get("version", "0.0"))
    parts = v.split(".")
    new_reg["version"] = parts[0] + "." + str(int(parts[-1]) + 1) if len(parts) == 2 else v + ".1"
    if new_model.get("status") == "frontier":
        fr = dict(new_reg.get("frontier", {}))
        fr["note"] = "entrada frontier: requiere autorización C7 (RQ6) + política de privacidad"
        new_reg["frontier"] = fr
    p = path or next_version_path(DEFAULT_REGISTRY)
    if os.path.exists(p):
        raise TamperError(f"la versión destino ya existe: {p} (append-only)")
    jdump(p, new_reg)
    return {"path": p, "version": new_reg["version"], "sha256": sha256_file(p)}


__all__ = [
    "DEFAULT_REGISTRY", "SCHEMA",
    "load", "validate", "available_models", "get_model",
    "fits_machine", "context_budget",
    "next_version_path", "save_new_version",
]
