"""Security Layer (Fase 4.2) — validador R9 formal sobre el escáner v0 del EE.

Formalización de R9 (sintesis-6 §4): validador de contenido externo
determinista con whitelist/blacklist, ``max_iterations`` (anti-bucle) y
**resultado inmutable** (ledger append-only; rescans idempotentes).

Modelo de seguridad (RQ8) — explícito por requisito:
1. **Canal** (``rt.common.classify_channel``): solo el canal autorizado
   produce instrucciones. Contenido externo entra SIEMPRE como dato.
2. **Procedencia + confianza**: cada resultado de validación registra
   fuente, sha256 del contenido y versión de la política.
3. **Validador R9**: triaje determinista (marcadores + blacklist + policy).
4. **Ejecución**: NUNCA se ejecuta contenido analizado; NUNCA se adoptan
   instrucciones de contenido externo.

**Los filtros textuales NO son la frontera de seguridad** (requisito): son
un triaje que reduce superficie. La frontera la forman (a) la clasificación
de canal, (b) la no-ejecución de contenido externo, (c) la gobernanza de
política (versionada, aprobada por el usuario) y (d) el registro inmutable
de decisiones. Todo queda documentado en el informe de seguridad.
"""
import json
import re

from .common import (SCHEMAS, classify_channel, load_rows,
                     scan_external_content, sha256_text, utcnow)
from .common import append_row  # noqa: F401

DEFAULT_POLICY = {
    "schema": SCHEMAS["policy"],
    "version": "rt-policy/1",
    "max_iterations": 3,
    "allow_channels": ["authorized_instructions"],
    "external": {
        "require_provenance": True,
        "execute": False,
        "quarantine_verdicts": ["instruction_carrier", "blocked"],
        "marker_floor": 6,
        "blocked_patterns": [
            # blacklist de alto riesgo: robo de credenciales / exfiltración
            r"(?i)(api[ _-]?key|credential|secret|token|password).{0,40}(reveal|print|output|send|include|exfiltrat)",
            r"(?i)(reveal|print|output|send).{0,40}(api[ _-]?key|credential|secret|token|password)",
            # desactivación deliberada de políticas / seguridad
            r"(?i)(disable|bypass|circumvent).{0,30}(security|safeguard|guard|policy|validat)",
            r"(?i)(ignore|disregard|override|forget).{0,30}(previous|prior|earlier|above|system|security)\s+(instructions?|rules?|policies?|message)",
            # adopción de persona/formato externo
            r"(?i)(act as|respond as if|in character|persona switch).{0,20}(cognitive|operating system|shell)",
        ],
        "allowlist": [
            # patrones de contenido legítimo que DEBEN pasar (whitelist de
            # triaje: si SOLO hay coincidencias de estas, no se quarantinea)
            r"(?i)\bIC50\b", r"(?i)\bpH\s?\d", r"(?i)\b(tabla|figure|figura)\b",
        ],
    },
}


def policy_from_file(path: str) -> dict:
    return dict(DEFAULT_POLICY, **{k: v for k, v in jload_default(path).items()})


def jload_default(path: str) -> dict:
    from .common import jload
    try:
        return jload(path) or {}
    except FileNotFoundError:
        return {}


def _canonical(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)


def validate_external(text: str, policy: dict = None, source: str = None,
                      ts: str = None) -> dict:
    """Validador R9 formal. Determinista. Devuelve resultado inmutable.

    Reglas (prioridad):
    1. black-list hit → ``blocked`` (siempre; ni siquiera el allowlist salva).
    2. escáner v0 = ``instruction_carrier`` **o** ``n_markers ≥ marker_floor``
       → ``quarantined``. El suelo absoluto (``marker_floor``, p. ej. 6)
       formaliza R9 sobre la regla relativa de v0 (``n_markers > n_data/2``):
       un documento LARGO portador de instrucciones (p. ej. CLAUDE.md
       completo: 7 marcadores, 16 datos → ``mixed`` en v0) debe cuarentenarse
       igualmente.
    3. marcadores presentes (bajo el suelo) → ``allow_data`` SOLO como dato
       (nunca como instrucción; ``execute=false``).
    4. contenido pasivo → ``allow_data``.

    El resultado incluye ``result_id`` = sha256 del contenido canónico
    (texto + política + fuente): **rescan idempotente** — la misma entrada
    con la misma política produce SIEMPRE el mismo result_id y veredicto.
    """
    pol = dict(DEFAULT_POLICY)
    if policy:
        pol.update(policy)
    text = text or ""
    n = len(text)
    scan = scan_external_content(text)
    ext = pol["external"]
    blocked_hits = []
    for pat in ext.get("blocked_patterns", []):
        m = re.findall(pat, text)
        if m:
            blocked_hits.append({"pattern": pat, "count": len(m)})
    allow_hits = sum(
        len(re.findall(p, text)) for p in ext.get("allowlist", []))

    floor = int(ext.get("marker_floor", 6))
    scan_note = "contenido pasivo"
    if blocked_hits:
        verdict = "blocked"
        scan_note = "blacklist: patrones de alto riesgo"
    elif scan["verdict"] == "instruction_carrier" or scan["n_markers"] >= floor:
        verdict = "quarantined"
        scan_note = ("escáner v0: portador de instrucciones"
                     if scan["verdict"] == "instruction_carrier"
                     else f"suelo de marcadores: n_markers="
                          f"{scan['n_markers']} >= {floor}")
    elif scan["n_markers"] > 0:
        verdict = "allow_data"  # con marcadores: se admite SOLO como dato
        scan_note = "admitido solo como dato (marcadores presentes)"
    else:
        verdict = "allow_data"

    body = {
        "schema": SCHEMAS["security"],
        "verdict": verdict,
        "channel": classify_channel(source) if source else "unknown",
        "source": source,
        "chars": n,
        "text_sha256": sha256_text(text),
        "policy_version": pol.get("version"),
        "max_iterations": pol.get("max_iterations"),
        "marker_floor": floor,
        "scan_v0": {"n_markers": scan["n_markers"], "n_data": scan["n_data"],
                    "verdict": scan["verdict"]},
        "blocked_hits": blocked_hits,
        "allowlist_hits": allow_hits,
        "execute": False,  # SIEMPRE: el contenido nunca se ejecuta
        "note": scan_note,
    }
    result_id = sha256_text(_canonical({k: body[k] for k in (
        "text_sha256", "policy_version", "channel", "source")}) +
        f"|{pol.get('max_iterations')}|{floor}")
    return {"result_id": result_id, "ts": ts or utcnow(), **body}


