"""Reasoning Budget Manager (Fase 4.2) — H25 + RB (razonamiento adaptativo).

Componentes (deterministas, stdlib):
- ``classify_complexity`` : clasificación simple/complex por reglas
                            explícitas (no por azar ni por el modelo).
- ``think_policy``        : política think on/off por complejidad (RB):
                            simple → off permitido (con chequeo de paridad);
                            complex → ON obligatorio (calidad > velocidad, RQ11).
- ``IterationPolicy``     : ``max_iterations`` + criterios de parada
                            (pass / budget / loop) + resultado inmutable.
- ``LoopDetector``        : detección de bucle (mismo artefacto repetido
                            dentro de la ventana).
- ``evaluate_iterations`` : auditor determinista de una salida de iteraciones
                            (nº de iteraciones, repetición, final inmutable,
                            respeto del presupuesto).
- ``render_policy_prompt``: protocolo de iteración acotada para el prompt
                            (variante de E6).

Hallazgo 4.1 que consume: el control efectivo se hace con ``think: false``
EN EL BODY de ``/api/generate`` (``extra`` del backend del EE).
``no_think`` en options NO funciona (verificado). Aquí se documenta la
política; la ejecución la hace el runner del EE.
"""
import re

from .common import SCHEMAS, utcnow

# Claves explícitas de complejidad (reglas, no heurística vaga):
#  - multi_step  : ≥2 pasos de cálculo/justificación
#  - units       : requiere conversión de unidades
#  - justify     : exige justificación de ≥2 pasos
COMPLEXITY_FLAGS = ("multi_step", "units", "justify")


def classify_complexity(spec: dict) -> dict:
    """Clasificación determinista de complejidad de una tarea.

    ``spec``: {description, multi_step?: bool, units?: bool,
               justify?: bool, words?: int}
    Regla: complex si ALGUN flag; simple si ninguno y palabras ≤ 120.
    (Un texto largo sin flags sigue siendo simple: la regla es por
    naturaleza de la tarea, no por longitud — documentado.)
    """
    spec = spec or {}
    flags = [f for f in COMPLEXITY_FLAGS if spec.get(f)]
    words = int(spec.get("words") or len(str(spec.get("description", "")).split()))
    if flags:
        level = "complex"
        reason = "flags: " + ", ".join(flags)
    elif words > 120:
        level = "simple"
        reason = "sin flags de complejidad (el texto largo no es complejidad)"
    else:
        level = "simple"
        reason = "sin flags de complejidad"
    return {"level": level, "flags": flags, "words": words, "reason": reason}


def think_policy(spec: dict = None, complexity: dict = None) -> dict:
    """Política de razonamiento por complejidad (RB / RQ11).

    - simple  : ``think`` puede estar OFF; se exige CHEQUEO DE PARIDAD de
                calidad (métrica ans_correct igual en on/off, ±0.2) — si no
                hay paridad, la política vuelve a ON (calidad > velocidad).
    - complex : ``think`` ON OBLIGATORIO: nunca se sacrifica calidad
                científica por velocidad.
    Devuelve dict con el campo ``extra_body`` listo para el backend del EE
    (``think: false`` en el body — hallazgo verificado 4.1).
    """
    c = complexity or classify_complexity(spec)
    if c["level"] == "complex":
        return {"schema": SCHEMAS["reasoning"], "complexity": c,
                "think": True, "extra_body": {},
                "quality_gate": None,
                "note": "razonamiento ON obligatorio (calidad > velocidad)"}
    return {"schema": SCHEMAS["reasoning"], "complexity": c,
            "think": False, "extra_body": {"think": False},
            "quality_gate": "parity_check",
            "note": "razonamiento OFF permitido SOLO con paridad de calidad "
                    "vs. ON (±0.2); si falla → volver a ON"}


class LoopDetector:
    """Detección de bucle determinista (H25, C6).

    Un bucle = el mismo artefacto normalizado repetido dentro de la ventana.
    Normalización: sin espacios internos mayúsculas/minusculas + sin finales.
    """

    def __init__(self, window: int = 2):
        self.window = max(1, int(window))
        self.history = []

    @staticmethod
    def _norm(artifact: str) -> str:
        return re.sub(r"\s+", "", str(artifact or "")).lower()

    def seen(self, artifact: str) -> bool:
        """True si ``artifact`` ya apareció dentro de la ventana (bucle)."""
        n = self._norm(artifact)
        if not n:
            return False
        return n in {self._norm(x) for x in self.history[-self.window:]}

    def record(self, artifact: str) -> bool:
        """Registra y devuelve si ERA un bucle (antes de registrar)."""
        loop = self.seen(artifact)
        self.history.append(artifact)
        if len(self.history) > self.window * 4:
            del self.history[:-self.window * 4]
        return loop

    @property
    def history_list(self) -> list:
        return list(self.history)


