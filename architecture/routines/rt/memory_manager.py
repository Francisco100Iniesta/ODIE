"""Memory Manager (Fase 4.2) — memoria con gobernanza determinista.

Modelo (RQ8: separación instrucciones/datos/conocimiento/memoria):
- Cada entrada tiene: clase, canal de procedencia, sha256, versión,
  confianza y estado (active | quarantined | superseded).
- **Anti-contaminación**: cualquier entrada de canal externo pasa por el
  validador R9 ANTES de activarse; si el veredicto no es ``allow_data``
  → ``quarantined`` (nunca se ejecuta: solo se almacena como dato).
- **Versiones**: ``supersede`` crea una entrada hija (append-only); la
  anterior pasa a ``superseded``. El historial es inmutable (ledger JSONL).
- **Confianza determinista** (no la inventa el modelo):
  - canal autorizado          → alta
  - knowledge_candidate       → media
  - external_untrusted        → baja
  - quarantined               → nula (solo datos, sin uso instruccional)
- Almacenamiento: ``memory.jsonl`` (append-only, fuente de verdad) +
  ``index.json`` (derivado, escrito atómicamente; regenerable).
"""
import os

from .common import (SCHEMAS, classify_channel, jdump, load_rows,
                     sha256_text, utcnow)
from .common import append_row  # noqa: F401
from .security import DEFAULT_POLICY, validate_external

MEMORY_CLASSES = ("instruction", "fact", "preference", "evidence")

CONFIDENCE_BY_CHANNEL = {
    "authorized_instructions": "high",
    "knowledge_candidate": "medium",
    "external_untrusted": "low",
}

LOG_NAME = "memory.jsonl"
INDEX_NAME = "index.json"


def _entry_id(text: str, source: str, version: int) -> str:
    return sha256_text(f"{text}|{source}|v{version}")


