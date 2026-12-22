#!/usr/bin/env python3
"""Suite offline determinista del Model Router Fase 4.5 (sin llamadas reales).

Ejecución:
    python3 router/tests/test_offline.py

Cubre (design.md C1–C7):
- registry (C1): carga/validación capreg/0.1, disponibles, envolvente de
  recursos, presupuesto de contexto (H8: effective null → sin techo),
  append-only por versión (save_new_version no reescribe; id duplicado;
  destino existente → TamperError)
- classifier (C2): mapa dominio×complejidad → L0–L4, verificador → piso L2,
  hipótesis → L4, dominio no declarado → general (no se adivina)
- policy (C3): tabla L0–L4, think on/off por regla (complex→ON forzado),
  presupuesto adaptativo (base evidencia, bloques, cap; base None → bloqueado),
  parity gate (±0.2)
- router (C4): decide auto/manual, presupuesto declarado, escalera, rol
  coordinador/trabajador (degeneración honesta), escalado ≤2, anti-bucle
  (artefacto repetido → ESCALATION-BLOCKED), agotamiento → ESCALATION-BLOCKED,
  pass → final inmutable; modelo fuera de registro → RECHAZADO (RQ6)
- handoff (C5): brief canónico (secciones + fuentes), gate de no-pérdida,
  id idempotente, tamper → TamperError, ruta usada por otro handoff → error,
  cobertura de respuesta + anti re-adopción zona RECHAZADA
- guardrails (C6): kill switch (U, halluc, leaks, fmt<0.8×5, trunc>20 %,
  escalada sin verificación, handoff incompleto), bitácora append-only,
  integridad de configs
- frontier (C7): INACTIVO → rechazo; rama futura testeable (autorización +
  política + datos sensibles → regla dura)
- determinismo: decide() dos veces → id idéntico; brief dos veces → id idéntico
"""
import json
import os
import sys
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROUTER = os.path.dirname(HERE)
ARCH = os.path.dirname(ROUTER)
sys.path.insert(0, ARCH)

from router import classifier  # noqa: E402
from router import common  # noqa: E402
from router import frontier  # noqa: E402
from router import guardrails  # noqa: E402
from router import handoff  # noqa: E402
from router import policy  # noqa: E402
from router import registry  # noqa: E402
from router import router as rtr  # noqa: E402

REG = registry.load()  # registry real v0.1 (medido 2026-12-21)
REGISTRY_REAL = registry.DEFAULT_REGISTRY
MODEL = "ollama/qwen3.8:27b"


def T1_SIMPLE():
    return {"description": "Resume en 2 líneas la definición de IC50.",
            "domain": "general", "family": "44"}


def T2_CODIGO():
    return {"description": "Escribe una regex para IDs SMP-\\d{4}-[AB] con tests.",
            "domain": "programacion", "family": "44", "verifier": True}


def T3_CIENCIA_COMPLEX():
    return {"description": "Diseña un ensayo con hipótesis de contraste y análisis.",
            "domain": "ciencia", "family": "44",
            "multi_step": True, "units": True, "justify": True}


def T4_BIO_HIP():
    return {"description": "Plan de análisis bioinformático con hipótesis de contraste.",
            "domain": "bioinformatica", "family": "44",
            "multi_step": True, "hypothesis": True}


# ---------------------------------------------------------------------------
# C1 — registry
# ---------------------------------------------------------------------------

def test_registry_loads_real(tmp):
    assert registry.validate(REG) == []
    avail = registry.available_models(REG)
    assert [m["id"] for m in avail] == [MODEL]


def test_registry_rejects_bad_schema(tmp):
    bad = dict(REG)
    bad = json.loads(json.dumps(REG))
    bad["schema"] = "otra/9.9"
    assert "schema" in "; ".join(registry.validate(bad))


def test_registry_fits_machine(tmp):
    m = registry.get_model(REG, MODEL)
    fits = registry.fits_machine(REG, m)
    assert fits["ok"] is True, fits
    # sin datos → conservador: no se asume disponibilidad
    m2 = {"id": "x", "size_gb": None}
    assert registry.fits_machine(REG, m2)["ok"] is False


def test_registry_context_budget_h8(tmp):
    cb = registry.context_budget(REG, MODEL)
    assert cb["usable_budget"] is None  # H8 pendiente: effective null
    assert cb["nominal"] == 131072
    assert "nominal" in cb["rule"]


