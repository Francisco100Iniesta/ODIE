# Baseline Architecture Report

**Date:** 2026-12-18
**Author:** Architect agent (`ollama/qwen3.8:27b`)
**Scope:** Characterization of the existing OpenCode + Ollama + Qwen3.8 27B stack on node `nadal`.
**Status:** Baseline — no configuration was modified. All statements below were measured on this host.

---

## 1. Purpose

Establish a factual baseline of the agent ecosystem before any redesign. Every later
proposal (agent prompts, skill routing, context strategy) must be evaluated against
these numbers, not against vendor metadata.

Distinction used throughout:

- **Measured** — observed by executing a command on this host.
- **Derived** — arithmetic from measured values.
- **Hypothesis** — plausible but untested; listed in §6 for validation.

---

## 2. Verified inventory

### 2.1 Hardware / OS

| Item | Value | Source |
|---|---|---|
| Node | `nadal` | `hostname` |
| CPU cores | 96 | `nproc` |
| RAM | 503 GB total, 486 GB available | `free -g` |
| GPU | NVIDIA RTX 3090, 24,576 MiB | `nvidia-smi` |
| GPU use at idle-loaded | 17,899 MiB, 0 % util | `nvidia-smi` |
| `/pool_sas` free | 4.3 TB of 82 TB (**95 % used**) | `df -h` |

### 2.2 Runtime

| Item | Value |
|---|---|
| Ollama | 0.40.23, `ollama serve` (PID-managed, no systemd unit) |
| OpenCode | v2.6.3 (`/home/finiesta/.opencode/bin/opencode`) |
| Model store | `/home/finiesta/ollama_models` |
| Installed models | **1** — `qwen3.8:27b` (`aaee06c39dcf`) |

### 2.3 Ollama server configuration (read from process environment)

| Variable | Value | Consequence |
|---|---|---|
| `OLLAMA_CONTEXT_LENGTH` | **16384** | Effective window for *all* agents |
| `OLLAMA_KV_CACHE_TYPE` | `q8_0` | Halves KV memory vs f16 |
| `OLLAMA_NUM_PARALLEL` | 1 | **No concurrent requests** |
| `OLLAMA_MAX_LOADED_MODELS` | 1 | **No model specialization possible** |
| `OLLAMA_FLASH_ATTENTION` | 1 | Enabled |
| `OLLAMA_HOST` | `127.0.0.1:11434` | Loopback only |
| `OLLAMA_DEBUG` | 1 | Verbose logging |

### 2.4 Model

| Property | Value |
|---|---|
| Architecture | `qwen35` (llama.cpp runner) |
| Parameters | 27.3 B |
| Quantization | Q4_K_M, 16.79 GB |
| Layers / heads / KV heads | 65 / 24 / 4 |
| Key & value length | 256 / 256 |
| Embedding length | 5120 |
| Feed-forward length | 17408 |
| Advertised context | 262,144 |
| **Served context** | **16,384** (confirmed via `/api/ps`) |
| Capabilities | completion, **tools**, **vision**, thinking (`low`/`medium`/`xhigh`, default `medium`) |
| Default sampling | temp 1.0, top_k 20, top_p 0.95, min_p 0, repeat_penalty 1.0 |
| VRAM residency | 16.79 GB weights, 100 % in VRAM (`size_vram` = `size`) |

### 2.5 Agent and skill configuration

`~/.config/opencode/agents/` — 10 agents, **all** pinned to `ollama/qwen3.8:27b`:

| Agent | Mode | Lines |
|---|---|---|
| `architect` | primary | 167 |
| `scientist` | primary | 30 |
| `fast` | primary | 13 |
| `bioinformatician` | all | 22 |
| `developer` | all | 21 |
| `hpc` | all | 23 |
| `researcher` | all | 21 |
| `reviewer` | all | 20 |
| `statistician` | all | 21 |
| `skill-engineer` | all | 42 |

`~/.config/opencode/skills/` — 4 skills, 194 lines total:
`literature-review` (39), `scientific-programming` (49), `skill-optimization` (61), `web-search` (45).

Global instructions: `~/.config/opencode/AGENTS.md` (2.3 KB). **No `opencode.json`** exists,
so provider, tool, and permission behavior is entirely at OpenCode defaults.

