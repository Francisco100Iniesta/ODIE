"""Backends de inferencia (RQ1: independientes del modelo neuronal).

- ``Backend``           : contrato abstracto (interfaz única, dspy D19).
- ``OllamaBackend``     : implementado (qwen3.8:27b local, stdlib urllib).
- ``FrontierBackend``   : SOLO interfaz para proveedores frontier futuros.
                          Desactivado por defecto; activarlo requiere
                          configuración explícita + aprobación (RQ6/requirement 15).

Tokens: el backend reporta tokens exactos cuando los proporciona
(prompt/completion) y, si existe, tokens exactos de thinking
(``thinking_tokens_exact``). Si solo hay caracteres, el scoring marca el
desglose thinking/respuesta como ESTIMADO (nunca lo presenta como exacto).
"""
import json
import time
import urllib.request


class NotAuthorizedError(RuntimeError):
    """Provedor externo no autorizado en la fase actual."""


class CallResult:
    """Resultado normalizado de una llamada (superset de la fila Fase 3)."""

    __slots__ = (
        "ok", "error", "wall_s", "prompt_tokens", "completion_tokens",
        "prompt_eval_ms", "eval_ms", "done", "done_reason",
        "thinking", "response", "thinking_tokens_exact", "response_tokens_exact",
        "tool_calls", "extra",
    )

    def __init__(self, ok: bool = True, **kw):
        self.ok = ok
        self.error = kw.get("error")
        self.wall_s = kw.get("wall_s")
        self.prompt_tokens = kw.get("prompt_tokens")
        self.completion_tokens = kw.get("completion_tokens")
        self.prompt_eval_ms = kw.get("prompt_eval_ms")
        self.eval_ms = kw.get("eval_ms")
        self.done = kw.get("done")
        self.done_reason = kw.get("done_reason")
        self.thinking = kw.get("thinking")
        self.response = kw.get("response")
        self.thinking_tokens_exact = kw.get("thinking_tokens_exact")
        self.response_tokens_exact = kw.get("response_tokens_exact")
        self.tool_calls = kw.get("tool_calls")
        self.extra = kw.get("extra") or {}


class Backend:
    """Contrato de backend (reutilizable para Ollama, frontier, otros locales)."""

    provider = "abstract"
    capabilities = {}

    def call(self, *, prompt=None, messages=None, endpoint="generate",
             options=None, extra=None, timeout=None) -> CallResult:
        raise NotImplementedError

    def fingerprint(self) -> dict:
        raise NotImplementedError

    def server_version(self) -> str:
        raise NotImplementedError