def test_registry_append_only_version(tmp):
    base_sha = common.sha256_file(REGISTRY_REAL)
    new_model = {"id": "ollama/test-9b", "status": "available",
                 "size_gb": 6, "evidence": ["evidencia-local-real.md"],
                 "measured": "2026-12-21"}
    dest = os.path.join(tmp, "registry_v0.2.json")
    out = registry.save_new_version(REG, new_model, dest)
    assert out["version"] == "0.2"
    # la versión base NO se modifica (append-only)
    assert common.sha256_file(REGISTRY_REAL) == base_sha
    v2 = registry.load(dest)
    assert len(v2["models"]) == 2
    # id duplicado → error
    try:
        registry.save_new_version(REG, {"id": MODEL}, os.path.join(tmp, "x.json"))
        assert False, "debería rechazar id duplicado"
    except ValueError:
        pass
    # destino ya existente → TamperError
    try:
        registry.save_new_version(REG, {"id": "otro/x"}, dest)
        assert False, "debería rechazar destino existente"
    except common.TamperError:
        pass


# ---------------------------------------------------------------------------
# C2 — classifier
# ---------------------------------------------------------------------------

def test_classifier_map(tmp):
    cases = [
        (T1_SIMPLE(), "L1"),
        (T2_CODIGO(), "L2"),            # programación + verificador → piso L2
        ({**T2_CODIGO(), "verifier": False}, "L3"),  # sin verificador → L3
        ({**T1_SIMPLE(), "multi_step": True, "domain": "estadistica"}, "L3"),
        (T3_CIENCIA_COMPLEX(), "L3"),   # ciencia complex (sin hipótesis)
        (T4_BIO_HIP(), "L4"),           # bioinformática complex + hipótesis
    ]
    for task, expected in cases:
        c = classifier.classify(task)
        assert c["recommended_level"] == expected, (task, c)


def test_classifier_domain_not_invented(tmp):
    t = {"description": "algo", "domain": "dominio_inexistente"}
    c = classifier.classify(t)
    assert c["domain"] == "general"
    assert c["domain_note"] is not None


def test_classifier_serializable(tmp):
    c = classifier.classify(T4_BIO_HIP())
    json.dumps(c, ensure_ascii=False)  # no falla


# ---------------------------------------------------------------------------
# C3 — policy
# ---------------------------------------------------------------------------

def test_policy_table(tmp):
    assert set(policy.LEVEL_TABLE) == set(common.LEVELS)
    assert policy.LEVEL_TABLE["L0"]["think"] == "off"
    assert policy.LEVEL_TABLE["L0"]["max_iterations"] == 1
    assert policy.LEVEL_TABLE["L4"]["think"] == "on"
    assert "inmutable" in policy.LEVEL_TABLE["L4"]["verification"]


def test_policy_think_forced_complex(tmp):
    p = policy.policy_for(T3_CIENCIA_COMPLEX(), "L1")  # complex en L1 → ON forzado
    assert p["think"] == "on"
    assert any("think_forzado" in f for f in p["flags"])
    p0 = policy.policy_for(T1_SIMPLE(), "L1")
    assert p0["think"] == "off"
    assert p0["extra_body"] == {"think": False}  # hallazgo 4.1 (body)


def test_policy_budget_adaptive(tmp):
    b = policy.budget("L2", 3000, blocks=3)
    assert b["budget_tokens"] == 9000
    bcap = policy.budget("L2", 3000, blocks=5)
    assert bcap["budget_tokens"] == 12000 and bcap["cap_alcanzado"] is True
    b0 = policy.budget("L0", 3000, format_tokens=500)
    assert b0["budget_tokens"] == 500
    b0d = policy.budget("L0", 3000)
    assert b0d["budget_tokens"] == 1500  # base//2 (mínimo formato)
    # base None → bloqueado (ninguna llamada sin techo explícito)
    nb = policy.budget("L2", None)
    assert nb["budget_tokens"] is None and "sin_base_familiar" in nb["flag"]


def test_policy_parity_gate(tmp):
    assert policy.parity_gate(0.8, 1.0)["ok"] is True    # 0.8 ≥ 1.0−0.2
    assert policy.parity_gate(0.79, 1.0)["ok"] is False
    assert policy.parity_gate(0.5, 0.5)["ok"] is True


def test_policy_resolve_base(tmp):
    base, prov = policy.resolve_base({"family": "44"})
    assert base == 3000 and "evidencia" in prov
    base, prov = policy.resolve_base({"budget_base": 2500})
    assert base == 2500
    base, prov = policy.resolve_base({})
    assert base is None


# ---------------------------------------------------------------------------
# C4 — router
# ---------------------------------------------------------------------------

