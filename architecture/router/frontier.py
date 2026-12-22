"""C7 — FrontierGate (design.md §9, req. 8) — **INACTIVO** (RQ6).

Hoy: el router opera SOLO con modelos locales. La interfaz existe y está
testeable (rama futura), pero con el registro actual (``frontier.enabled =
false``) **toda** solicitud hacia un modelo frontier se RECHAZA.

Para activar (futuro, por autorización EXPLÍCITA del usuario):
1. Autorización escrita **por proveedor/modelo** (no genérica) en
   ``reg["frontier"]["authorizations"]``.
2. **Política de privacidad** declarada: clasificación de datos
   (público/no sensible/sensible) + regla dura: **nada sensible sale de la
   máquina** (gate determinista).
3. El modelo queda ``status: frontier`` en el registry; el gate de calidad
   es el MISMO que para locales (parity) — no se ablandan criterios.
4. Kill switch: desactivar = nueva versión del registry sin la entrada
   (rollback; append-only, sin reescribir).
"""
from .common import SCHEMAS

_DATA_CLASSES = ("public", "no_sensible", "sensible")


def classify_data(task: dict) -> str:
    """Clasificación de datos de la tarea (fail-safe: ``sensible`` por defecto).

    La tarea DECLARA su clase de datos (no se adivina contenido); si no
    declara → ``sensible`` (regla AGENTS: nunca salir con datos no
    autorizados).
    """
    d = (task or {}).get("data_class")
    if d in _DATA_CLASSES:
        return d
    return "sensible"


def gate(task: dict, model_entry: dict, reg: dict) -> dict:
    """Decisión determinista de acceso a un modelo frontier.

    - Modelo LOCAL → no aplica (permitido; no se toca RQ6).
    - Modelo frontier + gate INACTIVO → **rechazo** (hoy: SIEMPRE, el registro
      actual tiene ``frontier.enabled=false``).
    - Modelo frontier + gate ACTIVO (rama futura) → exige, en orden:
      autorización explícita por modelo + política de privacidad declarada +
      ``status: frontier`` en el registry + datos NO sensibles (regla dura).
    """
    if not isinstance(model_entry, dict) or not model_entry.get("id"):
        return {"schema": SCHEMAS["frontier"], "applies": False,
                "allowed": False, "reason": "sin modelo declarado"}

    is_frontier = (model_entry.get("local") is False
                   or model_entry.get("status") == "frontier")
    if not is_frontier:
        return {"schema": SCHEMAS["frontier"], "applies": False,
                "allowed": True,
                "reason": "modelo local: FrontierGate no aplica (RQ6)"}

    fr = (reg or {}).get("frontier", {}) or {}
    if not fr.get("enabled"):
        return {"schema": SCHEMAS["frontier"], "applies": True, "allowed": False,
                "reason": "FrontierGate INACTIVO (RQ6): sin autorización "
                          "explícita por proveedor/modelo — nada se habilita "
                          "por defecto"}

    # ---- rama futura (solo con el registro debidamente autorizado) --------
    mid = model_entry["id"]
    auths = fr.get("authorizations", []) or []
    auth = next((a for a in auths
                 if a.get("model") == mid
                 and a.get("authorization") == "explicita"
                 and a.get("date")), None)
    if not auth:
        return {"schema": SCHEMAS["frontier"], "applies": True, "allowed": False,
                "reason": f"sin autorización explícita para {mid}"}

    pol = fr.get("privacy_policy", {}) or {}
    if not pol.get("data_rules"):
        return {"schema": SCHEMAS["frontier"], "applies": True, "allowed": False,
                "reason": "sin política de privacidad declarada"}

    dc = classify_data(task)
    if dc == "sensible":
        return {"schema": SCHEMAS["frontier"], "applies": True, "allowed": False,
                "reason": "regla dura: nada sensible sale de la máquina",
                "data_class": dc}

    if model_entry.get("status") != "frontier":
        return {"schema": SCHEMAS["frontier"], "applies": True, "allowed": False,
                "reason": "el modelo no tiene status 'frontier' en el registry"}

    return {
        "schema": SCHEMAS["frontier"], "applies": True, "allowed": True,
        "reason": "autorización explícita (por modelo) + política de privacidad "
                  "+ datos no sensibles; gate de calidad IGUAL que locales (parity)",
        "data_class": dc,
        "quality_gate": "parity (igual que modelos locales — no se ablandan criterios)",
    }


def kill_switch_off(reg: dict, model_id: str) -> dict:
    """(Documentado) Desactivar un frontier = quitar la entrada del registry
    en una NUEVA versión (append-only; ver ``registry.save_new_version``).

    Esta función solo describe el rollback; NO modifica nada por sí misma.
    """
    return {
        "action": "quitar entrada " + str(model_id) + " en nueva versión del registry",
        "mechanism": "registry.save_new_version (append-only; nunca reescribir)",
        "gate": "después: frontier.enabled=false y sin authorizations → rechazo total",
    }


__all__ = ["classify_data", "gate", "kill_switch_off"]
