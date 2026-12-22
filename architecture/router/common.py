"""Contratos y helpers comunes del Model Router (Fase 4.5).

Principios (design.md §0, RQ9):
- stdlib únicamente; sin dependencias; determinista (sin azar).
- **Reutiliza** ``rt`` (Fase 4.2) y el Evaluation Engine 0.2.0 (congelado):
  no se duplica ``jsonutil`` ni las políticas de razonamiento.
- Función pura: ``router.decide()`` y ``policy.*`` NO hacen I/O ni llaman al
  modelo; la ejecución la hace el runner del EE (design.md §6).
- Append-only en disco como fuente de verdad (herencia del EE / C7-rt).
"""
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ARCH = os.path.dirname(_HERE)                          # architecture/
_RT = os.path.join(_ARCH, "routines")
_EE = os.path.join(_ARCH, "evaluation_engine")
for _p in (_RT, _EE):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

# Reutilizado de ``rt`` (Fase 4.2): clasificación, políticas, envelope.
from rt.common import (  # noqa: E402
    CHARS_PER_TOKEN,
    estimate_tokens,
    classify_channel,
)
from rt import reasoning_budget  # noqa: E402
from rt import context_manager  # noqa: E402

# Reutilizado del EE 0.2.0 (congelado): I/O atómica, hashing, filas append-only.
from ee.jsonutil import (  # noqa: E402
    utcnow,
    run_id,
    sha256_text,
    sha256_file,
    jload,
    jdump,
    load_rows,
    append_row,
)

ROUTER_VERSION = "0.1.0"

SCHEMAS = {
    "capability": "rtr-capability/0.1",   # C1 registry
    "decision": "rtr-decision/0.1",       # C4 router (decisión)
    "policy": "rtr-policy/0.1",           # C3 niveles L0–L4
    "handoff": "rtr-handoff/0.1",         # C5
    "guardrail": "rtr-guard/0.1",         # C6
    "frontier": "rtr-frontier/0.1",       # C7
}

# Niveles de razonamiento (design.md §5, req. 2): L0..L4.
LEVELS = ("L0", "L1", "L2", "L3", "L4")

# Papeles (design.md §6, req. 5).
ROLES = ("coordinador", "trabajador")


class TamperError(Exception):
    """Artefacto canónico alterado (integridad, C5/C6)."""


def level_index(level: str) -> int:
    """Índice 0..4 de un nivel L0..L4 (error si no es nivel)."""
    if level not in LEVELS:
        raise ValueError(f"nivel desconocido: {level!r} (esperado {LEVELS})")
    return LEVELS.index(level)


def canon(obj) -> str:
    """Representación canónica (orden de claves fijo) para hashing/comparación."""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha_canon(obj) -> str:
    """sha256 de la representación canónica (id estable de decisiones/briefs)."""
    return sha256_text(canon(obj))


# ---------------------------------------------------------------------------
# Datos de familia con EVIDENCIA (design.md §5, req. 9):
# 3000 = B* de la familia 4.4 (suelo validado, 4.4.7 SOPORTADA) — DATO,
# NO constante universal. Otras familias declaran su base con su evidencia.
# ---------------------------------------------------------------------------
FAMILY_BASES = {
    "44": {
        "base": 3000,
        "evidence": "B* = 3000 (familia 4.4, 4.4.7 SOPORTADA; benchmarks/2026-12-21-phase4-4-7/)",
    },
}

# Techo de salida ADMISIBLE medido (registry_v0.1.json): mayor presupuesto de
# salida usado y admisible en 4.4.7 (12000, fmt 1.0, trunc 0/5). Conservador;
# sube solo con nueva evidencia pre-registrada.
OUTPUT_CAP = {
    "cap": 12000,
    "evidence": "registry_v0.1.json (4.4.7: 12000 tokens, celda admisible, fmt 1.0, trunc 0/5)",
}


__all__ = [
    "ROUTER_VERSION", "SCHEMAS", "LEVELS", "ROLES", "TamperError",
    "FAMILY_BASES", "OUTPUT_CAP",
    "level_index", "canon", "sha_canon",
    "CHARS_PER_TOKEN", "estimate_tokens", "classify_channel",
    "reasoning_budget", "context_manager",
    "utcnow", "run_id", "sha256_text", "sha256_file",
    "jload", "jdump", "load_rows", "append_row",
]