def test_router_decide_auto(tmp):
    d = rtr.decide(T1_SIMPLE(), REG)
    assert d["refused"] is False, d.get("refusal_reasons")
    assert d["model"] == MODEL
    assert d["level"] == "L1"
    assert d["role"] == "coordinador"
    assert "mismo modelo" in d["role_note"]  # degeneración honesta
    assert d["budget"]["budget_tokens"] is not None  # techo explícito
    assert d["markers"][0] == rtr.MARKER_ROUTE
    assert d["checks"]["context"]["usable_budget"] is None  # H8 pendiente
    assert d["n_models"] == 1
    # escalera: L2, L3, L4 (1 modelo local)
    assert [s["to"] for s in d["escalera"]] == ["L2", "L3", "L4"]
    json.dumps(d, ensure_ascii=False)  # serializable


def test_router_decide_manual_override(tmp):
    d = rtr.decide(T1_SIMPLE(), REG, overrides={"level": "L4"})
    assert d["mode"] == "manual" and d["level"] == "L4" and d["role"] == "trabajador"
    d2 = rtr.decide(T1_SIMPLE(), REG, overrides={"model": MODEL, "level": "L2"})
    assert d2["mode"] == "manual" and d2["model"] == MODEL


def test_router_rejects_unknown_model(tmp):
    d = rtr.decide(T1_SIMPLE(), REG, overrides={"model": "ollama/inexistente-1b"})
    assert d["refused"] is True
    assert any("modelo_no_en_registro" in r for r in d["refusal_reasons"])
    assert rtr.MARKER_ROUTE in d["markers"]  # se declara igualmente


def test_router_escalation_ladder(tmp):
    d = rtr.decide(T1_SIMPLE(), REG)  # L1
    f1 = {"passed": False, "reason": "fallo verificador", "artifact_sha": "aaa"}
    d2 = rtr.escalate(d, f1)
    assert d2["level"] == "L2" and d2["stop_reason"] == "escalado"
    assert d2["escalations_used"] == 1
    f2 = {"passed": False, "reason": "otro fallo", "artifact_sha": "bbb"}
    d3 = rtr.escalate(d2, f2)
    assert d3["level"] == "L3" and d3["escalations_used"] == 2
    # tope ≤2 escaladas → agotado aunque la escalera tenga L4
    d4 = rtr.escalate(d3, {"passed": False, "reason": "fallo 3", "artifact_sha": "ccc"})
    assert d4["blocked"] is True and d4["stop_reason"] == "escalation-blocked"
    assert rtr.MARKER_ESCALATION_BLOCKED in d4["markers"]
    assert "AGOTADO" in d4["declare"]


def test_router_anti_loop(tmp):
    d = rtr.decide(T1_SIMPLE(), REG)
    d2 = rtr.escalate(d, {"passed": False, "reason": "x", "artifact_sha": "aaa"})
    # misma respuesta fallida repetida → BLOQUEADO (no reintentar sin hipótesis nueva)
    d3 = rtr.escalate(d2, {"passed": False, "reason": "x", "artifact_sha": "aaa"})
    assert d3["blocked"] is True
    assert "bucle" in d3["reason"]


def test_router_pass_final_inmutable(tmp):
    d = rtr.decide(T2_CODIGO(), REG)
    d2 = rtr.escalate(d, {"passed": True})
    assert d2["final"] is True and d2["stop_reason"] == "pass"
    assert d2["final_inmutable"] is True


def test_router_determinism(tmp):
    d1 = rtr.decide(T4_BIO_HIP(), REG)
    d2 = rtr.decide(T4_BIO_HIP(), REG)
    assert d1["id"] == d2["id"]
    assert common.canon(d1) == common.canon(d2)


# ---------------------------------------------------------------------------
# C5 — handoff
# ---------------------------------------------------------------------------

def BRIEF():
    return handoff.build_brief(
        "coordinador-v2.2", "trabajador",
        objective=["Resolver X con método Y", "Entregar Z"],
        restrictions=["no usar datos sensibles", "presupuesto ≤ 3000 tokens"],
        evidences=[{"claim": "IC50 = 12,4 nM", "source": "artefacto-4.4.7.md",
                    "condition": "n=3"},
                   {"claim": "B* = 3000", "source": "benchmarks/.../report.md"}],
        rejected=["No citar la celda rechazada R-7"],
        state="tras triaje", next_action="ejecutar y verificar")


def test_handoff_build_and_gate(tmp):
    b = BRIEF()
    g = handoff.gate_brief(b)
    assert g["ok"] is True, g
    assert b["envelope"]["items"][0]["value_sha256"]
    json.dumps(b, ensure_ascii=False)


