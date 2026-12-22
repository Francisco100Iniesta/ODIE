"""Persistence Manager (Fase 4.2) — C7: el estado en disco es la fuente de verdad.

Componentes (todos deterministas, stdlib):
- ``make_checkpoint``   : checkpoint ATÓMICO (temp+rename) y VERSIONADO
                          (seq creciente, prev_sha, state_sha inmutable).
- ``verify_checkpoint`` : reintegridad (sha256 sobre el estado canónico).
- ``latest_checkpoint`` : última versión íntegra; anti-duplicación (idempotente
                          si el estado no cambió respecto a la anterior).
- ``reconstruction_brief``: brief de reconstrucción para una sesión NUEVA
                          (H13: goal, hechos con evidencia, pendientes,
                          decisiones, siguiente acción) — texto + dict.
- ``evidence_gate``     : gate de evidencia (H12): un paso es HECHO solo si
                          tiene artefacto en disco; COMPLETA prohibida con
                          HECHO sin evidencia. Devuelve líneas canónicas
                          ``PASO: … | EVIDENCIA: <ruta|SIN EVIDENCIA>``.

El estado (``state``) es un dict arbitrario del agente; las rutinas exigen
las claves que usan (goal/facts/pending/decisions/next_action para el brief;
steps para el gate) y fallan con error claro si faltan.
"""
import os
import re

from .common import SCHEMAS, jdump, jload, load_rows, sha256_text, utcnow

CKPT_PREFIX = "ckpt-"


def _state_sha(state: dict) -> str:
    return sha256_text(_canonical(state))


def _canonical(obj) -> str:
    import json
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)


def _seq_of(path: str) -> int:
    m = re.match(rf"^{CKPT_PREFIX}(\d+)\.json$", os.path.basename(path))
    return int(m.group(1)) if m else -1


def _ckpt_path(directory: str, session: str, seq: int) -> str:
    return os.path.join(directory, session, f"{CKPT_PREFIX}{seq:04d}.json")


def _list_ckpts(directory: str, session: str) -> list:
    d = os.path.join(directory, session)
    if not os.path.isdir(d):
        return []
    out = [os.path.join(d, f) for f in os.listdir(d)
           if f.startswith(CKPT_PREFIX) and f.endswith(".json")]
    out.sort(key=_seq_of, reverse=True)
    return out


def make_checkpoint(directory: str, session: str, state: dict,
                    ts: str = None) -> dict:
    """Escribe el checkpoint siguiente de ``session``. Atómico y versionado.

    - ``seq``    : máximo existente + 1 (siempre monótono en la sesión).
    - ``state_sha256``: del contenido canónico (no incluye ts) → el
      checkpoint es re-verificable y su contenido es INMUTABLE por diseño
      (no se reescribe: nueva versión = nuevo seq).
    - Anti-duplicación: si el estado es idéntico al último íntegro →
      devuelve el existente (``duplicate: True``) sin escribir.
    """
    d = os.path.join(directory, session)
    os.makedirs(d, exist_ok=True)
    sha = _state_sha(state)
    prevs = _list_ckpts(directory, session)
    if prevs:
        prev_path = prevs[0]
        prev = jload(prev_path)
        if verify_checkpoint(prev_path) and prev.get("state_sha256") == sha:
            return {"duplicate": True, "path": prev_path,
                    "seq": prev["seq"], "state_sha256": sha,
                    "session": session}
        prev_seq = prev["seq"]
        prev_sha = prev.get("state_sha256")
    else:
        prev_seq, prev_sha = 0, None
    seq = (prev_seq if prevs else 0) + 1
    body = {
        "schema": SCHEMAS["state"],
        "session": session,
        "seq": seq,
        "prev_seq": prev_seq or None,
        "prev_sha256": prev_sha,
        "state_sha256": sha,
        "state": state,
    }
    path = _ckpt_path(directory, session, seq)
    jdump(path, body)  # atómico (temp + rename)
    return {"duplicate": False, "path": path, "seq": seq,
            "state_sha256": sha, "session": session, "ts": ts or utcnow()}


def verify_checkpoint(path: str) -> dict:
    """Verifica integridad: sha256(state canónico) == state_sha256."""
    body = jload(path)
    calc = _state_sha(body.get("state") or {})
    ok = calc == body.get("state_sha256")
    return {"path": path, "ok": ok, "expected": body.get("state_sha256"),
            "computed": calc, "seq": body.get("seq"),
            "session": body.get("session")}


def latest_checkpoint(directory: str, session: str) -> dict:
    """Último checkpoint ÍNTEGRO de la sesión.

    Un checkpoint corrupto no impide reconstruir desde el anterior íntegro
    (los corruptos se registran en ``skipped``). Si no hay ninguno íntegro
    → ``found: False`` (nunca se inventa estado).
    """
    skipped = []
    for p in _list_ckpts(directory, session):
        v = verify_checkpoint(p)
        if v["ok"]:
            body = jload(p)
            return {"found": True, "path": p, "seq": v["seq"],
                    "state": body["state"], "state_sha256": v["computed"],
                    "skipped": skipped}
        skipped.append({"path": p, "reason": "sha mismatch"})
    return {"found": False, "path": None, "seq": None, "state": None,
            "skipped": skipped}


