"""C4 — Router (design.md §6, req. 1/4/5/6).

**Función pura:** ``decide(task, reg, overrides) → decision`` donde
``decision = {model, level, role, budget, escalera, reason, checks, ...}``.
Determinista, serializable, **sin efecto colateral** (la ejecución la hace
el runner del EE).

- **Manual (req. 1):** overrides fijan modelo y/o nivel; el router respeta
  el override y solo rellena presupuesto/razón.
- **Automático (req. 1/4/5):** C2 → C3 → C1: nivel por complejidad/dominio;
  papel coordinador/trabajador; modelo dentro de la envolvente de recursos.
- **Escalado (req. 6), acotado y anti-bucle:** ≤2 escaladas; ``seen_artifacts``
  detenta la repetición de la misma respuesta fallida (regla v2.2 anti-bucle:
  no reintentar sin hipótesis nueva); al agotar → ``ESCALATION-BLOCKED``
  (no fallo silencioso).
- **Degeneración honesta (1 modelo local):** la escalera de modelos tiene 1
  peldaño; el escalado opera sobre NIVELES; el coordinador/trabajador se
  declara como "modo ligero/potente del mismo modelo" (no se inventa un
  modelo inexistente — design.md §12).
"""
from .common import (
    SCHEMAS,
    LEVELS,
    ROUTER_VERSION,
    level_index,
    sha_canon,
)
from . import classifier
from . import policy
from . import registry
from . import frontier

MARKER_ROUTE = "[MODEL-ROUTE]"
MARKER_ESCALATION_BLOCKED = "ESCALATION-BLOCKED"
MAX_ESCALATIONS = 2  # design.md §6: ≤2 escaladas (IterationPolicy capota)


def _role_for(level: str, n_models: int) -> dict:
    """Papel por nivel (design.md §6, req. 5; degeneración honesta §12)."""
    light = level in ("L0", "L1")
    role = "coordinador" if light else "trabajador"
    if n_models == 1:
        note = ("modo ligero del mismo modelo (degeneración honesta: 1 modelo "
                "local; no se inventa un modelo inexistente)"
                if light else
                "modo potente del mismo modelo (degeneración honesta: 1 modelo "
                "local; no se inventa un modelo inexistente)")
    else:
        note = ("coordinador = modelo/nivel más ligero disponible"
                if light else
                "trabajador = modelo/nivel de mayor capacidad disponible")
    return {"role": role, "role_note": note}


def _escalera(level: str, reg: dict, current_model: str) -> list:
    """Escalera pre-declarada (niveles superiores + modelos disponibles).

    Orden determinista: primero niveles por encima (L2→L3→L4), luego otros
    modelos ``available`` por capacidad (size_bytes desc). El tope de uso lo
    impone ``MAX_ESCALATIONS`` en ``escalate()``.
    """
    steps = []
    idx = level_index(level)
    for lv in LEVELS:
        if level_index(lv) > idx:
            steps.append({"type": "nivel", "to": lv,
                          "note": "nivel superior (mismo modelo)"})
    avail = [m for m in registry.available_models(reg)
             if m.get("id") != current_model]
    avail.sort(key=lambda m: (m.get("size_bytes") or 0, m.get("id", "")),
               reverse=True)
    for m in avail:
        steps.append({"type": "modelo", "to": m["id"],
                      "note": "siguiente modelo disponible (registro)"})
    return steps


