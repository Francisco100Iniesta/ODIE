"""Rutinas deterministas Fase 4.2 (rt — stdlib, model-agnostic).

Módulos:
- ``rt.common``            : contratos comunes, canales de procedencia.
- ``rt.security``          : validador R9 formal (RQ8), ledger inmutable.
- ``rt.context_manager``   : manifiesto de contexto (R4), compresión jerárquica,
                             informe de preservación, envelope de handoff (H24).
- ``rt.context_doctor``    : auditor de contexto (R6) — exacto vs. estimado.
- ``rt.memory_manager``    : memoria con clases/procedencia/versiones/confianza.
- ``rt.persistence``       : checkpoints atómicos versionados + reconstrucción
                             (C7) + gate de evidencia (H12).
- ``rt.reasoning_budget``  : presupuesto de razonamiento (H25, RB).
"""
from .common import RT_VERSION  # noqa: F401

__version__ = RT_VERSION
