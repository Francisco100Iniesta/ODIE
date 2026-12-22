"""Backend falso determinista para tests offline del Evaluation Engine.

Ninguna llamada real: el orden de respuestas se entrega por un guion (FIFO).
Permite simular: éxito, vacías (thinking-starved), errores de herramienta,
truncamiento y wall-time controlados.
"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from ee.backends import CallResult  # noqa: E402


def ok_response(output="ANS: 10:00", thinking="pienso un poco",
                prompt_tokens=10, completion_tokens=20,
                wall_s=0.01, done_reason=None, tool_calls=None, error=None):
    if error:
        return CallResult(ok=False, error=error, wall_s=wall_s,
                          thinking="", response="")
    return CallResult(ok=True, wall_s=wall_s, prompt_tokens=prompt_tokens,
                      completion_tokens=completion_tokens,
                      prompt_eval_ms=1, eval_ms=2, done=True,
                      done_reason=done_reason, thinking=thinking,
                      response=output, tool_calls=tool_calls)


class FakeBackend:
    """Backend scripted: `script` = lista de CallResult (FIFO), `default` fallback."""

    provider = "fake"

    def __init__(self, script=None, default=None):
        self.script = list(script or [])
        self.default = default or ok_response()
        self.calls = []

    def call(self, **kw) -> CallResult:
        self.calls.append(kw)
        if self.script:
            return self.script.pop(0)
        return self.default

    def fingerprint(self) -> dict:
        return {"provider": "fake", "model": "fake-1", "ollama_version": "0.0"}

    def server_version(self) -> str:
        return "0.0"


def empty_starved(wall_s=0.02, thinking_chars=900):
    """Réplica vacía: el presupuesto se gastó en thinking (hallazgo Fase 3)."""
    return ok_response(output="", thinking="t" * thinking_chars,
                       completion_tokens=150, wall_s=wall_s,
                       done_reason="length")


def tool_error(msg="HTTPError 500"):
    return ok_response(error=msg)