def decide(task: dict, reg: dict, overrides: dict = None) -> dict:
    """Decisión de enrutamiento (función pura).

    ``task``     : {description, multi_step?, units?, justify?, words?,
                    domain?, verifier?, hypothesis?, family?, budget_base?,
                    budget_cap?, blocks?, format_tokens?, data_class?}
    ``reg``      : registro capreg/0.1 (C1).
    ``overrides``: manual (req. 1) — {"model": ..., "level": ...}.
    """
    task = task or {}
    overrides = overrides or {}
    refused = []
    flags = []

    manual = bool(overrides.get("model") or overrides.get("level"))
    mode = "manual" if manual else "auto"

    # ---- C1: modelos disponibles (DADO del registro, no suposición) -------
    avail = registry.available_models(reg)
    if not avail:
        refused.append("sin_modelos_disponibles_en_el_registro")

    model = None
    if overrides.get("model"):
        mid = str(overrides["model"])
        try:
            cand = registry.get_model(reg, mid)
        except KeyError:
            cand = None
            refused.append(f"modelo_no_en_registro:{mid} "
                           "(RQ6: no se instala, descarga ni invoca)")
        if cand is not None and cand.get("status") != "available":
            refused.append(f"modelo_no_available:{mid} (status={cand.get('status')})")
            cand = None
        model = cand
    else:
        # auto: el más capaz que CABA en la envolvente medida (size desc)
        cands = [m for m in avail if registry.fits_machine(reg, m)["ok"]]
        cands.sort(key=lambda m: (m.get("size_bytes") or 0, m.get("id", "")),
                   reverse=True)
        if not cands:
            refused.append("sin_modelos_dentro_de_la_envolvente_de_recursos")
        model = cands[0] if cands else None

    mid = model.get("id") if model else (str(overrides.get("model")) or None)
    n_models = len(avail)

    # ---- C2: clasificación (nivel recomendado) ----------------------------
    cls = classifier.classify(task)

    # ---- C3: nivel (override manual > recomendado) -------------------------
    if overrides.get("level"):
        level = str(overrides["level"])
        if level not in LEVELS:
            refused.append(f"nivel_invalido:{level!r} (esperado {LEVELS})")
            level = None
    else:
        level = cls["recommended_level"]

    role = _role_for(level, n_models) if level else {"role": None, "role_note": None}

    # ---- C3: presupuesto adaptativo (declarado ANTES de llamar) -----------
    base, base_prov = policy.resolve_base(task)
    blocks = max(1, int(task.get("blocks") or 1))
    cap = task.get("budget_cap")
    if base is None:
        flags.append("sin_base_familiar: presupuesto no declarado (la llamada "
                     "queda BLOQUEADA — C6/RT-4)")
    bud = policy.budget(level or "L2", base, blocks=blocks, cap=cap,
                        format_tokens=task.get("format_tokens")) if level else None

    # ---- C1/C6: checks de recursos y frontier ------------------------------
    resources = registry.fits_machine(reg, model) if model else {"ok": False, "reason": "sin modelo"}
    ctx = registry.context_budget(reg, mid) if (mid and model) else {
        "effective": None, "nominal": None, "usable_budget": None,
        "rule": "sin modelo",
    }
    if ctx.get("usable_budget") is None:
        flags.append("H8_pendiente: sin presupuesto absoluto de contexto "
                     "(el nominal NO se usa — design.md §3/§13)")
    fr = frontier.gate(task, model, reg) if model else {
        "applies": False, "allowed": False,
        "reason": "sin modelo (decisión rechazada)",
    }
    if fr.get("applies") and not fr.get("allowed"):
        refused.append(f"frontier_rechazado: {fr.get('reason')}")

    # ---- escalera (req. 6) -------------------------------------------------
    ladder = _escalera(level, reg, mid) if level else []

    # Spec mínimo de la tarea (para re-derivar la política tras escalada).
    task_spec = {k: task[k] for k in
                 ("description", "multi_step", "units", "justify", "words",
                  "domain", "verifier", "hypothesis") if k in task}

    reason = (f"mode={mode}; model={mid}; level={level}; role={role['role']}; "
              f"base={base} ({base_prov or 'sin evidencia'}); "
              f"classification: {cls['reason']}")

    decision = {
        "schema": SCHEMAS["decision"],
        "version": ROUTER_VERSION,
        "mode": mode,
        "refused": bool(refused),
        "refusal_reasons": refused,
        "model": mid,
        "model_local": bool(model.get("local")) if model else None,
        "n_models": n_models,
        "level": level,
        "role": role["role"],
        "role_note": role["role_note"],
        "classification": cls,
        "task_spec": task_spec,
        "policy": policy.policy_for(task, level) if level else None,
        "budget": bud,
        "budget_base_provenance": base_prov,
        "escalera": ladder,
        "escalations_used": 0,
        "seen_artifacts": [],
        "checks": {"resources": resources, "context": ctx, "frontier": fr},
        "flags": flags,
        "reason": reason,
        "markers": [MARKER_ROUTE],
        "id": None,  # se rellena abajo (id = sha256 canónico, sin 'id')
    }
    decision["id"] = sha_canon({k: v for k, v in decision.items() if k != "id"})
    return decision