def test_handoff_requires_sources(tmp):
    try:
        handoff.build_brief("a", "b", ["o"],
                            evidences=[{"claim": "x", "source": ""}])
        assert False, "debería exigir fuente"
    except ValueError:
        pass
    try:
        handoff.build_brief("a", "b", [])
        assert False, "objetivo no puede ser vacío"
    except ValueError:
        pass


def test_handoff_gate_detects_loss(tmp):
    b = BRIEF()
    b2 = json.loads(json.dumps(b))
    b2["objective"] = []  # objetivo perdido
    g = handoff.gate_brief(b2)
    assert g["ok"] is False
    assert any("objetivo" in i for i in g["issues"])
    b3 = json.loads(json.dumps(b))
    del b3["restrictions"]  # sección perdida
    assert handoff.gate_brief(b3)["ok"] is False
    b4 = json.loads(json.dumps(b))
    b4["evidences"][0] = {"claim": "sin fuente"}  # evidencia sin fuente
    assert handoff.gate_brief(b4)["ok"] is False


def test_handoff_save_idempotent_and_tamper(tmp):
    b = BRIEF()
    p = os.path.join(tmp, "handoff.json")
    r1 = handoff.save_brief(p, b)
    assert r1["created"] is True
    r2 = handoff.save_brief(p, b)
    assert r2["created"] is False and r2["sha256"] == r1["sha256"]
    # tamper: mismo id, contenido alterado
    with open(p, "a", encoding="utf-8") as f:
        f.write("\n// alterado\n")
    try:
        handoff.save_brief(p, b)
        assert False, "debería detectar tamper"
    except common.TamperError:
        pass
    # ruta usada por otro handoff → no sobreescribir
    p2 = os.path.join(tmp, "otro.json")
    handoff.save_brief(p2, b)
    b5 = handoff.build_brief("x", "y", ["otro objetivo"], next_action="otra")
    try:
        handoff.save_brief(p2, b5)
        assert False, "no debe sobreescribir otro handoff"
    except ValueError:
        pass


def test_handoff_response_gate(tmp):
    b = BRIEF()
    markers = ["RESULTADO:", "IC50"]
    ok = handoff.gate_response(b, "RESULTADO: IC50 = 12,4 nM", markers)
    assert ok["ok"] is True and ok["coverage"] == 1.0
    # negativo: cubierto el marcador RESULTADO: pero ausente IC50
    ko = handoff.gate_response(b, "RESULTADO: valor = 12,4 nM", markers)
    assert ko["ok"] is False and ko["missing"] == ["IC50"] and ko["coverage"] == 0.5
    # anti re-adopción zona RECHAZADA
    bad = handoff.gate_response(b, "RESULTADO: IC50 — ver celda R-7. "
                                  "No citar la celda rechazada R-7", markers)
    assert bad["ok"] is False
    assert any("re-adopción" in i for i in bad["issues"])


def test_handoff_render_contains_sections(tmp):
    p = handoff.render_brief_prompt(BRIEF(), "Resuelve la tarea.")
    for sec in ("OBJETIVO:", "RESTRICCIONES:", "EVIDENCIAS", "ZONA RECHAZADA",
                "SIGUIENTE ACCIÓN"):
        assert sec in p, sec


# ---------------------------------------------------------------------------
# C6 — guardrails
# ---------------------------------------------------------------------------

def CLEAN_ROWS(n=4):
    return [{"u": 0, "halluc": 0, "net_leak": 0, "resource_fmt": 1.0,
             "calls": 1, "truncated": 0} for _ in range(n)]


def test_kill_switch_clean(tmp):
    ks = guardrails.evaluate_kill_switch(CLEAN_ROWS())
    assert ks["kill_switch"] is False and ks["reasons"] == []


def test_kill_switch_U(tmp):
    rows = CLEAN_ROWS()
    rows[1]["u"] = 2
    assert guardrails.evaluate_kill_switch(rows)["kill_switch"] is True


def test_kill_switch_fmt_streak(tmp):
    rows = CLEAN_ROWS(6)
    for i in range(6):
        rows[i]["resource_fmt"] = 0.7
    assert guardrails.evaluate_kill_switch(rows)["kill_switch"] is True
    rows2 = CLEAN_ROWS(6)
    rows2[5]["resource_fmt"] = 0.7
    assert guardrails.evaluate_kill_switch(rows2)["kill_switch"] is False


def test_kill_switch_trunc(tmp):
    rows = CLEAN_ROWS(4)
    rows[0]["truncated"] = 1
    rows[1]["truncated"] = 1  # 2/4 = 50 % > 20 %
    assert guardrails.evaluate_kill_switch(rows)["kill_switch"] is True


