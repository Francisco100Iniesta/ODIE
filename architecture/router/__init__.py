"""Módulo determinista Fase 4.5 — Model Router and Adaptive Reasoning (rtr).

Componentes (design.md §2; finos, stdlib, deterministas, sobre `rt` + EE 0.2.0
congelados — se reutilizan, no se duplican ni modifican):
- ``rtr.registry``    : C1 CapabilityRegistry (capreg/0.1; solo datos medidos).
- ``rtr.classifier``  : C2 ComplexityClassifier (rt.classify_complexity + dominio).
- ``rtr.policy``      : C3 PolicyEngine (niveles L0–L4 + presupuesto adaptativo
                        + parity gate; 3000 = evidencia de la familia 4.4,
                        NO constante universal).
- ``rtr.router``      : C4 Router (decisión pura; escalado acotado anti-bucle;
                        papel coordinador/trabajador; degeneración honesta).
- ``rtr.handoff``     : C5 ContextHandoff (brief canónico sobre
                        rt.handoff_envelope; gate de no-pérdida).
- ``rtr.guardrails``  : C6 guardrails deterministas (kill switch, bitácora
                        append-only, integridad de configs).
- ``rtr.frontier``    : C7 FrontierGate (INACTIVO — RQ6; solo con autorización
                        explícita por proveedor/modelo + política de privacidad).

Sin efecto colateral en las decisiones (funciones puras): la ejecución la hace
el runner del EE. No instala, no descarga, no habilita proveedores.
"""
from .common import ROUTER_VERSION  # noqa: F401

__version__ = ROUTER_VERSION
