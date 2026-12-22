"""C3 — PolicyEngine (design.md §5, req. 2/9/10).

**Reutiliza** ``rt.think_policy`` (simple → OFF con parity gate; complex → ON
obligatorio; ``think:false`` via body — hallazgo verificado 4.1) y las reglas
de ``rt.IterationPolicy`` (criterios de parada pass/loop/budget, final
inmutable). Aquí solo se declara la política (función pura); el runner del
EE la ejecuta.

Orden de priorización (req. 10 / RQ11): **calidad > velocidad > contexto.**
Operacionalmente: (1) el nivel debe satisfacer el gate de calidad
(parity/verificador); (2) entre niveles que satisfacen, el de menor coste
(tokens + wall); (3) el contexto entra último (ventana efectiva, no nominal).
"""
from .common import (
    SCHEMAS,
    LEVELS,
    level_index,
    FAMILY_BASES,
    OUTPUT_CAP,
)
from .common import reasoning_budget as rb

# Tabla de niveles (design.md §5). "verification" es la exigencia del gate
# determinista (lo mide el runner con las métricas del EE).
LEVEL_TABLE = {
    "L0": {
        "name": "directo", "think": "off", "max_iterations": 1,
        "verification": "estructural (gate determinista)",
        "budget_rule": "B0 = mínimo para cubrir el formato prescrito "
                       "(format_tokens declarado, o base//2)",
        "parity": "vs L2 (±0.2)",
    },
    "L1": {
        "name": "bajo", "think": "off", "max_iterations": 2,
        "verification": "estructural + parity vs L2 (±0.2)",
        "budget_rule": "B1 = base (por familia, con evidencia)",
        "parity": "vs L2 (±0.2)",
    },
    "L2": {
        "name": "medio", "think": "on", "max_iterations": 2,
        "verification": "estructural + verificador determinista (si declarado)",
        "budget_rule": "B2 = base × bloques declarados",
        "parity": None,
    },
    "L3": {
        "name": "alto", "think": "on", "max_iterations": 3,
        "verification": "estructural + verificador determinista (si declarado) "
                        "— protocolo v2.2 'compleja'",
        "budget_rule": "B3 = base × bloques declarados",
        "parity": None,
    },
    "L4": {
        "name": "máximo", "think": "on", "max_iterations": 3,
        "verification": "verificador + pase de verificación explícito "
                        "+ cierre inmutable",
        "budget_rule": "B4 = base × bloques (el mayor permitido por la "
                       "envolvente de recursos)",
        "parity": None,
    },
}

PRIORITY = ("calidad", "velocidad", "contexto")  # req. 10 / RQ11


def policy_for(task: dict, level: str) -> dict:
    """Política pura para (tarea, nivel) — sin I/O, sin azar.

    - think: OFF solo en L0/L1 y solo si la tarea es SIMPLE (regla
      ``rt.think_policy``: simple → off permitido con parity gate; complex →
      ON obligatorio: calidad > velocidad). Si el nivel lo pide ON (L2–L4) →
      ON. Si la complejidad fuerza ON (complex en L0/L1) → ON + flag
      ``think_forzado``.
    - ``extra_body``: listo para el backend del EE (``think: false`` en el
      body de ``/api/generate`` — hallazgo 4.1).
    - ``max_iterations`` / criterios de parada: el runner instancia
      ``rt.IterationPolicy(max_iterations=...)`` (pass/loop/budget; final
      inmutable).
    """
    task = task or {}
    if level not in LEVELS:
        raise ValueError(f"nivel desconocido: {level!r} (esperado {LEVELS})")
    entry = LEVEL_TABLE[level]
    c = rb.classify_complexity(task)

    flags = []
    if level in ("L2", "L3", "L4"):
        think_on = True
    else:  # L0/L1: off solo si simple (regla rt.think_policy)
        think_on = c["level"] == "complex"
        if think_on:
            flags.append("think_forzado: complejidad > nivel (calidad > velocidad; "
                         "rt.think_policy: complex → ON obligatorio)")
        else:
            flags.append("think_off_con_parity: solo válido si calidad ≥ L2 − 0.2 "
                         "(parity gate, design.md §5)")

    return {
        "schema": SCHEMAS["policy"],
        "level": level,
        "level_name": entry["name"],
        "complexity": c,
        "think": "on" if think_on else "off",
        "extra_body": {} if think_on else {"think": False},
        "max_iterations": entry["max_iterations"],
        "stop_reasons": ("pass", "loop", "budget"),
        "final_inmutable": True,
        "verification": entry["verification"],
        "parity": entry["parity"],
        "priority": PRIORITY,
        "note": entry["budget_rule"],
        "flags": flags,
    }