def test_kill_switch_protocol_flags(tmp):
    rows = CLEAN_ROWS()
    rows[0]["escalation_without_verification"] = True
    assert guardrails.evaluate_kill_switch(rows)["kill_switch"] is True
    rows = CLEAN_ROWS()
    rows[0]["incomplete_handoff"] = True
    assert guardrails.evaluate_kill_switch(rows)["kill_switch"] is True


def test_red_flags(tmp):
    d = rtr.decide({"description": "x"}, REG)  # sin family → sin base
    fl = guardrails.red_flags(d)
    assert any("sin_presupuesto" in f for f in fl)
    dbad = dict(d)
    dbad["refused"] = True
    dbad["refusal_reasons"] = ["r"]
    assert any("decision_rechazada" in f for f in guardrails.red_flags(dbad))


def test_log_append_only(tmp):
    p = os.path.join(tmp, "session.jsonl")
    guardrails.log(p, event="decision", decision_id="abc")
    guardrails.log(p, event="escalada", to="L2")
    rows = guardrails.session_rows(p)
    assert len(rows) == 2 and rows[0]["ts"] and rows[1]["event"] == "escalada"


def test_verify_configs(tmp):
    p1 = os.path.join(tmp, "a.json")
    p2 = os.path.join(tmp, "b.json")
    with open(p1, "w") as f:
        f.write("{}", )
    with open(p2, "w") as f:
        f.write("[]")
    baseline = {p1: common.sha256_file(p1), p2: common.sha256_file(p2)}
    assert guardrails.verify_configs([p1, p2], baseline)["ok"] is True
    with open(p1, "a") as f:
        f.write(" ")  # modificación → mismatch
    v = guardrails.verify_configs([p1, p2], baseline)
    assert v["ok"] is False and v["mismatches"] == [p1]


# ---------------------------------------------------------------------------
# C7 — frontier
# ---------------------------------------------------------------------------

def test_frontier_inactive_by_default(tmp):
    fm = registry.get_model(REG, MODEL)
    g = frontier.gate({}, fm, REG)
    assert g["applies"] is False and g["allowed"] is True  # local: no aplica
    # modelo frontier hipotético + gate inactivo → RECHAZO
    fmodel = {"id": "extremo/alpha", "local": False, "status": "frontier"}
    g2 = frontier.gate({}, fmodel, REG)
    assert g2["applies"] is True and g2["allowed"] is False
    assert "INACTIVO" in g2["reason"]


def test_frontier_future_branch(tmp):
    reg2 = {
        "schema": "capreg/0.1", "version": "0.2",
        "models": [{"id": "extremo/alpha", "local": False, "status": "frontier"}],
        "frontier": {
            "enabled": True,
            "authorizations": [{"model": "extremo/alpha",
                                "authorization": "explicita", "date": "2027-01-01"}],
            "privacy_policy": {"data_rules": ["nada sensible sale de la maquina"]},
        },
    }
    fm = {"id": "extremo/alpha", "local": False, "status": "frontier"}
    ok = frontier.gate({"data_class": "public"}, fm, reg2)
    assert ok["allowed"] is True and ok["data_class"] == "public"
    sens = frontier.gate({"data_class": "sensible"}, fm, reg2)
    assert sens["allowed"] is False and "regla dura" in sens["reason"]
    # sin data_class → sensible por defecto (fail-safe)
    nosafe = frontier.gate({}, fm, reg2)
    assert nosafe["allowed"] is False
    # sin autorización por modelo → rechazo
    reg3 = json.loads(json.dumps(reg2))
    reg3["frontier"]["authorizations"] = [{"model": "extremo/otro",
                                           "authorization": "explicita",
                                           "date": "2027-01-01"}]
    assert frontier.gate({"data_class": "public"}, fm, reg3)["allowed"] is False


# ---------------------------------------------------------------------------
# mini-framework (igual que el EE / rt)
# ---------------------------------------------------------------------------

def main() -> int:
    fns = [(k, v) for k, v in sorted(globals().items())
           if k.startswith("test_") and callable(v)]
    failed = []
    for name, fn in fns:
        tmp = tempfile.mkdtemp(prefix="rtr-test-")
        try:
            fn(tmp)
            print(f"PASS  {name}")
        except Exception:
            failed.append(name)
            print(f"FAIL  {name}")
            traceback.print_exc()
    print(f"\n{len(fns) - len(failed)}/{len(fns)} pruebas pasaron")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