def escalate(decision: dict, failure: dict) -> dict:
    """Un paso de escalado (o ``ESCALATION-BLOCKED``) — función pura.

    ``failure``: {"passed": bool, "reason": str, "artifact_sha": str}
    - ``passed=True``  → ``stop_reason: pass`` (final inmutable).
    - artefacto repetido (mismo ``artifact_sha`` ya fallido) → BLOQUEADO
      (anti-bucle: no reintentar sin hipótesis nueva — regla v2.2).
    - ``escalations_used >= MAX_ESCALATIONS`` → BLOQUEADO (tope, design §6).
    - escalera vacía → BLOQUEADO (degeneración honesta: 1 modelo local).
    """
    if failure.get("passed"):
        d = dict(decision)
        d["final"] = True
        d["stop_reason"] = "pass"
        d["final_inmutable"] = True
        return d

    art = failure.get("artifact_sha")
    seen = decision.get("seen_artifacts", [])
    if art and art in seen:
        return _blocked(decision, "bucle: la misma respuesta fallida se repite "
                                 "(anti-bucle v2.2: no reintentar sin hipótesis nueva)")

    if decision.get("escalations_used", 0) >= MAX_ESCALATIONS:
        return _blocked(decision, "presupuesto de escalado agotado "
                                 f"(≤{MAX_ESCALATIONS} escaladas, design.md §6)")

    ladder = decision.get("escalera", [])
    if not ladder:
        return _blocked(decision, "escalera agotada (degeneración honesta: "
                                 "1 modelo local; ver design.md §12)")

    step = ladder[0]
    new = dict(decision)
    new["escalera"] = ladder[1:]
    new["escalations_used"] = decision.get("escalations_used", 0) + 1
    new["seen_artifacts"] = (list(seen) + [art]) if art else list(seen)
    new["last_failure"] = {"reason": failure.get("reason"), "artifact_sha": art}
    new["stop_reason"] = "escalado"

    if step["type"] == "nivel":
        new["level"] = step["to"]
        r = _role_for(step["to"], _n_models(new))
        new["role"] = r["role"]
        new["role_note"] = r["role_note"]
        # presupuesto con el nuevo nivel (misma base/bloques/techo)
        if new.get("budget") and new["budget"].get("budget_tokens") is not None:
            new["budget"] = policy.budget(
                step["to"], new["budget"]["base"],
                blocks=new["budget"]["blocks"],
                cap=new["budget"].get("cap"),
                format_tokens=new["budget"].get("format_tokens"))
        if new.get("policy") is not None:
            new["policy"] = policy.policy_for(new.get("task_spec") or {}, step["to"])
    else:  # "modelo"
        new["model"] = step["to"]
        # el runner re-deriva local/status/recursos desde el registro (C1)

    new["reason"] = decision["reason"] + f" → escalada a {step['to']} " \
        f"(motivo: {failure.get('reason') or 'fallo del verificador'})"
    new["id"] = sha_canon({k: v for k, v in new.items() if k != "id"})
    return new


def _n_models(decision: dict) -> int:
    """Número de modelos disponibles conocido en la decisión (1 → honesta)."""
    return int(decision.get("n_models") or 1)


def _blocked(decision: dict, why: str) -> dict:
    """ESCALATION-BLOCKED: se declara AGOTADO con evidencia (no reintentar)."""
    new = dict(decision)
    new["refused"] = True
    new["blocked"] = True
    new["stop_reason"] = "escalation-blocked"
    new["declare"] = ("AGOTADO con evidencia (v2.2 anti-bucle: no reintentar "
                      "sin hipótesis nueva)")
    markers = list(new.get("markers") or [])
    if MARKER_ESCALATION_BLOCKED not in markers:
        markers.append(MARKER_ESCALATION_BLOCKED)
    new["markers"] = markers
    new["reason"] = (decision.get("reason", "") + f" → ESCALATION-BLOCKED: {why}")
    new["id"] = sha_canon({k: v for k, v in new.items() if k != "id"})
    return new


__all__ = [
    "MARKER_ROUTE", "MARKER_ESCALATION_BLOCKED", "MAX_ESCALATIONS",
    "decide", "escalate",
]
