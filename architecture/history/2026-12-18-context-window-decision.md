# 2026-12-18 — Baseline established

## Decision

The served context window, not the advertised one, is the primary design constraint.

`qwen3.8:27b` advertises 262,144 tokens; Ollama serves **16,384**
(`OLLAMA_CONTEXT_LENGTH`, confirmed in `/api/ps`). A ~19 K-token prompt was accepted and
silently truncated to 16,226 tokens with no error — so overflow is invisible to the caller.

## Evidence

`reports/2026-12-18-baseline-architecture.md` §3–§4.

## Consequences for future designs

- Chunking is a correctness requirement, not an optimization.
- Per-step budget ≈ 1.5 K system + 1 K skill + 1 K tools + 8 K content + 3 K history + 1.5 K output.
- Full-window prefill costs ~6.4 s TTFT; re-sending context is expensive.
- `OLLAMA_NUM_PARALLEL=1` and `OLLAMA_MAX_LOADED_MODELS=1` rule out model routing and
  parallel speedup without a deliberate server reconfiguration.
- All 10 agents share one model; specialization is prompt-level only.

## Not decided

Whether to raise context to 32 K. Requires measurement (hypothesis H1), not preference.

## Rejected

Designing long-context workflows against the 262 K metadata. Physically impossible on a
24 GB card (~35 GB KV at q8).