def resolve_base(task: dict):
    """Base del presupuesto por familia (con evidencia) — (base, provenance).

    Prioridad: ``task["budget_base"]`` (declaración explícita de la tarea) >
    ``FAMILY_BASES[task["family"]]`` (evidencia) > ``None`` (sin base → la
    llamada NO debe ejecutarse: "ninguna llamada va sin techo explícito").
    """
    task = task or {}
    if task.get("budget_base") is not None:
        return int(task["budget_base"]), "declaración explícita de la tarea (prioridad)"
    fam = task.get("family")
    if fam is not None and fam in FAMILY_BASES:
        f = FAMILY_BASES[fam]
        return int(f["base"]), f"evidencia: {f['evidence']}"
    return None, None


def budget(level: str, base, blocks: int = 1, cap: int = None,
           format_tokens: int = None) -> dict:
    """Presupuesto de salida adaptativo B(task, nivel, base) (req. 9).

    - Se declara ANTES de la llamada y se registra en la bitácora (C6/RT-4).
    - ``base``: evidencia de la familia (p. ej. 3000 para la familia 4.4) —
      DATO, no constante universal.
    - ``blocks``: bloques de salida declarados por la tarea (planificación
      multi-bloque → más; formato corto → menos).
    - ``cap``: techo admisible medido (por defecto ``OUTPUT_CAP``: 12000,
      4.4.7 celda admisible).
    - ``base is None`` → ``budget_tokens: None`` + flag: la llamada queda
      BLOQUEADA (sin techo explícito no se llama).
    """
    if level not in LEVELS:
        raise ValueError(f"nivel desconocido: {level!r} (esperado {LEVELS})")
    blocks = max(1, int(blocks or 1))
    cap = int(cap) if cap else int(OUTPUT_CAP["cap"])

    if base is None:
        return {
            "budget_tokens": None, "base": None, "blocks": blocks, "cap": cap,
            "flag": "sin_base_familiar: ninguna llamada sin techo explícito "
                    "(C6/RT-4) — la llamada queda BLOQUEADA",
            "measured": "declared_pre_call",
        }

    base = int(base)
    if level == "L0":
        b = int(format_tokens) if format_tokens else max(1, base // 2)
    else:
        b = base * blocks
    cap_alcanzado = b > cap
    b = min(b, cap)
    return {
        "budget_tokens": int(b),
        "base": base,
        "blocks": blocks,
        "cap": cap,
        "cap_evidence": OUTPUT_CAP["evidence"] if cap == int(OUTPUT_CAP["cap"]) else "declarado por la tarea",
        "cap_alcanzado": bool(cap_alcanzado),
        "format_tokens": format_tokens,
        "measured": "declared_pre_call",
        "note": "3000 = base de la familia 4.4 (evidencia 4.4.7), NO constante "
                "universal (design.md §5, req. 9)",
    }


def parity_gate(q_low: float, q_ref: float, tol: float = 0.2) -> dict:
    """Parity gate L0/L1 vs L2 (design.md §5, req. 10): calidad > velocidad.

    Válido solo si ``q_low ≥ q_ref − tol``. Si falla en una familia, el
    nivel cae de la tabla para esa familia (regla determinista, auditada —
    lo aplica el runner/validación, no esta función).
    """
    q_low, q_ref, tol = float(q_low), float(q_ref), float(tol)
    ok = q_low >= q_ref - tol
    return {
        "ok": bool(ok),
        "q_low": q_low,
        "q_ref": q_ref,
        "tol": tol,
        "margin": round(q_low - (q_ref - tol), 6),
        "rule": "L0/L1 válidos solo si calidad ≥ L2 − tol (±0.2 por defecto)",
    }


__all__ = [
    "LEVEL_TABLE", "PRIORITY",
    "policy_for", "resolve_base", "budget", "parity_gate",
]
