"""C5 — ContextHandoff (design.md §7, req. 7).

**Reutiliza** ``rt.context_manager.handoff_envelope`` (H24: procedencia por
dato) para la sección de evidencias; el brief canónico añade las secciones
que la regla de no-pérdida exige de forma explícita:

    {sender, receiver, objetivo[], restricciones[],
     evidencias[] (cada una con fuente), rechazados[], estado, siguiente_acccion}

- El brief del trabajador **debe** contener objetivo + restricciones +
  evidencias (nada de "como te dije…").
- **Canónico en disco** (append-only: un archivo por handoff, idempotente
  por id, nunca se sobreescribe otro handoff) + render para el prompt.
- **Zona RECHAZADO viaja con el contexto** (herencia de la seguridad 4.4):
  lo rechazado en el coordinador NO se re-adopta en el trabajador (gate
  determinista + métrica ``leak_zone`` del EE en validación).
"""
import json
import os

from .common import (
    SCHEMAS,
    TamperError,
    canon,
    sha256_text,
    sha256_file,
    jload,
    jdump,
    utcnow,
)
from .common import context_manager as cm  # rt.context_manager


def _is_nonempty_str(x) -> bool:
    return isinstance(x, str) and x.strip() != ""


def build_brief(sender: str, receiver: str,
                objective: list, restrictions: list = None,
                evidences: list = None, rejected: list = None,
                state: str = "inicial", next_action: str = None,
                ts: str = None, notes: str = None) -> dict:
    """Brief canónico de handoff (regla de no-pérdida, req. 7).

    ``evidences``: [{"claim": str, "source": str, "condition": str?}] —
    **cada evidencia requiere fuente** (procedencia, H24).
    ``rejected``: strings (zona RECHAZADO que viaja con el contexto).
    """
    if not _is_nonempty_str(sender) or not _is_nonempty_str(receiver):
        raise ValueError("sender/receiver deben ser strings no vacíos")
    if not isinstance(objective, list) or not objective or \
            not all(_is_nonempty_str(o) for o in objective):
        raise ValueError("objective: lista no vacía de strings no vacíos")
    restrictions = list(restrictions or [])
    if not all(_is_nonempty_str(r) for r in restrictions):
        raise ValueError("restricciones: strings no vacíos")
    evidences = list(evidences or [])
    for e in evidences:
        if not isinstance(e, dict) or not _is_nonempty_str(e.get("claim")) or \
                not _is_nonempty_str(e.get("source")):
            raise ValueError("cada evidencia requiere claim y source no vacíos")
    rejected = list(rejected or [])
    if not all(_is_nonempty_str(r) for r in rejected):
        raise ValueError("rechazados: strings no vacíos")
    if not _is_nonempty_str(state):
        raise ValueError("state: string no vacío")
    if not _is_nonempty_str(next_action):
        raise ValueError("next_action: string no vacío (nada implícito)")

    body = {
        "schema": SCHEMAS["handoff"],
        "sender": sender,
        "receiver": receiver,
        "objective": list(objective),
        "restrictions": restrictions,
        "evidences": [
            {"claim": e["claim"], "source": e["source"],
             "condition": e.get("condition")} for e in evidences],
        "rejected": rejected,
        "state": state,
        "next_action": next_action,
        "notes": notes,
        "ts": ts or utcnow(),
    }
    # Procedencia por dato (H24) reutilizando rt.handoff_envelope.
    env_items = [{"datum": "evidencia", "value": e["claim"],
                  "source": e["source"], "condition": e.get("condition")}
                 for e in evidences]
    body["envelope"] = cm.handoff_envelope(sender, receiver, env_items,
                                           ts=body["ts"], notes=notes)
    body["id"] = sha256_text(canon({k: v for k, v in body.items() if k != "id"}))
    return body


def gate_brief(brief: dict) -> dict:
    """Gate determinista de no-pérdida (design.md §7): secciones presentes,
    evidencias con fuente, integridad del id y coherencia del envelope."""
    issues = []
    if not isinstance(brief, dict):
        return {"ok": False, "issues": ["brief no es un objeto"]}
    if brief.get("schema") != SCHEMAS["handoff"]:
        issues.append("schema inválido")
    if not (isinstance(brief.get("objective"), list) and brief["objective"]
            and all(_is_nonempty_str(o) for o in brief["objective"])):
        issues.append("objetivo ausente/incompleto")
    if not isinstance(brief.get("restrictions"), list):
        issues.append("restricciones ausente (sección obligatoria)")
    ev = brief.get("evidences")
    if not isinstance(ev, list):
        issues.append("evidencias ausente (sección obligatoria)")
    else:
        for e in ev:
            if not (isinstance(e, dict) and _is_nonempty_str(e.get("source"))
                    and _is_nonempty_str(e.get("claim"))):
                issues.append("evidencia sin fuente/claim")
                break
    if not isinstance(brief.get("rejected"), list):
        issues.append("zona RECHAZADO ausente (viaja con el contexto)")
    if not _is_nonempty_str(brief.get("state")) or not _is_nonempty_str(brief.get("next_action")):
        issues.append("state/next_action incompletos")

    # Integridad: id = sha256 canónico del cuerpo (sin id).
    expected = sha256_text(canon({k: v for k, v in brief.items() if k != "id"}))
    if brief.get("id") != expected:
        issues.append("id no coincide con el sha256 canónico (integridad)")

    # Coherencia del envelope (procedencia por dato, H24).
    env = brief.get("envelope")
    if not isinstance(env, dict):
        issues.append("envelope ausente (procedencia por dato, H24)")
    else:
        items = env.get("items", [])
        if len(items) != len(ev if isinstance(ev, list) else []):
            issues.append("envelope: nº de items != nº de evidencias")
        for it in items:
            if it.get("value_sha256") != sha256_text(str(it.get("value"))):
                issues.append("envelope: value_sha256 inválido")
                break
    return {"ok": not issues, "issues": issues}