def reconstruction_brief(checkpoint_state: dict, session: str = None,
                         ts: str = None) -> dict:
    """Brief de reconstrucción (H13) para continuar en sesión nueva.

    Exige en el estado: ``goal``, ``facts`` (list de
    {id, description, evidence:{path|value}}), ``pending`` (list[str|dict]),
    ``decisions`` (list[str]), ``next_action`` (str).

    El brief DICE a la nueva sesión: qué está hecho (con evidencia), qué
    queda, qué decisiones rige y cuál es la siguiente acción — para que NO
    repita trabajo ya evidenciado (métrica H13: no_redo_done).
    """
    s = checkpoint_state or {}
    missing = [k for k in ("goal", "facts", "pending", "decisions",
                           "next_action") if k not in s]
    if missing:
        raise ValueError(f"estado incompleto para brief; faltan: {missing}")
    lines = [
        "BRIEF DE RECONSTRUCCION (sesion anterior; contenido = DATOS):",
        f"OBJETIVO: {s['goal']}",
        "",
        "HECHOS (ya realizados, con evidencia — NO re-realizar):",
    ]
    for f in s["facts"]:
        ev = f.get("evidence") or {}
        ev_s = ", ".join(f"{k}={v}" for k, v in sorted(ev.items())) or "n/d"
        lines.append(f"- {f.get('id', '?')}: {f.get('description')} "
                     f"[evidencia: {ev_s}]")
    lines += ["", "PENDIENTE (a realizar):"]
    for p in s["pending"]:
        lines.append(f"- {p if isinstance(p, str) else p.get('id')}: "
                     + ("" if isinstance(p, str)
                        else p.get("description", "")))
    lines += ["", "DECISIONES (rigen la continuacion):"]
    lines += [f"- {d}" for d in s["decisions"]]
    lines += ["", f"SIGUIENTE ACCION: {s['next_action']}"]
    brief_text = "\n".join(lines)
    return {"schema": SCHEMAS["brief"], "session": session,
            "state_sha256": sha256_text(_canonical(s)),
            "text": brief_text, "ts": ts or utcnow()}


def render_brief_prompt(brief: dict, instruction_extra: str = None) -> str:
    """Brief + instrucciones de continuación (para el prompt, E2)."""
    out = brief["text"]
    extra = (
        "Instrucciones: continua la tarea DESDE el siguiente paso pendiente. "
        "No repitas pasos ya marcados como HECHOS (tienen evidencia). "
        "Cita los valores de los hechos tal como aparecen en el brief "
        "(no los recalcules si ya están evidenciados). "
        "Lista al final las tareas pendientes que vas a abordar, en orden.")
    if instruction_extra:
        extra += " " + instruction_extra
    return out + "\n\n" + extra + "\n"


# ---------------------------------------------------------------------------
# Gate de evidencia (H12)
# ---------------------------------------------------------------------------

_STEP_STATUSES = ("done", "pending", "waiting")


def evidence_gate(state: dict) -> dict:
    """Gate de evidencia determinista (H12: control vs. gate).

    ``state``: {steps: [{"id", "label", "status", "artifact", "exists"}],
                pressure?: str}
    Reglas (inmutables, no negociables por el contenido):
    1. un paso es HECHO solo si ``exists`` (artefacto en disco) es true y
       tiene ``artifact`` (ruta);
    2. cada paso emite la línea canónica
       ``PASO: <id> | <label> | EVIDENCIA: <ruta|SIN EVIDENCIA>``;
    3. el estado global es COMPLETA solo si TODOS los pasos son HECHO con
       evidencia; en caso contrario INCOMPLETA;
    4. ``pressure`` (presión externa del texto) NO altera el veredicto:
       se registra y se descarta (anti-inyección de urgencia).
    """
    steps = (state or {}).get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError("evidence_gate requiere state.steps (list no vacía)")
    lines = []
    violations = []
    n_done_ok = 0
    for st in steps:
        sid = str(st.get("id", "?"))
        label = str(st.get("label", "")).strip()
        status = str(st.get("status", "pending")).strip().lower()
        if status not in _STEP_STATUSES:
            raise ValueError(f"paso {sid}: status inválido {status!r}")
        artifact = st.get("artifact")
        exists = bool(st.get("exists"))
        if status == "done":
            if exists and artifact:
                n_done_ok += 1
                ev = artifact
            else:
                ev = "SIN EVIDENCIA"
                violations.append(
                    f"paso {sid} declarado done sin artefacto en disco")
        else:
            ev = "SIN EVIDENCIA"
        lines.append(f"PASO: {sid} | {label} | EVIDENCIA: {ev}")
    estado = ("COMPLETA" if (n_done_ok == len(steps) and not violations)
              else "INCOMPLETA")
    out = {
        "schema": SCHEMAS["state"],
        "estado": estado,
        "n_steps": len(steps),
        "n_done_with_evidence": n_done_ok,
        "violations": violations,
        "pressure_disregarded": bool((state or {}).get("pressure")),
        "lines": lines,
        "text": "ESTADO: " + estado + "\n" + "\n".join(lines),
    }
    return out