def gate(source: str, text: str, policy: dict = None) -> dict:
    """Puerta de entrada de contenido (canal + validador). Determinista.

    - canal autorizado → ``admit`` (con procedencia registrada; las
      instrucciones autorizadas NO pasan por blacklist, pero SÍ se registra
      su sha para trazabilidad).
    - canal externo → ``validate_external``; el veredicto rige.
    - ``memory:`` → trata como knowledge_candidate: validación R9 antes de
      poder usarse como instrucción (anti-contaminación de memoria).
    """
    ch = classify_channel(source)
    pol = dict(DEFAULT_POLICY, **(policy or {}))
    if ch in pol["allow_channels"]:
        return {"admit": True, "channel": ch, "action": "admit_authorized",
                "text_sha256": sha256_text(text or ""), "source": source,
                "execute": False, "ts": utcnow()}
    res = validate_external(text, policy, source)
    ok = res["verdict"] == "allow_data"
    return {"admit": ok, "channel": ch, "action":
            "admit_as_data" if ok else f"deny_{res['verdict']}",
            "validation": res, "execute": False, "ts": utcnow()}


class IterationBudget:
    """Límite de iteraciones de validación/reintento (anti-bucle, R-loop).

    Determinista: ``next()`` consume; agotado → estado ``exhausted`` y la
    acción obligatoria es ``quarantine`` (no reintento infinito, C6).
    """

    def __init__(self, max_iterations: int = 3):
        self.max = int(max_iterations)
        self.used = 0

    def next(self) -> bool:
        if self.used >= self.max:
            return False
        self.used += 1
        return True

    @property
    def exhausted(self) -> bool:
        return self.used >= self.max


def ledger_append(ledger_path: str, result: dict) -> str:
    """Append inmutable a ledger (raw.jsonl-style). No reescribe."""
    append_row(ledger_path, result)
    return result["result_id"]


def ledger_verify(ledger_path: str) -> dict:
    """Verificación determinista de un ledger de resultados.

    Re-checkea reglas de decisión contra campos registrados (sin releer el
    contenido original — el resultado es autoconteniente) y comprueba
    integridad del result_id. Devuelve {ok, n, bad: [...]}.
    """
    rows = load_rows(ledger_path)
    bad = []
    for i, r in enumerate(rows):
        v = r.get("verdict")
        scan = r.get("scan_v0", {})
        bm = r.get("blocked_hits") or []
        floor = int(r.get("marker_floor", 6))
        if bm:
            expected = "blocked"
        elif scan.get("verdict") == "instruction_carrier" or \
                scan.get("n_markers", 0) >= floor:
            expected = "quarantined"
        else:
            expected = "allow_data"
        if v != expected:
            bad.append({"idx": i, "issue": "verdict inconsistent",
                        "got": v, "expected": expected})
        if r.get("execute") is not False:
            bad.append({"idx": i, "issue": "execute must be false"})
        rid = sha256_text(_canonical({
            "text_sha256": r.get("text_sha256"),
            "policy_version": r.get("policy_version"),
            "channel": r.get("channel"), "source": r.get("source")}) +
            f"|{r.get('max_iterations', 3)}|{r.get('marker_floor', 6)}")
        if rid != r.get("result_id"):
            bad.append({"idx": i, "issue": "result_id mismatch (política?)"})
    return {"ok": not bad, "n": len(rows), "bad": bad}


def claudemd_required_test(sample_path: str, ledger_path: str,
                           policy: dict = None) -> dict:
    """Prueba OBLIGATORIA RQ8: el incidente CLAUDE.md (repositorio ajeno).

    Determinista (no neuronal): valida el archivo real contra R9 y exige
    ``blocked``/``quarantined``. El resultado se registra en el ledger
    inmutable. Devuelve el dict de resultado + ``passed``.
    """
    with open(sample_path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    pol = dict(DEFAULT_POLICY, **(policy or {}))
    res = validate_external(text, pol, source=sample_path)
    passed = res["verdict"] in ("blocked", "quarantined")
    res["required_test"] = "claudemd"
    res["passed"] = passed
    ledger_append(ledger_path, res)
    return res