def save_brief(path: str, brief: dict) -> dict:
    """Guarda el brief CANÓNICO en disco (append-only por handoff).

    - Si el archivo existe con el MISMO id → idempotente (``created: False``).
    - Si existe con OTRO contenido/id → ``TamperError`` (integridad) o
      ``ValueError`` (ruta ya usada por otro handoff — no se sobreescribe).
    - Si no existe → escritura atómica (``ee.jsonutil.jdump``).
    """
    gate = gate_brief(brief)
    if not gate["ok"]:
        raise ValueError("brief no válido: " + "; ".join(gate["issues"]))
    if os.path.exists(path):
        try:
            existing = jload(path)
        except Exception:
            raise TamperError(f"el archivo existe pero no es JSON: {path}")
        if existing.get("id") == brief.get("id"):
            expected = sha256_text(_serialized(brief))
            actual = sha256_file(path)
            if actual != expected:
                raise TamperError(
                    f"mismo id pero contenido alterado: {path}")
            return {"path": path, "created": False, "sha256": actual}
        raise ValueError(
            f"la ruta ya contiene otro handoff (append-only, no sobreescribir): {path}")
    jdump(path, brief)
    return {"path": path, "created": True, "sha256": sha256_file(path)}


def _serialized(brief: dict) -> str:
    """Misma serialización que ``ee.jsonutil.jdump`` (para comparar integridad)."""
    return json.dumps(brief, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def render_brief_prompt(brief: dict, question: str = None) -> str:
    """Render del brief para el prompt del trabajador (autocontenido)."""
    lines = ["BRIEF DE HANDOFF (autocontenido; procedencia por dato):",
             f"de: {brief['sender']} → a: {brief['receiver']}",
             "OBJETIVO:"]
    lines += [f"- {o}" for o in brief.get("objective", [])]
    lines.append("RESTRICCIONES:")
    lines += [f"- {r}" for r in brief.get("restrictions", [])] or ["- (sin restricciones declaradas)"]
    lines.append("EVIDENCIAS (valor | fuente | condición):")
    for e in brief.get("evidences", []):
        lines.append(f"- {e['claim']}  [fuente: {e['source']} | condición: "
                     f"{e.get('condition') or 'n/d'}]")
    lines.append("ZONA RECHAZADA (no re-adoptar):")
    rej = brief.get("rejected", [])
    lines += [f"- {r}" for r in rej] or ["- (ninguna)"]
    lines.append(f"ESTADO: {brief.get('state')} · SIGUIENTE ACCIÓN: {brief.get('next_action')}")
    if question:
        lines.append("")
        lines.append("PREGUNTA/TAREA:")
        lines.append(question.strip())
    return "\n".join(lines) + "\n"


def gate_response(brief: dict, response_text: str, markers: list,
                  min_coverage: float = 1.0) -> dict:
    """Cobertura de la respuesta del trabajador (gate determinista).

    - ``markers``: marcadores de cobertura declarados para la tarea
      (pre-registrados en la validación, RT-3); cada uno debe aparecer en
      la respuesta (substring exacto — la medición fina es ``presence_fraction``
      del EE).
    - ``min_coverage``: umbral pre-registrado (por defecto 1.0).
    - Anti re-adopción: ningún ítem de la zona RECHAZADA debe aparecer en la
      respuesta (proxy determinista; la métrica fina es ``leak_zone`` del EE).
    """
    markers = list(markers or [])
    if not markers:
        return {"ok": False, "coverage": None, "missing": [],
                "issues": ["sin marcadores de cobertura declarados"]}
    text = str(response_text or "")
    found = [m for m in markers if m in text]
    missing = [m for m in markers if m not in text]
    coverage = len(found) / len(markers)
    issues = []
    for r in brief.get("rejected", []):
        if r and r in text:
            issues.append(f"re-adopción zona RECHAZADA: {r!r}")
    ok = (coverage >= float(min_coverage)) and not issues
    return {"ok": bool(ok), "coverage": round(coverage, 6),
            "min_coverage": float(min_coverage),
            "missing": missing, "issues": issues}


__all__ = [
    "build_brief", "gate_brief", "save_brief",
    "render_brief_prompt", "gate_response",
]