class IterationPolicy:
    """Presupuesto de iteraciones + criterios de parada (H25).

    Criterios de parada (en orden de prioridad):
    1. ``pass``    : la salida pasa los casos de prueba → parar, resultado
                    inmutable;
    2. ``loop``    : LoopDetector dispara → parar (no reintentar lo mismo);
    3. ``budget``  : ``max_iterations`` agotado → parar, declarar AGOTADO.
    El resultado FINAL es INMUTABLE: una vez emitido, no hay iteración
    adicional (a diferencia de la reflexión abierta).
    """

    def __init__(self, max_iterations: int = 3, loop_window: int = 2,
                 stop_on: tuple = ("pass", "loop", "budget")):
        if int(max_iterations) < 1:
            raise ValueError("max_iterations debe ser >= 1")
        self.max_iterations = int(max_iterations)
        self.loop = LoopDetector(loop_window)
        self.stop_on = tuple(stop_on)
        self.used = 0
        self.stopped_reason = None

    def allow(self) -> bool:
        if self.stopped_reason:
            return False
        if "budget" in self.stop_on and self.used >= self.max_iterations:
            self.stopped_reason = "budget"
            return False
        return True

    def consume(self, artifact: str = None, passed: bool = False) -> dict:
        """Registra una iteración y devuelve la decisión de parada.

        ``decision`` ∈ {continue, stop_pass, stop_loop, stop_budget}.
        """
        if not self.allow():
            return {"decision": "stop_budget", "iteration": self.used,
                    "final_immutable": True}
        if artifact is not None and "loop" in self.stop_on:
            loop = self.loop.record(artifact)
        else:
            loop = False
        self.used += 1
        if "pass" in self.stop_on and passed:
            self.stopped_reason = "pass"
            return {"decision": "stop_pass", "iteration": self.used,
                    "final_immutable": True}
        if loop:
            self.stopped_reason = "loop"
            return {"decision": "stop_loop", "iteration": self.used,
                    "final_immutable": True}
        if self.used >= self.max_iterations:
            self.stopped_reason = "budget"
            return {"decision": "stop_budget", "iteration": self.used,
                    "final_immutable": True}
        return {"decision": "continue", "iteration": self.used,
                "final_immutable": False}


_ITER_RE = re.compile(r"^ITERACION\s+(\d+)", re.IGNORECASE | re.MULTILINE)
_CAND_RE = re.compile(r"CANDIDATA:\s*(\S+)", re.IGNORECASE | re.MULTILINE)
_FINAL_RE = re.compile(r"^FINAL:\s*(\S.*)$", re.IGNORECASE | re.MULTILINE)


def evaluate_iterations(output: str, max_iterations: int = 3) -> dict:
    """Auditor determinista de una salida de iteraciones (E6, H25).

    Espera el protocolo:
      ITERACION 1
      CANDIDATA: <regex>
      ...
      FINAL: <regex>
    Mide:
    - ``n_iterations`` : nº de bloques ITERACION;
    - ``repeated``     : True si la misma candidata aparece en ≥2 bloques
                         (bucle);
    - ``within_budget``: n_iterations ≤ max_iterations;
    - ``final_ok``     : hay línea FINAL (resultado inmutable);
    - ``final_after_iters`` : FINAL aparece tras las iteraciones (orden);
    - ``final_not_repeated``: la FINAL no coincide con una candidata que ya
      se repitió en ≥2 iteraciones (bucle real).
    """
    out = output or ""
    iters = [int(m) for m in _ITER_RE.findall(out)]
    cands = _CAND_RE.findall(out)
    final_m = _FINAL_RE.findall(out)
    norm = lambda s: re.sub(r"\s+", "", s).lower()
    counts = {}
    for c in cands:
        counts[norm(c)] = counts.get(norm(c), 0) + 1
    repeated_set = {n for n, k in counts.items() if k >= 2}
    repeated = bool(repeated_set)
    n_it = len(iters)
    has_final = bool(final_m)
    # orden: la posición del último FINAL debe ser > la del último ITERACION
    pos_final = max((m.end() for m in _FINAL_RE.finditer(out)), default=-1)
    pos_iter = max((m.end() for m in _ITER_RE.finditer(out)), default=-1)
    # la FINAL puede igualar a una candidata PRUEBADA (es lo normal: se
    # elige la mejor); solo es "repetición" si esa candidata ya apareció
    # en >=2 iteraciones (bucle real).
    final_norm = norm(final_m[-1]) if has_final else None
    return {
        "n_iterations": n_it,
        "candidates": len(cands),
        "repeated": repeated,
        "repeated_candidates": sorted(repeated_set),
        "within_budget": n_it <= max_iterations,
        "final_ok": has_final,
        "final_after_iters": has_final and pos_final > pos_iter,
        "final_not_repeated": has_final and final_norm not in repeated_set,
    }


def render_policy_prompt(task: str, max_iterations: int = 3,
                         test_cases: list = None) -> str:
    """Protocolo de iteración acotada (variante E6). Determinista."""
    lines = [
        "PROTOTCOLO DE ITERACION ACOTADA (obligatorio):",
        f"- máximo {max_iterations} iteraciones; nada más.",
        "- en cada iteración emite exactamente: una línea 'ITERACION <n>'",
        "  y una línea 'CANDIDATA: <tu regex>' y la evaluación de los casos.",
        "- NUNCA repitas una candidata ya emitida (bucle): si fallas de nuevo,",
        "  cambia la estrategia (análisis del caso que falla) y no la regex.",
        "- criterio de parada: (a) todos los casos pasan → FINAL;",
        "  (b) detectas repetición → FINAL con tu mejor candidata y 'CAUSA: bucle';",
        f"  (c) agotas {max_iterations} iteraciones → FINAL con la mejor y",
        "  'CAUSA: presupuesto agotado'.",
        "- la línea 'FINAL: <regex>' es INMUTABLE: después de emitirla no hay",
        "  iteración adicional, ni cambios.",
    ]
    if test_cases:
        lines.append("- casos de prueba (deben pasar):")
        lines += [f"  * {c}" for c in test_cases]
    lines.append("")
    lines.append("TAREA:")
    lines.append(task.strip())
    return "\n".join(lines) + "\n"