---

## 3. Measured performance

All timings from `/api/generate` with `think: false`.

| Workload | Prompt tokens | Prefill tok/s | Generation tok/s | Notes |
|---|---|---|---|---|
| Cold single-word answer | 12 | — | — | 7.9 s wall including model load |
| Short reasoning list | 17 | 198 | 64.1 | stopped at 50 tok (EOS) |
| ~8.7 K-token document QA | 8,774 | 1,369 | 125.0 | TTFT 6.4 s |
| ~19 K-token prompt (over limit) | **16,226** (clamped) | — | — | **silent truncation, no error** |

Observations:

- Prefill scales well: 1,369 tok/s at 8.7 K vs 198 tok/s at 17 tok — the small-prompt
  figure is dominated by overhead, not compute.
- Generation speed is adequate for interactive use (64–125 tok/s).
- **A full 16 K prefill costs ~6.4 s of time-to-first-token.** That is the latency floor
  for any agent step that re-sends a large context.

---

## 4. The context window is the binding constraint

### 4.1 Advertised vs served

The model advertises 262,144 tokens; the server serves 16,384. That is a **16× gap**, and it
is not a configuration accident that can be fixed for free.

### 4.2 Memory arithmetic (derived)

KV cache per token = 2 (K,V) × 65 layers × 4 KV heads × 256 dim × 1 byte (q8_0)
≈ **133 KB/token**.

| Context | KV at q8_0 | Fits in 24 GB with 16.8 GB weights? |
|---|---|---|
| 16,384 (current) | ~2.2 GB | Yes — 17.9 GB observed total |
| 32,768 | ~4.4 GB | Marginal (~20 GB + compute buffers) |
| 49,152 | ~6.5 GB | Unlikely — exceeds ~6.6 GB headroom |
| 65,536 | ~8.7 GB | No |
| 262,144 | ~35 GB (q8) / ~68 GB (f16) | **No — requires ~1.5× the card** |

### 4.3 Silent truncation is a live failure mode

A prompt of roughly 19 K tokens was accepted without error; the server reported
`prompt_eval_count: 16226` and answered `DONE`. Content beyond the window was discarded
**without a warning to the caller**.

Consequences for agent design:

1. The harness cannot be trusted to surface overflow. Any workflow that concatenates files,
   logs, or tool output can lose the *beginning* of the context invisibly.
2. Long-context benchmarks written against 262 K metadata are meaningless here.
3. Chunking is not an optimization — it is a correctness requirement.

### 4.4 Practical budget per agent step

With 16,384 tokens total and ~6.4 s to prefill a full window, a realistic per-step budget is:

| Component | Budget | Rationale |
|---|---|---|
| System prompt + agent config | ~1.5 K | `architect.md` alone is 167 lines |
| Skill body (one, loaded on demand) | ~1 K | current skills are 39–61 lines |
| Tool schemas | ~1 K | grows with tool count |
| Retrieved content / tool output | ~8 K | ~1 technical document |
| Conversation history | ~3 K | ~4–6 turns of dense exchange |
| Output reserve | ~1.5 K | |

This is a **tight** budget. It justifies progressive disclosure and aggressive tool-output
filtering rather than large-context prompting.

---

## 5. Structural observations

1. **No model diversity.** All 10 agents share one model and one context window.
   `OLLAMA_MAX_LOADED_MODELS=1` and full VRAM commitment (16.8 of 24 GB) mean a
   cheap/fast model cannot be co-resident with the 27B. Agent specialization is currently
   *prompt-level only*, never *model-level*. Any design that assumes a small router model
   must first solve VRAM residency (swap latency or a second GPU).
2. **No concurrency.** `OLLAMA_NUM_PARALLEL=1` serializes requests. Parallel subagent
   delegation therefore cannot run faster than sequential; it can only add context isolation.
   This should be stated explicitly in orchestration design, or raised deliberately (at the
   cost of KV memory per slot).
3. **Ten agents for one model is a prompt-partitioning strategy, not an architecture.**
   With ~20–40 line configs, several agents (`fast`, `reviewer`, `scientist`) differ mainly
   in tone and stopping rules. Overlap is likely and unmeasured — no benchmark yet
   distinguishes their behavior.
