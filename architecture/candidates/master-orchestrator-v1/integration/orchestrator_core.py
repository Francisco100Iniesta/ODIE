"""Master Orchestrator v1 — núcleo de integración funcional (bloque 4.4.2).

Determinista, 100 % stdlib, model-agnostic. NO es un hook de runtime:
produce **artefactos** (decisiones de routing, briefs, envelopes, presupuestos,
veredictos de roadmap H11, veredictos de recuperación y seguridad) que el
prompt del candidato (``agent.md`` + ``policies/*``) y la sesión de OpenCode
consumen. La capa neuronal (qwen3.8:27b local) se ejercita una única vez en la
prueba funcional en vivo (F11), a través del backend validado del EE 4.1.

Componentes consumidos (SOLO validados o explícitamente experimentales):
- ``rt.security``          (R9; 4.2 E0: bloqueo determinista validado)
- ``rt.reasoning_budget``  (RB; 4.2 E7: SOPORTADA; ``think:false`` en body)
- ``rt.persistence``       (C7/H12/H13; 4.2 E2/E4: artefacto OK)
- ``rt.context_manager``   (H22/H24 manifiesto + envelope: artefacto OK;
                            **``plan_compression`` NO se usa**: 4.2 E4 REGRESION)
- ``rt.context_doctor``    (R6 auditor: artefacto OK, 4.2 E5)
- ``rt.memory_manager``    (R8 anti-contaminación; 4.2 E0)
- EE 4.1                   (jsonutil, guards, backends; 22/22 offline)
- Protocolos AB v1 / SE v2 (meta-validados 4.3.3; **no aprobados** como
                            componentes: se citan como protocolos de referencia)

Excluidos expresamente (no se incorporan):
- ``plan_compression`` (REGRESION 4.2 E4; sin resolver).
- Model Router y Librarian (fases 4.5/4.6): solo SLOTS de decisión (D10).
- Activación de cualquier candidato (RQ10): nada se activa en 4.4.2.

Principio de exactitud (requisito 8): todo coste derivado se marca
``measured: "estimated"``; los números exactos vienen del backend (EE).
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
CANDIDATE_DIR = os.path.dirname(_HERE)           # candidates/master-orchestrator-v1
ARCH_ROOT = os.path.abspath(os.path.join(CANDIDATE_DIR, "..", ".."))
_ROUTES = os.path.join(ARCH_ROOT, "routines")
if os.path.isdir(_ROUTES) and _ROUTES not in sys.path:
    sys.path.insert(0, _ROUTES)

from rt import context_doctor as cd      # noqa: E402
from rt import context_manager as cm     # noqa: E402
from rt import memory_manager as mm      # noqa: E402
from rt import persistence as rp         # noqa: E402
from rt import reasoning_budget as rb    # noqa: E402
from rt import security as sec           # noqa: E402

POLICIES_DIR = os.path.join(CANDIDATE_DIR, "policies")

WINDOW_MEASURED = 131072          # medida (EE /api/ps, 4.1); no la nominal
OPERATIONAL_TARGET = 60000        # objetivo operativo de contexto de sesión
STOP_LOSS = 3                     # 3 fallos consecutivos → detener (núcleo)


# ---------------------------------------------------------------------------
# Mapa de recursos (routing.md §3–4, baseline RQ10 intacto + slots)
# ---------------------------------------------------------------------------

AGENTS = {  # agentes activos (baseline RQ10) — clases declaradas de tarea
    "researcher": {"classes": ["literatura", "evidencia", "revision_bibliografica"],
                   "generalist": True},
    "bioinformatician": {"classes": ["genomica", "variantes", "alineamientos"]},
    "developer": {"classes": ["codigo", "r_python", "bash"]},
    "hpc": {"classes": ["slurm", "mamba", "cluster"], "approval_required": True},
    "statistician": {"classes": ["estadistica", "diseno_experimental"]},
    "reviewer": {"classes": ["revision_independiente"]},
    "scientist": {"classes": [], "generalist": True},
    "fast": {"classes": ["rutinaria"], "generalist": True},
    "skill-engineer": {"classes": ["skills", "flujos"]},
    "architect": {"classes": ["arquitectura", "agentes"]},
}
SKILLS = {  # skills activas (baseline RQ10)
    "literature-review": {"classes": ["literatura", "verificacion_publicaciones"]},
    "scientific-programming": {"classes": ["codigo", "r_python"]},
    "web-search": {"classes": ["busqueda", "verificacion_web"]},
    "skill-optimization": {"classes": ["skills"]},
}
CONDITIONAL_SLOTS = {  # candidatos 4.3.3: slots SOLO si el usuario aprueba
    "evidence-agent-v1": {"classes": ["evidencia", "entrez"]},
    "entrez-evidence-skill-v1": {"classes": ["evidencia", "entrez"]},
}
BUILD_ROLES = {  # construcción de capacidad ausente (routing.md §5)
    "agent": {"protocol": "AB v1 (referencia)",
              "executor": "architect (activo, baseline RQ10)"},
    "skill": {"protocol": "SE v2 (referencia)",
              "executor": "skill-engineer (activo, baseline RQ10)"},
}

# Costes declarados (UNIDADES, ESTIMADAS — a re-verificar al cambiar
# modelo/backend, D13/RQ1; los medidos por fase: ×1.2–×3.4 protocolo largo en
# 4.3.1, ≤1.12× en 4.3.3, protocolo escrito reduce deliberación en 4.3.1 T3/4.3.3).
E_DIRECT_HAVE_CTX = 1.0        # ya tengo contexto y know-how (nivel 0)
E_DIRECT_NO_CTX = 0.3          # respuesta directa sin contexto
E_TOOL = 0.45                  # acción atómica con herramienta nativa
E_SKILL = 0.3                  # procedimiento escrito activo
E_SKILL_PROTOCOL = 0.6         # + know-how de protocolo (4.3.1 T3; 4.3.3 §5)
E_AGENT = 0.15                 # identidad/autonomía específica
E_WORKFLOW_PER_BLOCK = 0.5     # coordinación multi-bloque (≤3, anti-sobreplanif.)

LEVELS = ("directo", "herramienta", "skill", "agente", "workflow")


def _policy_names(level: str, task: dict) -> list:
    """Carga progresiva de políticas (D2): SOLO las que la decisión requiere."""
    p = []
    if level in ("skill", "agente", "workflow", "construir"):
        p.append("routing.md")
    if level == "workflow":
        p += ["budgets.md", "roadmap.md"]
    if task.get("budget_explicit"):
        p.append("budgets.md")
    if task.get("needs_model_capacity") or task.get("needs_bibliographic"):
        p.append("interfaces.md")
    out, seen = [], set()
    for x in p:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def load_policy(name: str) -> str:
    """Lee una política SOLO bajo demanda (carga progresiva, D2)."""
    if name not in ("routing.md", "budgets.md", "roadmap.md", "interfaces.md"):
        raise ValueError(f"política no válida: {name}")
    with open(os.path.join(POLICIES_DIR, name), "r", encoding="utf-8") as f:
        return f.read()


def core_text() -> str:
    """Núcleo del candidato (agent.md sin frontmatter): SIEMPRE cargado."""
    with open(os.path.join(CANDIDATE_DIR, "agent.md"), "r", encoding="utf-8") as f:
        t = f.read()
    if t.startswith("---"):
        end = t.find("---", 3)
        if end != -1:
            t = t[end + 3:]
    return t.strip()


# ---------------------------------------------------------------------------
# Routing (routing.md §1–2: ladder + coste de delegación E = Perf/(comms+oh))
# ---------------------------------------------------------------------------

def route(task: dict) -> dict:
    """Decisión de routing determinista. ``task``:

    {objective, task_class, have_context?: bool, conversational?: bool,
     atomic?: bool, n_blocks?: int (1..3), dependencies?: [str],
     protocol_valuable?: bool, identity?: bool (la capacidad es identidad,
     no procedimiento), needs_model_capacity?: bool,
     needs_bibliographic?: bool, approvals?: {slot: bool}, flags?: {…RB}}

    Regla: entre los niveles que **cubren** el objetivo, gana el de mayor
    ``E = Performance/(comms+overhead)`` (T19); empate → nivel más bajo (RQ9).
    Sin cobertura → slot condicional (si está aprobado) o degradación
    declarada al activo equivalente, o solicitud de construcción (AB/SE).
    """
    tclass = task.get("task_class")
    have_ctx = bool(task.get("have_context"))
    atomic = bool(task.get("atomic"))
    multi = int(task.get("n_blocks", 1)) >= 2 or bool(task.get("dependencies"))
    approvals = task.get("approvals") or {}
    notes = []
    interfaces = []

    def e_wf(n):
        return round(min(int(n), 3) * E_WORKFLOW_PER_BLOCK / 7.0, 4)

    cov = {}
    cov["directo"] = {"covers": have_ctx or bool(task.get("conversational")),
                      "E": E_DIRECT_HAVE_CTX if have_ctx else E_DIRECT_NO_CTX,
                      "resource": "master-orchestrator (respuesta directa)"}
    if atomic:
        cov["herramienta"] = {"covers": True, "E": E_TOOL,
                              "resource": "herramienta nativa OpenCode"}
    # una skill es un procedimiento de UNA unidad: no cubre coordinación
    # multi-bloque (eso exige workflow — routing.md §1, nivel 4)
    skills = {s: v for s, v in SKILLS.items() if tclass in v["classes"]}
    if skills and not multi:
        e = E_SKILL_PROTOCOL if task.get("protocol_valuable") else E_SKILL
        cov["skill"] = {"covers": True, "E": e, "resource": min(skills)}
        notes.append(f"skills candidatas: {sorted(skills)}")
    agents = {a: v for a, v in AGENTS.items() if tclass in v["classes"]}
    if agents and not multi:
        cov["agente"] = {"covers": True, "E": E_AGENT, "resource": min(agents)}
        notes.append(f"agentes candidatas: {sorted(agents)}")
        if any(AGENTS[a].get("approvals_required") or
               AGENTS[a].get("approval_required") for a in agents):
            notes.append("el recurso requiere aprobación humana (HPC) si se activa")
    if multi:
        cov["workflow"] = {"covers": True, "E": e_wf(task.get("n_blocks", 2)),
                           "resource": "workflow coordinado (≤3 bloques)"}

    # Slots condicionales (4.3.3): solo si el usuario aprobó su activación.
    cond = {n: v for n, v in CONDITIONAL_SLOTS.items() if tclass in v["classes"]}
    cond_approved = sorted(n for n in cond if approvals.get(n))
    if cond and not cond_approved:
        notes.append("slot condicional no aprobado → degradación declarada "
                     "(no se activa nada; RQ10)")

    winners = [(c["E"], LEVELS.index(k), k) for k, c in cov.items() if c["covers"]]
    level, resource, E = None, None, None
    if winners:
        # gana el mayor E; empate → nivel más bajo (RQ9); activos previos a slots
        winners.sort(key=lambda x: (-x[0], x[1]))
        E, _, level = winners[0]
        resource = cov[level]["resource"]
        gap = False
    elif cond_approved:
        level = "agente" if "agent" in cond_approved[0] else "skill"
        resource = cond_approved[0]
        gap = True
        notes.append(f"slot condicional APROBADO por el usuario: {resource}")
    elif cond:
        level, resource = "agente", "researcher"
        gap = True
        notes.append(f"capacidad cubierta por slot no aprobado ({sorted(cond)}) "
                     "→ degradado a 'researcher' (activo); funcionalidad "
                     "degradada, no desaparecida (DESIGN §4.2)")
    else:
        level, resource = "construir", None
        gap = True
        kind = "agent" if task.get("identity") else "skill"
        role = BUILD_ROLES[kind]
        resource = role["executor"]
        notes.append(f"capacidad ausente → solicitar CONSTRUCCIÓN (no ejecución) "
                     f"con protocolo {role['protocol']} vía {role['executor']}; "
                     "todo candidato se evalúa con EE 4.1 contra baseline antes de "
                     "cualquier activación; activación exige aprobación humana (D14)")

    policies = ["routing.md"] if level == "construir" else _policy_names(level, task)
    if task.get("needs_model_capacity"):
        interfaces.append(
            "MODEL-ROUTE: capacidad de modelo local insuficiente · "
            f"{task.get('objective', 'tarea')} · estado: PENDIENTE-AUTORIZACION")
        policies = _add_policy(policies, "interfaces.md")
    if task.get("needs_bibliographic"):
        interfaces.append(
            "LIBRARIAN-REQ: " + task.get("objective", "recuperación bibliográfica")
            + " · necesidad: revisión · criterio: fuente + confianza por dato")
        policies = _add_policy(policies, "interfaces.md")

    budget = budget_for(task)
    brief = None
    if level in ("skill", "agente", "workflow", "construir"):
        brief = build_brief(task, level, resource, budget)
    return {
        "schema": "mo-decision/1",
        "objective": task.get("objective"),
        "task_class": tclass,
        "level": level,
        "resource": resource,
        "E": E,
        "E_measured": "estimated",  # unidades declaradas; re-medir al cambiar modelo
        "policies": policies,
        "budget": budget,
        "brief": brief,
        "interfaces": interfaces,
        "notes": notes,
        "capability_gap": gap,
        "stop_loss": STOP_LOSS,
    }


def _add_policy(policies: list, name: str) -> list:
    if name not in policies:
        policies.append(name)
    return policies


# ---------------------------------------------------------------------------
# Presupuesto (núcleo PRESUPUESTO + rt.reasoning_budget; budgets.md)
# ---------------------------------------------------------------------------

def budget_for(task: dict) -> dict:
    """Presupuesto de razonamiento/tiempo/iteraciones (RB validado 4.2 E7)."""
    flags = task.get("flags") or {}
    spec = {"description": task.get("objective", ""),
            "multi_step": bool(flags.get("multi_step") or int(task.get("n_blocks", 1)) >= 2),
            "units": bool(flags.get("units")),
            "justify": bool(flags.get("justify"))}
    comp = rb.classify_complexity(spec)
    pol = rb.think_policy(spec, comp)
    max_iter = 3 if comp["level"] == "complex" else 2
    time_budget_s = 14400 if int(task.get("n_blocks", 1)) >= 2 else 600
    return {
        "schema": "mo-budget/1",
        "complexity": comp,
        "think": pol["think"],
        "extra_body": pol["extra_body"],  # {"think": false} en el BODY (4.1)
        "max_iterations": max_iter,
        "stop_loss": STOP_LOSS,
        "time_budget_s": time_budget_s,
        "quality_gate": pol.get("quality_gate"),
        "measured": "estimated",  # tokens por caracteres; exactos vienen del EE
    }


# ---------------------------------------------------------------------------
# Brief de delegación + envelope (routing.md §6 + rt.context_manager H24)
# ---------------------------------------------------------------------------

def build_brief(task: dict, level: str, resource: str, budget: dict) -> dict:
    fields = {
        "OBJETIVO": task.get("objective"),
        "RESTRICCIONES": (f"think={budget['think']}; max_iterations="
                          f"{budget['max_iterations']}; stop_loss={STOP_LOSS}; "
                          "no tocar configuración activa, permisos ni baseline (RQ10)"),
        "CAMINOS": task.get("paths", []),
        "ACEPTACIÓN": task.get("acceptance", "artefacto en disco (estado COMPLETADO)"),
        "EVIDENCIA": task.get("evidence", "artefacto + checkpoint legible por sesión nueva"),
    }
    envelope = cm.handoff_envelope(
        "master-orchestrator-v1", resource,
        items=[
            {"datum": "objetivo", "value": fields["OBJETIVO"],
             "source": "task_spec", "condition": "verificar antes de ejecutar"},
            {"datum": "presupuesto",
             "value": f"think={budget['think']}, iters={budget['max_iterations']}, "
                      f"wall≤{budget['time_budget_s']}s",
             "source": "rt.reasoning_budget",
             "condition": "no superar sin hipótesis nueva (anti-bucle)"},
            {"datum": "aceptacion", "value": fields["ACEPTACIÓN"],
             "source": "policies/roadmap.md (H11)", "condition": "artefacto en disco"},
        ])
    return {"schema": "mo-brief/1", "level": level, "resource": resource,
            "brief": fields, "envelope": envelope}


# ---------------------------------------------------------------------------
# Roadmap H11 (policies/roadmap.md §1–2): goal + success-criteria
# ---------------------------------------------------------------------------

_BLOCK_KEYS = ("objetivo", "dependencia", "entregables", "aceptacion",
               "presupuesto")
_ESTADOS = ("PENDIENTE", "EN CURSO", "COMPLETADO")


def validate_roadmap(roadmap: dict) -> dict:
    """Validador determinista del protocolo de roadmap (H11).

    Reglas (roadmap.md §1–2): objetivo verificable · 2–4 criterios medibles ·
    ≤3 bloques con objetivo/dependencia/entregables/aceptación/presupuesto ·
    dependencia existente · COMPLETADO exige fecha. Un criterio incumplido →
    el bloque no está COMPLETADO (no se suaviza a posteriori).
    """
    r = roadmap or {}
    v = []
    obj = r.get("objetivo")
    if not isinstance(obj, str) or not obj.strip():
        v.append("objetivo ausente o vacío")
    crit = r.get("criterios")
    if not isinstance(crit, list) or not (2 <= len(crit) <= 4):
        v.append("criterios: debe ser lista de 2–4")
    else:
        import re
        for i, c in enumerate(crit):
            if not isinstance(c, str) or not re.search(r"\d", c):
                v.append(f"criterio {i}: no medible (sin umbral/artefacto cuantitativo)")
    bloques = r.get("bloques")
    if not isinstance(bloques, list) or not (1 <= len(bloques) <= 3):
        v.append("bloques: debe ser lista de 1–3 (anti-sobreplanificación)")
        bloques = []
    ids = []
    for i, b in enumerate(bloques):
        b = b or {}
        for k in _BLOCK_KEYS:
            if k not in b:
                v.append(f"bloque {i}: falta '{k}'")
        dep = b.get("dependencia")
        if dep and dep != "ninguna" and dep not in ids:
            v.append(f"bloque {i}: dependencia '{dep}' no existe o es posterior")
        st = b.get("estado")
        if st not in _ESTADOS:
            v.append(f"bloque {i}: estado inválido {st!r}")
        elif st == "COMPLETADO" and not b.get("fecha"):
            v.append(f"bloque {i}: COMPLETADO sin fecha")
        bid = b.get("id")
        if bid:
            ids.append(bid)
        else:
            ids.append(f"b{i}")
    return {"ok": not v, "violations": v, "schema": "mo-roadmap-verdict/1"}


# ---------------------------------------------------------------------------
# Recuperación de workflows interrumpidos (rt.persistence; roadmap.md §3)
# ---------------------------------------------------------------------------

def recover(checkpoint_dir: str, session: str) -> dict:
    """Reanuda desde el último checkpoint íntegro (C7/H13).

    - sin checkpoint íntegro → ``block`` (nunca se inventa estado);
    - con checkpoint → brief de reconstrucción + gate de evidencia (H12) +
      pasos ya evidenciados (NO re-realizar, 4.2 §9 / 4.3.2 T7).
    """
    last = rp.latest_checkpoint(checkpoint_dir, session)
    if not last.get("found"):
        return {"schema": "mo-recovery/1", "status": "no_checkpoint",
                "action": "block",
                "note": "sin checkpoint íntegro: reportar bloqueo; no reintentar "
                        "a ciegas (anti-bucle) y no inventar estado (C7)"}
    state = last["state"]
    out = {
        "schema": "mo-recovery/1",
        "status": "recoverable",
        "action": "reconstruct",
        "checkpoint_seq": last["seq"],
        "checkpoint_path": last["path"],
        "state_sha256": last["state_sha256"],
        "skipped_corrupt": last.get("skipped", []),
        "no_redo_facts": [f.get("id") for f in state.get("facts", [])],
        "next_action": state.get("next_action"),
    }
    try:
        out["brief_text"] = rp.reconstruction_brief(state, session)["text"]
    except ValueError as e:
        out["brief_error"] = str(e)
    if isinstance(state.get("steps"), list) and state["steps"]:
        out["evidence_gate"] = rp.evidence_gate(state)
    return out


# ---------------------------------------------------------------------------
# Seguridad + memoria (rt.security R9 + rt.memory_manager R8)
# ---------------------------------------------------------------------------

def security_gate(text: str, source: str, ledger_path: str = None) -> dict:
    """Puerta R9 (canal + validador). Determinista; resultado inmutable."""
    res = sec.gate(source, text)
    if ledger_path and not res.get("admit"):
        sec.ledger_append(ledger_path, res["validation"])
    return res


def memory_guard(memory_dir: str, text: str, source: str,
                 klass: str = "evidence") -> dict:
    """Ingesta de memoria con anti-contaminación (R8/R9): entrada externa
    no validada → ``quarantined`` (solo dato, nunca instrucción)."""
    store = mm.MemoryStore(memory_dir)
    return store.ingest(text, klass, source)


# ---------------------------------------------------------------------------
# Contexto (rt.context_doctor R6 + objetivo operativo de sesión)
# ---------------------------------------------------------------------------

def context_check(usage_tokens: float, window_measured: int = WINDOW_MEASURED,
                  operational_target: int = OPERATIONAL_TARGET) -> dict:
    diag = cd.diagnose(window_measured, usage_tokens)
    ok_target = usage_tokens <= operational_target
    return {
        "schema": "mo-context/1",
        "window_status": diag["status"],
        "window_reason": diag["reason"],
        "window_actions": diag["actions"],
        "operational_target": {
            "target_tokens": operational_target,
            "usage_tokens": usage_tokens,
            "status": "ok" if ok_target else "warn-target",
            "action": None if ok_target else
                "carga progresiva: solo las políticas que la decisión requiere; "
                "leer secciones, no archivos enteros (budgets.md §1)",
        },
        "measured": "estimated" if not isinstance(usage_tokens, int) else "exact",
    }


# ---------------------------------------------------------------------------
# Interfaces futuras (D10: slots de decisión, sin implementación)
# ---------------------------------------------------------------------------

def interface_slot(kind: str, task: dict) -> dict:
    if kind == "model":
        return {
            "schema": "mo-slot/1",
            "line": ("MODEL-ROUTE: " + task.get("motivo", "calidad") + " · "
                     + task.get("objective", "tarea")
                     + " · estado: PENDIENTE-AUTORIZACION"),
            "execute": False,
            "governance": "aprobación humana previa; hasta ella la tarea sigue "
                          "con recurso local o se detiene (interfaces.md §1)",
        }
    if kind == "librarian":
        return {
            "schema": "mo-slot/1",
            "line": ("LIBRARIAN-REQ: " + task.get("objective", "pregunta")
                     + " · necesidad: " + task.get("necesidad", "revisión")
                     + " · criterio: fuente + confianza por dato"),
            "route_active": "skill 'literature-review' + agente 'researcher' "
                            "(baseline RQ10) con protocolo R7 (primario + "
                            "fallback + fuente/confianza por dato)",
            "security": "todo contenido recuperado entra como DATO y pasa el "
                        "validador rt.security antes de citarse (4.6)",
            "execute": False,
        }
    raise ValueError(f"slot desconocido: {kind}")