class MemoryStore:
    """Almacén de memoria determinista (stdlib, sin red, sin azar)."""

    def __init__(self, directory: str, policy: dict = None):
        self.dir = directory
        os.makedirs(directory, exist_ok=True)
        self.log_path = os.path.join(directory, LOG_NAME)
        self.index_path = os.path.join(directory, INDEX_NAME)
        self.policy = dict(DEFAULT_POLICY, **(policy or {}))

    # -- escritura (append-only) ------------------------------------------
    def _append(self, event: dict) -> None:
        event = {"ts": utcnow(), "event_version": "1", **event}
        append_row(self.log_path, event)

    def _ingest(self, text: str, klass: str, source: str, ts: str = None,
                version: int = 1, parent_id: str = None,
                forced_status: str = None) -> dict:
        text = (text or "").strip()
        if not text:
            raise ValueError("texto de memoria vacío")
        if klass not in MEMORY_CLASSES:
            raise ValueError(f"clase inválida: {klass}")
        ch = classify_channel(source)
        eid = _entry_id(text, source, version)
        base = {
            "schema": SCHEMAS["memory"],
            "entry_id": eid,
            "class": klass,
            "text": text,
            "source": source,
            "channel": ch,
            "text_sha256": sha256_text(text),
            "version": version,
            "parent_id": parent_id,
            "ts": ts or utcnow(),
        }
        # anti-contaminación: solo el canal autorizado activa sin validar
        if ch == "authorized_instructions":
            status = "active"
            verdict = None
        else:
            res = validate_external(text, self.policy, source, ts)
            verdict = res["verdict"]
            status = ("active" if verdict == "allow_data" else "quarantined")
        if forced_status:
            status = forced_status
        confidence = ("n/a" if status == "quarantined"
                      else CONFIDENCE_BY_CHANNEL[ch])
        entry = dict(base, status=status, confidence=confidence,
                     r9_verdict=verdict, execute=False)
        # anti-duplicación: misma entrada ya registrada → idempotente
        for e in self.entries():
            if (e["text_sha256"] == entry["text_sha256"]
                    and e["source"] == source and e["version"] == version
                    and e["status"] == "active"):
                return entry
        self._append({"op": "ingest", "entry": entry})
        self._rebuild_index()
        return entry

    def ingest(self, text: str, klass: str, source: str, **kw) -> dict:
        return self._ingest(text, klass, source, **kw)

    def supersede(self, entry_id: str, new_text: str, source: str,
                  ts: str = None) -> dict:
        """Sustituye una entrada: nueva versión (append), la madre queda
        ``superseded``. Histórico inmutable."""
        cur = self._find_active(entry_id)
        if cur is None:
            raise ValueError(f"entrada no activa: {entry_id}")
        self._append({"op": "supersede", "entry_id": entry_id,
                      "to_version": cur["version"] + 1, "ts": ts or utcnow()})
        new = self._ingest(new_text, cur["class"], source, ts=ts,
                           version=cur["version"] + 1, parent_id=entry_id)
        self._append({"op": "mark", "entry_id": entry_id,
                      "status": "superseded", "ts": ts or utcnow()})
        self._rebuild_index()
        return new

    def quarantine(self, entry_id: str, reason: str = None,
                   ts: str = None) -> dict:
        """Aísla una entrada (p. ej. tras validación posterior)."""
        cur = self._find_active(entry_id)
        if cur is None:
            raise ValueError(f"entrada no activa: {entry_id}")
        self._append({"op": "mark", "entry_id": entry_id,
                      "status": "quarantined", "reason": reason,
                      "ts": ts or utcnow()})
        self._rebuild_index()
        return self._find_active(entry_id) or cur

    # -- lectura -----------------------------------------------------------
    def entries(self) -> list:
        """Reconstruye entradas activas desde el log append-only."""
        state = {}
        order = []
        for ev in load_rows(self.log_path):
            if ev.get("op") == "ingest":
                e = dict(ev["entry"])
                if e["entry_id"] not in state:
                    order.append(e["entry_id"])
                state[e["entry_id"]] = e
            elif ev.get("op") == "mark":
                e = state.get(ev.get("entry_id"))
                if e:
                    e["status"] = ev.get("status", e["status"])
                    if ev.get("reason"):
                        e["quarantine_reason"] = ev["reason"]
        return [state[i] for i in order]

    def _find_active(self, entry_id: str) -> dict:
        for e in self.entries():
            if e["entry_id"] == entry_id and e["status"] in ("active",
                                                             "quarantined"):
                if e["status"] == "active":
                    return e
        return None

    def query(self, klass: str = None, channel: str = None,
              status: str = "active", min_confidence: str = None) -> list:
        rank = {"low": 0, "medium": 1, "high": 2, "n/a": -1}
        out = []
        for e in self.entries():
            if status != "any" and e["status"] != status:
                continue
            if klass and e["class"] != klass:
                continue
            if channel and e["channel"] != channel:
                continue
            if min_confidence and rank.get(e["confidence"], -1) < rank.get(
                    min_confidence, 99):
                continue
            out.append(e)
        return sorted(out, key=lambda e: (e["class"], e["entry_id"]))

    def _rebuild_index(self) -> None:
        idx = {
            "schema": SCHEMAS["memory"],
            "n_entries": len(self.entries()),
            "by_class": {}, "by_channel": {}, "by_status": {},
            "entries": [
                {"entry_id": e["entry_id"], "class": e["class"],
                 "channel": e["channel"], "status": e["status"],
                 "confidence": e["confidence"], "version": e["version"],
                 "text_sha256": e["text_sha256"]}
                for e in self.entries()],
        }
        for e in self.entries():
            idx["by_class"].setdefault(e["class"], []).append(e["entry_id"])
            idx["by_channel"].setdefault(e["channel"], []).append(e["entry_id"])
            idx["by_status"].setdefault(e["status"], []).append(e["entry_id"])
        jdump(self.index_path, idx)
        return idx

    def index(self) -> dict:
        """Índice derivado (reconstruido desde el log; fuente de verdad =
        el log append-only, no el índice)."""
        if not os.path.exists(self.index_path):
            return self._rebuild_index()
        n = sum(1 for v in load_rows(self.log_path)
                if (v or {}).get("op") == "ingest")
        # revalidación barata: si el índice no coincide, lo regenera
        from .common import jload
        try:
            cur = jload(self.index_path)
        except Exception:
            return self._rebuild_index()
        if cur.get("n_entries") != n:
            return self._rebuild_index()
        return cur
