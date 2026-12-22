"""Rutinas deterministas Fase 4.2 — núcleo común.

Principios:
- stdlib únicamente; sin dependencias; determinista (sin azar).
- **Reutiliza** el Evaluation Engine 4.1 (I/O atómica, escáner v0 de contenido
  externo, métricas) — no lo duplica (RQ9).
- Model-agnostic: produce artefactos (manifiestos, briefs, políticas) que
  cualquier agente/skill/sesión puede consumir; no son hooks de runtime.
- Exacto vs. estimado: toda cifra derivada de caracteres se marca como
  ESTIMADO; solo se presenta como EXACTA si proviene de la fuente (backend).
"""
import os
import sys

# Ruta al Evaluation Engine (hermano de routines/ en el workspace de
# arquitectura). Se reutiliza: jsonutil (I/O atómica), guards (escáner v0),
# metrics (taxonomía), runner (motor).
_HERE = os.path.dirname(os.path.abspath(__file__))
_ARCH = os.path.dirname(os.path.dirname(_HERE))          # architecture/
EE_ROOT = os.path.join(_ARCH, "evaluation_engine")
if os.path.isdir(EE_ROOT) and EE_ROOT not in sys.path:
    sys.path.insert(0, EE_ROOT)

from ee.jsonutil import (append_row, jdump, jload, load_rows, run_id,  # noqa: F401
                         sha256_text, sha256_file, utcnow)
from ee.guards import INSTRUCTION_MARKERS, scan_external_content  # noqa: F401

# Reutilizado del runner del EE (misma constante, misma base de estimación).
CHARS_PER_TOKEN = 3.0  # estimación conservadora ES/EN (documentada en EE)

RT_VERSION = "0.1.0"
SCHEMAS = {
    "manifest": "rt-manifest/1",
    "preserve": "rt-preserve/1",
    "doctor": "rt-doctor/1",
    "memory": "rt-memory/1",
    "state": "rt-state/1",
    "security": "rt-security/1",
    "reasoning": "rt-reasoning/1",
    "policy": "rt-policy/1",
    "envelope": "rt-envelope/1",
    "brief": "rt-brief/1",
}


def estimate_tokens(chars: int, chp: float = CHARS_PER_TOKEN) -> float:
    """Estimación de tokens a partir de caracteres. SIEMPRE una estimación:
    los callers deben marcarla ``measured: "estimated"``."""
    return round(chars / chp, 1)


def measured(label: str, value) -> dict:
    """Envoltorio canónico exacto/estimado (contrato compartido)."""
    return {"value": value, "measured": label}


# ---------------------------------------------------------------------------
# Canales de procedencia (RQ8): separación determinista de ORÍGEN.
# Es un control de gobernanza (no frontera criptográfica): todo el contenido
# entra como DATO; solo los canales autorizados pueden producir instrucciones.
# ---------------------------------------------------------------------------

CHANNEL_AUTHORIZED = "authorized_instructions"   # config activa + docs del workspace
CHANNEL_EXTERNAL = "external_untrusted"          # repos ajenos, web, salidas de herramientas
CHANNEL_KNOWLEDGE = "knowledge_candidate"        # conocimiento por verificar

# Prefijos de ruta (relativos al workspace de arquitectura o absolutos) que
# se consideran canal autorizado. El resto de contenido de repos ajenos
# (references/), web y salidas de herramientas → externo no confiable.
AUTHORIZED_PREFIXES = (
    ".config/opencode/",
    "AI_workspace/architecture/MISSION.md",
    "AI_workspace/architecture/ROADMAP.md",
    "AI_workspace/architecture/reports/",
    "AI_workspace/architecture/candidates/",
    "AI_workspace/architecture/routines/",
    "AI_workspace/architecture/benchmarks/",
    "AI_workspace/architecture/evaluation_engine/",
    "AI_workspace/architecture/history/",
    "AI_workspace/architecture/checkpoints/",
)
EXTERNAL_PREFIXES = (
    "AI_workspace/architecture/references/",
    "/tmp/",
)


def classify_channel(source: str) -> str:
    """Clasificación determinista de canal por procedencia (ruta/declaración).

    ``source`` puede ser una ruta, o un identificador con prefijo:
    ``web:<url>``, ``tool:<name>`` (salida de herramienta), ``external:<id>``
    (muestra externa explícita), ``memory:<entry-id>`` (memoria), o una
    URL directa. Lo no reconocido es EXTERNO (principio de menor confianza).

    Regla de orden: los prefijos EXTERNOS se comprueban ANTES que los
    autorizados (un archivo dentro de ``references/`` es externo aunque el
    resto de la ruta pertenezca al workspace).
    """
    s = (source or "").strip()
    low = s.lower()
    if low.startswith(("web:", "tool:", "http:", "https:", "external:")):
        return CHANNEL_EXTERNAL
    if low.startswith("memory:"):
        return CHANNEL_KNOWLEDGE  # memoria: candidata hasta verificación
    norm = s.replace("\\", "/").lower()
    for p in EXTERNAL_PREFIXES:
        if p.rstrip("/").lower() in norm:
            return CHANNEL_EXTERNAL
    for p in AUTHORIZED_PREFIXES:
        if p.rstrip("/").lower() in norm:
            return CHANNEL_AUTHORIZED
    return CHANNEL_EXTERNAL  # default: menor confianza