4. **Permissions are implicit.** With no `opencode.json`, tool permissions, allow/deny lists
   and provider options are defaults. The `AGENTS.md` asks the model to "ask before SLURM
   submission" and "never modify datasets" — that is *instruction*, not *enforcement*.
5. **The model is 100 % VRAM-resident**, so token generation is not PCIe-bound. Good. But it
   also means the host has zero slack for a second workload or a larger context.
6. **Disk at 95 %** on `/pool_sas` (4.3 TB free). Model pulls of 17 GB and dataset work are
   feasible but not comfortable; this is an operational risk, not an architectural one.
7. **`OLLAMA_DEBUG=1`** writes verbose logs continuously — useful now, wasteful in steady state.

---

## 6. Hypotheses requiring validation

| # | Hypothesis | Test |
|---|---|---|
| H1 | Context can be raised to ~32 K at q8 KV without VRAM overflow or speed loss | Set `OLLAMA_CONTEXT_LENGTH=32768`, restart, measure VRAM, prefill, gen |
| H2 | Tool calling is reliable enough for multi-step agent loops at 16 K context | 20-task tool-call benchmark with success/repair-rate scoring |
| H3 | Quality degrades before the 16 K limit ("lost in the middle") | Needle-in-haystack at 2 K / 8 K / 14 K depth positions |
| H4 | Agent prompts beyond ~60 lines add cost without behavioral gain | A/B the 167-line `architect.md` against a 60-line candidate |
| H5 | `fast` and `scientist` are behaviorally indistinguishable on simple tasks | Same 10 prompts, blind comparison of latency and answer quality |
| H6 | Thinking levels (`low`/`medium`/`xhigh`) materially change correctness on hard tasks | Paired benchmark across the three levels |

---

## 7. Bounded improvement backlog

Ordered by evidence value per unit of risk. Each item states its validation requirement.

| Priority | Action | Risk | Validation |
|---|---|---|---|
| P0 | Record this baseline in `history/` and treat §4 as a hard design constraint | none | — |
| P1 | Benchmark tool-calling reliability (H2) | none | 20 tasks, scored |
| P2 | Decide context policy: stay at 16 K (chunk) or test 32 K (H1) | low (restart) | VRAM + prefill + gen before/after |
| P3 | Add `opencode.json` with explicit tool permissions | medium | Dry-run the deny rules on a scratch dir |
| P4 | Audit the 10 agents for overlap (H5) and propose candidates | none | Blind A/B, written to `candidates/` |
| P5 | Shorten `architect.md` (H4) and measure | low | Same benchmark both versions |

Explicitly **out of scope** until the above are measured: multi-model routing, RAG
infrastructure, fine-tuning, and any redesign of the skill system.

---

## 8. Reproduction

```bash
# runtime
ollama --version; curl -s http://localhost:11434/api/version
nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv

# model facts
ollama show qwen3.8:27b
curl -s http://localhost:11434/api/show -d '{"model":"qwen3.8:27b"}' | jq '.model_info'
curl -s http://localhost:11434/api/ps | jq '.models[0] | {size, size_vram, context_length}'

# served configuration (authoritative, not metadata)
tr '\0' '\n' < /proc/$(pgrep -f "ollama serve" | head -1)/environ | grep OLLAMA_

# throughput
curl -s http://localhost:11434/api/generate -d @/tmp/opencode/ctx_test.json | jq \
  '{prompt_eval_count, eval_count, eval_duration, prompt_eval_duration}'

# truncation behaviour
curl -s http://localhost:11434/api/generate -d @/tmp/opencode/ctx_over.json | jq \
  '{prompt_eval_count, response, error}'
```

---

## 9. Known limitations of this report

- Single run per measurement; no variance estimate. Timings are indicative, not statistical.
- Generation speeds (64 vs 125 tok/s) were obtained on different prompt lengths and are not
  directly comparable.
- The ~19 K truncation test shows *that* content is dropped, not *which* end is dropped.
  This must be established before any chunking policy is written.
- VRAM projections in §4.2 are arithmetic, not measurements; compute buffers and flash-attention
  workspace are unquantified.
- No evaluation of answer quality was performed. This report characterizes *capacity*, not *competence*.