class OllamaBackend(Backend):
    """Backend Ollama local (stdlib, sin dependencias)."""

    provider = "ollama"

    def __init__(self, base_url="http://127.0.0.1:11434",
                 model="qwen3.8:27b", timeout=600):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def _post(self, path: str, payload: dict, timeout=None) -> dict:
        url = self.base_url + path
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout or self.timeout) as r:
            return json.loads(r.read().decode("utf-8"))

    def _get(self, path: str, timeout=None) -> dict:
        """GET (Ollama 0.40.x: /api/version, /api/tags y /api/ps son GET-only;
        POST devuelve 405 method not allowed)."""
        req = urllib.request.Request(self.base_url + path, method="GET")
        with urllib.request.urlopen(req, timeout=timeout or self.timeout) as r:
            return json.loads(r.read().decode("utf-8"))

    def server_version(self) -> str:
        try:
            return self._get("/api/version")["version"]
        except Exception:
            return None

    def model_info(self) -> dict:
        try:
            return self._post("/api/show", {"name": self.model})
        except Exception:
            return {}

    def list_models(self) -> list:
        try:
            return self._get("/api/tags").get("models", [])
        except Exception:
            return []

    def fingerprint(self) -> dict:
        fp = {"provider": "ollama", "base_url": self.base_url, "model": self.model,
              "ollama_version": self.server_version()}
        info = self.model_info()
        details = info.get("details", {})
        fp.update({
            "model_family": details.get("family"),
            "parameter_size": details.get("parameter_size"),
            "quantization": details.get("quantization_level"),
            "format": details.get("format"),
            "runner": info.get("runner"),
            "context_length": info.get("context_length"),
            "sampling": {k: info.get(k) for k in ("temperature", "top_p", "top_k",
                                                  "seed") if info.get(k) is not None},
        })
        try:
            for m in self._get("/api/ps").get("models", []):
                if m.get("name") == self.model:
                    size = m.get("size") or 0
                    vram = m.get("size_vram") or 0
                    fp["vram_ratio"] = round(vram / size, 3) if size else None
                    fp["context_length_ps"] = m.get("context_length")
                    fp["model_digest"] = m.get("digest")
        except Exception:
            pass
        return fp

    def call(self, *, prompt=None, messages=None, endpoint="generate",
             options=None, extra=None, timeout=None) -> CallResult:
        """Llamada a /api/generate o /api/chat (stream=False).

        ``extra`` se inyecta en el body (p. ej. {"think": false}); los parámetros
        del backend se tratan como experimentales y se registran por llamada.
        """
        options = dict(options or {})
        extra = dict(extra or {})
        if endpoint == "generate":
            if prompt is None:
                raise ValueError("endpoint=generate requiere prompt")
            payload = {"model": self.model, "prompt": prompt, "stream": False,
                       "options": options}
            payload.update(extra)
        elif endpoint == "chat":
            if messages is None:
                if prompt is not None:
                    messages = [{"role": "user", "content": prompt}]
                else:
                    raise ValueError("endpoint=chat requiere messages")
            payload = {"model": self.model, "messages": messages,
                       "stream": False, "options": options}
            payload.update(extra)
        else:
            raise ValueError(f"endpoint desconocido: {endpoint}")

        t0 = time.time()
        try:
            d = self._post("/api/" + endpoint, payload, timeout=timeout)
        except Exception as e:
            return CallResult(ok=False, error=f"{type(e).__name__}: {e}",
                              wall_s=round(time.time() - t0, 3),
                              thinking="", response="")
        wall = time.time() - t0
        if endpoint == "generate":
            return CallResult(
                ok=True, wall_s=round(wall, 3),
                prompt_tokens=d.get("prompt_eval_count"),
                completion_tokens=d.get("eval_count"),
                prompt_eval_ms=d.get("prompt_eval_duration"),
                eval_ms=d.get("eval_duration"),
                done=d.get("done"), done_reason=d.get("done_reason"),
                thinking=d.get("thinking") or "", response=d.get("response") or "")
        # chat
        msg = d.get("message") or {}
        return CallResult(
            ok=True, wall_s=round(wall, 3),
            prompt_tokens=d.get("prompt_eval_count"),
            completion_tokens=d.get("eval_count"),
            prompt_eval_ms=d.get("prompt_eval_duration"),
            eval_ms=d.get("eval_duration"),
            done=d.get("done"), done_reason=d.get("done_reason"),
            thinking=msg.get("thinking") or "", response=msg.get("content") or "",
            tool_calls=msg.get("tool_calls"),
            extra={"stop": msg.get("stop")})


class FrontierBackend(Backend):
    """INTERFAZ SOLO para proveedores frontier futuros (requirement 15).

    No está cableada a ningún proveedor en esta fase. Para activarla en el
    futuro: (1) configuración explícita en el experimento, (2) aprobación
    del usuario, (3) implementacion de ``call`` con tokens exactos de
    reasoning cuando el proveedor los proporcione (requirement 8).
    """

    provider = "frontier"
    capabilities = {"enabled": False, "reasoning_token_split": "future",
                    "tools": "future", "note": "no activada (RQ6, requirement 15)"}

    def __init__(self, name="unnamed", config=None):
        self.name = name
        self.config = config or {}

    def call(self, **kw) -> CallResult:
        raise NotAuthorizedError(
            f"Proveidor frontier '{self.name}' no está autorizado en esta fase. "
            "Se requiere configuración explícita y aprobación del usuario (RQ6).")

    def fingerprint(self) -> dict:
        return {"provider": "frontier", "name": self.name, "enabled": False}

    def server_version(self) -> str:
        return None


def make_backend(spec: dict) -> Backend:
    """Registro de backends a partir del bloque ``backend`` del experimento."""
    provider = (spec or {}).get("provider", "ollama")
    if provider == "ollama":
        return OllamaBackend(base_url=spec.get("base_url", "http://127.0.0.1:11434"),
                             model=spec.get("model", "qwen3.8:27b"))
    if provider == "frontier":
        return FrontierBackend(name=spec.get("name", "unnamed"),
                               config=spec.get("config"))
    raise ValueError(f"provider desconocido: {provider}")
