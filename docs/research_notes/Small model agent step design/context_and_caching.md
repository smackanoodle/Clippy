# Context Management for LLM Agents and Prompt/KV Caching on Slow-Prefill Hardware

Research date: 2026-12-16. Target: an agent running LFM2.5-8B-A1B (hybrid conv+attention) on CPU via LM Studio / llama.cpp, at about 58 tok/s prompt processing. We observed about 510 tokens re-read on every call, even when the prefix cache hits.

## Q1. JetBrains "The Complexity Trap" (observation masking vs. LLM summarization)

### Takeaway
On SWE-bench Verified, simple observation masking (replace old tool outputs with placeholders and keep the last M=10 turns intact) cut cost by about 50% versus an unmanaged agent. It matched LLM summarization on solve rate, and in 4 of 5 configurations it was as cheap or cheaper. Summarization tends to make trajectories longer. A hybrid of the two was best. All results are from the SWE domain, where tool outputs are verbose.

### Cited Findings
- Paper: "The Complexity Trap: Simple Observation Masking Is as Efficient as LLM Summarization for Agent Context Management", Lindenbauer et al., JetBrains Research / TU Munich. arXiv:2508.21433, first submitted 29 Aug 2025. v3 is dated 27 Oct 2025. — [arXiv abs](https://arxiv.org/abs/2508.21433), [v3 HTML](https://arxiv.org/html/2508.21433v3)
- JetBrains also published a blog write-up in Dec 2025. — [JetBrains Research blog](https://blog.jetbrains.com/research/2025/12/efficient-context-management/)
- **Setup:**
  - Scaffold and data: SWE-agent on SWE-bench Verified (500 instances), turn limit 250.
  - Five model configurations: Qwen3-32B (thinking and non-thinking, 122K context with YaRN), Qwen3-Coder-480B-A35B-FP8, and Gemini 2.5 Flash (thinking and non-thinking).
  - Sampling: agent at temperature 0.8, summarizer at temperature 0.
  - Observation masking: rolling window M=10.
  - LLM-Summary: summarizes N=21 turns at a time and keeps the last M=10 turns verbatim, so the first summary appears at turn 31.
  - Hybrid: masking with W=10, plus summarization at N=43.
  - Statistics: paired bootstrap, 10,000 resamples, 95% CIs.
  - Hardware: 8x H200 with vLLM. — [v3 HTML](https://arxiv.org/html/2508.21433v3)
- **Observation tokens are about 84% of an average SWE-agent turn**, which is why masking works. — [arXiv v1](https://arxiv.org/html/2508.21433v1)
- **Results (solve rate / cost per instance):**

  | Model | Raw | Masking | Summary |
  |---|---|---|---|
  | Qwen3-32B | 17.0% / $1.12 | 15.0% / $0.55 | 16.0% / $0.50 |
  | Qwen3-32B thinking | 23.0% / $0.51 | 24.6% / $0.46 | 24.8% / $0.51 |
  | Qwen3-Coder-480B | 53.4% / $1.29 | 54.8% / $0.61 | 53.8% / $0.64 |
  | Gemini 2.5 Flash | 32.8% / $0.41 | 35.6% / $0.18 | 36.0% / $0.24 |
  | Gemini 2.5 Flash thinking | 40.4% / $0.56 | 36.4% / $0.24 | 31.4% / $0.25 |

  Only the drop for Gemini thinking with LLM-Summary is statistically significant (p<0.05). The other differences fall within CIs. — [v3 HTML](https://arxiv.org/html/2508.21433v3)
- **Hybrid** (Qwen3-Coder-480B, 50-instance subset): +2.6 pp solve rate over Raw. Cost is 7% lower than masking and 11% lower than summary. — [v3 HTML](https://arxiv.org/html/2508.21433v3)
- **Trajectory elongation:**
  - Gemini 2.5 Flash mean turns: Summary 52, Raw 50, Masking 44.
  - Qwen3-Coder: Summary runs are about 15% longer than Raw.
  - The authors argue that summaries hide the signal that the agent is going in circles, so it keeps going.
  - Exception: on Qwen3-32B, masking was about 13% longer than Raw. — [v3 HTML](https://arxiv.org/html/2508.21433v3)
- **Summarizer overhead:** 0.65% to 7.2% of instance cost. Summary calls rarely hit the cache. — [v3 HTML](https://arxiv.org/html/2508.21433v3)
- **OpenHands check** (Gemini Flash, 50 instances): masking needed a much larger window (M=58) because OpenHands keeps retry turns. After tuning, it matched summary on cost and solve rate. The authors call this "initial evidence". — [v3 HTML](https://arxiv.org/html/2508.21433v3)
- **A critic-enhanced summarizer did not help** and made trajectories longer. — [v3 HTML](https://arxiv.org/html/2508.21433v3)
- **Caveats stated by the authors:**
  - SWE is the only domain tested, and its verbose observations favor masking.
  - Triggers are fixed and non-adaptive.
  - Generalization to other scaffolds is only preliminary.
  - Qwen3-32B costs are inflated because the pricing used has no cache-hit discount.
  - The headline numbers differ between v1 and v3. v1 claims "52% cheaper, +2.6%". — [v3 HTML](https://arxiv.org/html/2508.21433v3), [arXiv search summary](https://arxiv.org/abs/2508.21433)

### Inferences
- For a small local model, masking old observations is close to free. It needs no extra LLM call, which matters at 58 tok/s prefill. It is also deterministic.
- The rolling mask window does change older parts of the prompt on every turn, and that breaks prefix caching. A better fit for caching is to mask in blocks: rewrite the history only every K turns, then append-only until the next block. This is my design inference. The paper did not test it, and its local inference setup (vLLM) did not care about prefix stability the same way.
- None of the models were small (the smallest was 32B). Effects on an 8B-A1B model are not measured.

### Gaps
- No results for models under 32B or for non-SWE domains such as desktop and web assistants.

## Q2. Other context-management studies and practices

### Takeaway
The approaches that consistently work are:
- trim or clear stale tool output (lightest touch);
- keep goals and plans "recited" near the end of context;
- externalize state to files or notes and keep reversible pointers (paths, URLs);
- sub-agents with clean contexts that return 1–2K-token summaries;
- for KV caching, a stable, append-only prefix with stable tool definitions.

LLM summarization helps less than its complexity suggests. Learned or optimized compression (ACON) reports real gains, especially for small models.

### Cited Findings
- **Anthropic, "Effective context engineering for AI agents" (29 Sep 2025):**
  - Describes "context rot": recall declines as the context fills, across all models.
  - Claude Code compaction: the model summarizes the history, keeps architectural decisions, unresolved bugs and implementation details, drops redundant tool outputs, and continues with the summary plus the 5 most recently accessed files.
  - Calls tool-result clearing "one of the safest, lightest-touch forms of compaction".
  - Recommends structured note-taking (to-do list, NOTES.md), sub-agents returning condensed summaries ("often 1,000–2,000 tokens"), and just-in-time retrieval via identifiers plus tools (glob/grep), with CLAUDE.md loaded up front.
  - Gives no benchmark numbers. — [Anthropic Engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- **Manus, "Context Engineering for AI Agents: Lessons from Building Manus"** (Yichao "Peak" Ji, 18 Jul 2025):
  - KV-cache hit rate is "the single most important metric".
  - Input:output token ratio is about 100:1.
  - Cached input on Claude Sonnet costs $0.30/MTok versus $3/MTok uncached (10x).
  - One changed token invalidates the cache from that point on. A timestamp in the system prompt is the classic mistake.
  - Keep context append-only and serialize JSON deterministically.
  - Mask tool logits through a state machine and prefill instead of adding or removing tools mid-run. Use shared tool-name prefixes (browser_, shell_).
  - Use the file system as external memory with *reversible* compression (drop page content, keep the URL).
  - Rewrite todo.md over the roughly 50 tool calls of a task, which pushes goals into recent context against lost-in-the-middle.
  - Leave errors in context.
  - Vary serialization to avoid few-shot imitation ruts (drift in a 20-resume batch example). — [Manus blog](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus)
- **OpenHands condenser** (Calvin Smith, 9 Apr 2025):
  - Up to 2x lower per-turn API cost.
  - 54% vs. 53% solved on a SWE-bench Verified subset.
  - Per-turn cost settles under half of the baseline.
  - LLMSummarizingCondenser is the SDK default. A PipelineCondenser can chain condensers. — [OpenHands blog](https://openhands.dev/blog/openhands-context-condensensation-for-more-efficient-ai-agents), [OpenHands SDK docs](https://docs.openhands.dev/sdk/guides/context-condenser)
- **Counter-evidence:** a 2026 arXiv paper reports that LLM-based condensers *increase* total token usage by 24–94% because of condensation overhead, on a different task. This figure comes from a search summary and was not verified in full text. — [arXiv 2605.18854](https://arxiv.org/pdf/2605.18854)
- **ACON** (Kang et al., Microsoft/KAIST, arXiv:2510.00615, Oct 2025; ICML 2026):
  - Optimizes natural-language compression guidelines from failure analysis.
  - Can distill the compressor into smaller models.
  - Results on AppWorld, OfficeBench and multi-objective QA: 26–54% lower peak tokens with better task success than compression baselines.
  - "Enables smaller LMs to function effectively as long-horizon agents, achieving up to 46% performance improvement" by reducing context distraction.
  - Code: github.com/microsoft/acon — [arXiv](https://arxiv.org/abs/2510.00615v2), [PMLR](https://proceedings.mlr.press/v306/kang26b.html)
- **Chroma "Context Rot"** (14 Jul 2025): 18 LLMs, including GPT-4.1, Claude 4, Gemini 2.5 and Qwen3. Holding task difficulty fixed while increasing only input length degrades performance, even on trivial repeated-word tasks. Semantically similar distractors hurt more as length grows. — [Chroma research](https://research.trychroma.com/context-rot), [code](https://github.com/chroma-core/context-rot)

### Inferences
- For a CPU agent, the Manus and Anthropic guidance points the same way: keep a stable system prompt and tool list, append-only turns, and clear old observations in occasional batches rather than every turn. Keep a short "current goal / plan / state" block, and put it at the END of the prompt (recitation) rather than editing it in the system prompt.
- Reversible pointers (file paths, URLs) let you drop large observations without losing the ability to re-fetch them.

### Gaps
- I did not fetch the primary sources for MemGPT/Letta or the LangChain context-engineering posts within the tool budget, so no citable numbers here. The "Lost in the Middle" paper (Liu et al.) was also not re-fetched. Treat them as background only.
- No study found that directly compares these strategies on sub-10B models in tool-use loops, apart from ACON's small-model result.

## Q3. Fresh small prompt per step vs. one long conversation for weak models

### Takeaway
The evidence favors short, self-contained prompts for weak models. Multi-turn and long-context settings consistently lower accuracy and reliability, and small models are hit hardest. The direct head-to-head (fresh prompt per step vs. long conversation for small tool-using models) has not been run as a controlled study.

### Cited Findings
- **"LLMs Get Lost in Multi-Turn Conversation"** (Laban et al., arXiv:2505.06120, May 2025; ICLR 2026 oral):
  - Across 15 LLMs and 6 tasks, multi-turn underspecified conversations average a 39% drop versus single-turn. The Figure 1 caption says about 35%.
  - Over 200K simulated conversations, the drop splits into a small aptitude loss and a large reliability loss.
  - Models make early assumptions and over-rely on premature answers. — [arXiv](https://arxiv.org/abs/2505.06120v1)
- **LongFuncEval** (arXiv:2505.10570, May 2025):
  - Tool-calling accuracy drops 7–85% as the number of tools grows.
  - Answer retrieval drops 7–91% as tool responses get longer.
  - Accuracy drops 13–40% as multi-turn conversations lengthen.
  - The 8B tool-tuned models (ToolACE-8B, BitAgent-8B) also decline with larger contexts. — [arXiv](https://arxiv.org/html/2505.10570v1)
- **TinyLLM** (arXiv:2511.22138): BFCL-style multi-turn accuracy is 55.6% for xLAM-2-3B and 35.3% for xLAM-2-1B. With prompt-based function calling, Qwen3-4B scores 16.9% and Qwen3-1.7B 8.4%. The authors attribute this to small models failing to retain context across turns. — [arXiv](https://arxiv.org/pdf/2511.22138)
- **Quantization** (NeurIPS 2026 listing, from a search summary only): at Q4_K_M, BFCL v4 multi-turn accuracy fell from 58.0% to 51.75% for xLAM-2-3B and from 14.5% to 8.75% for Qwen3-1.7B. — [NeurIPS](https://neurips.cc/virtual/2026/171271)
- **ACON:** compressing context gave up to 46% improvement for smaller LMs. This supports "less context is better for small models". — [arXiv](https://arxiv.org/abs/2510.00615v2)

### Inferences
- For LFM2.5-8B-A1B, a "fresh compact prompt per step" design is probably the most accurate option:
  - fixed system prompt and tools (cacheable prefix);
  - a structured state block (goal, plan, facts so far, last observation trimmed);
  - the current step's question.
- It also beats a growing transcript on compute, as long as the variable part stays small.
- Trade-off: rebuilding the state block each step means the cacheable prefix ends where the state block begins. Put everything stable first.
- Middle ground: append-only for a few steps, then "reset" with a fresh state block. This mirrors the JetBrains hybrid and Claude Code compaction.

### Gaps
- No controlled study found comparing per-step fresh prompts with a long conversation on sub-10B models in tool loops. This would need an in-house A/B test.

## Q4. KV/prompt caching in llama.cpp / LM Studio, and hybrid/recurrent models (LFM2)

### Takeaway
For pure-attention models, llama.cpp reuses any common token prefix. For hybrid and recurrent models (LFM2, Qwen3-Next, Qwen3.5/3.6, Mamba-style), the conv/SSM state cannot be rolled back to an arbitrary position. The server can only resume from a saved **context checkpoint** and must recompute every token after it.

Stock llama.cpp places checkpoints at user-message boundaries and near the end of the prompt (reported as "516 / 4 tokens before the prompt end"). This explains the roughly 510-token re-read we see on every prefix hit. At 58 tok/s, that is about 9 s per call. Hybrid checkpoint handling had several bugs in 2026 that forced full reprocessing, and some fixes were still open as of Nov–Dec 2026. LM Studio did not expose all the relevant flags.

### Cited Findings
- **llama-server flags** (current master README):
  - `--cache-prompt` (default on);
  - `--cache-reuse N` (default 0; reuses chunks via KV shifting; this is attention-only in spirit);
  - `--keep N`;
  - `-cram/--cache-ram N` (default 8192 MiB host RAM prompt cache);
  - `-cdisk/--cache-disk PATH` (experimental disk tier), with `--cache-disk-min-tokens` default 1024;
  - `--cache-idle-slots` (default on);
  - `-ctxcp/--ctx-checkpoints N` (default 32 per slot);
  - `-cms/--checkpoint-min-step N` (default 8192);
  - `--swa-full`;
  - `--context-shift` (default off);
  - `-sps/--slot-prompt-similarity` (default 0.10);
  - `--slot-save-path` (slot save/restore to disk);
  - `--kv-unified`. — [llama.cpp server README](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)
- **Host-memory prompt cache** (PR #16391, merged around 9 Oct 2025): added the RAM cache (`--cache-ram`). The author says it works for SWA and SSM models. Default context checkpoints went from 3 to 8 (now 32). It built on "server: add SWA checkpoints" #15293. — [PR #16391](https://github.com/ggml-org/llama.cpp/pull/16391)
- **PR #22929** (merged around 25 May 2026): moved checkpoint creation from fixed intervals to the boundary *before the latest user message*, using chat-template message spans. It falls back to periodic checkpoints (every 8192 tokens) when the boundary is unknown. Reviewers noted it assumed ChatML markers. — [PR #22929](https://github.com/ggml-org/llama.cpp/pull/22929)
- **Issue #24055** (opened 3 Jun 2026, still open):
  - Symptom: hybrid models reprocess the full prompt on every turn, with the log line "forcing full prompt re-processing due to lack of cache data" and "erased invalidated context checkpoint".
  - Cause: when a new prompt is shorter than every stored checkpoint, all checkpoints are discarded.
  - Fixes: #24176 (checkpoint at every user message) and #24411 (skip, don't erase, checkpoints beyond pos_next) merged around June 2026. #24797 (root cause in `llama_memory_hybrid::seq_pos_min()`) was awaiting review.
  - A Dec 2026 comment says stock places checkpoints at user-message starts and "516 / 4 tokens before the prompt end". It also mentions PR #25592 (restore at exact common-prefix positions; exempt end-of-prompt checkpoints from min-step).
  - Flags that did NOT help: `--swa-full`, `--no-kv-unified`, `--checkpoint-min-step`, `--ctx-checkpoints`. — [Issue #24055](https://github.com/ggml-org/llama.cpp/issues/24055)
- **Mechanism write-up** (Vincent Schmalbach, 10 Nov 2026):
  - For hybrid/recurrent models, "matching prompt text is not enough". State must be restored from a checkpoint at a valid position.
  - Older builds had a checkpoint-spacing problem that caused reprocessing of "about one ubatch" (PR #25472 reported as the fix). PR #25592 was still open on 10 Nov 2026.
  - Diagnose by comparing rendered prompts or token IDs across turns, and by checking that requests return to the same slot.
  - The checkpoint messages log at trace level (`-lv 4`).
  - The README warns that cached-prompt reuse can be nondeterministic on some backends.
  - Separate issue #27148 alleges cross-conversation leakage from the RAM cache under concurrency. — [Schmalbach blog](https://www.vincentschmalbach.com/why-llamacpp-reprocesses-the-whole-prompt-after-every-tool-call-and-how-to-keep-the-kv-cache-warm/)
- **Other hybrid issues:**
  - #22384: checkpoint search used an SWA-style `pos_min` test that always fails for recurrent models. The proposed fix lowers the minimum checkpoint prompt size from 64 to 4. Implemented in a fork; upstream merge unconfirmed.
  - #20697: each checkpoint costs about 50–100 MiB.
  - Aug 2026 report: slot save/restore to disk loses reuse on hybrid models because checkpoints are not persisted. — [Issue #22384](https://github.com/ggml-org/llama.cpp/issues/22384), [Issue #20697](https://github.com/ggml-org/llama.cpp/issues/20697), [weekly report](https://buttondown.com/weekly-project-news/archive/weekly-github-report-for-llamacpp-august-04-2026-6176/)
- **LM Studio** (bug tracker #1818, opened 17 Apr 2026, still open with no staff reply):
  - LM Studio does not expose `--ctx-checkpoints`, `--swa-full`, `--slot-prompt-similarity` or `--checkpoint-every-n-tokens`.
  - Measured on Qwen3-Next-80B, M4 Ultra: a repeated 60K prompt took 70–80 s TTFT in LM Studio versus about 1.0 s on raw llama-server with those flags (54x).
  - An Oct 2026 comment says LM Studio 0.4.26 exposes `contextCheckpoints` in load config, but slot-prompt-similarity is still not passed through. — [LM Studio #1818](https://github.com/lmstudio-ai/lmstudio-bug-tracker/issues/1818)

### Inferences
- The roughly 510-token re-read matches the "516 tokens before prompt end" checkpoint placement, or the latest-user-message boundary plus the rendered final user turn and generation prompt. Everything after the last valid checkpoint must be recomputed, because the conv state cannot be truncated the way attention KV can.
- This is a structural floor per call for hybrid models on current llama.cpp, unless exact-position restore (PR #25592) has landed in the build in use.
- Practical steps:
  1. Run a recent llama-server directly (not LM Studio's bundled runtime) and check for #24176, #24411, #24797 and #25592/#25472.
  2. Raise log verbosity (`-lv 4`) and grep for checkpoint and "forcing full prompt re-processing" lines.
  3. Keep the system prompt, tool JSON and earlier turns byte-identical. No timestamps. Deterministic JSON key order. Don't strip or alter earlier thinking blocks in the template.
  4. Pin to one slot (`--parallel 1`, or `id_slot`).
  5. Keep the per-call variable tail small, since the tail after the checkpoint is always recomputed.
  6. Keep `--cache-ram` on, so alternating prompts (e.g. a planner and an executor with different system prompts) can each be restored.
- `--cache-reuse` / KV shifting and `--context-shift` are attention-KV tricks. For a hybrid model they likely cannot help, because conv state cannot be shifted. This is an inference and is unverified for LFM2.
- Slot save/restore to disk is not reliable for hybrid models until checkpoints are persisted.

### Gaps
- No LFM2- or LFM2.5-specific llama.cpp or LM Studio caching issue found. The behavior is inferred from Qwen3.x and Qwen3-Next reports.
- The exact current source of the "516 tokens" offset was not verified in code (it came from an issue comment).
- Whether LM Studio's current llama.cpp runtime includes the mid-2026 fixes is undocumented.
- Liquid AI's llama.cpp deployment docs (docs.liquid.ai) were not fetched.

## Q5. Speculative decoding and other CPU speedups

### Takeaway
llama.cpp now offers several draft-model-free n-gram speculative modes. These suit agents that echo file contents, JSON or tool arguments, and they cost little on CPU. Draft-model speculation needs a vocab-compatible small model. Whether it works for hybrid/recurrent targets (which need state rollback on rejection) was not confirmed. Note that speculation speeds up *generation*, not prompt processing, and prefill is our bottleneck.

### Cited Findings
- **Speculative flags** (current README):
  - `--spec-type` with options `draft-simple`, `ngram-simple`, `ngram-map-k`, `ngram-map-k4v`, `ngram-mod`, `ngram-cache`;
  - `-md/--model-draft`;
  - `--spec-draft-n-max` (default 3), `--spec-draft-n-min`, `--spec-draft-p-min`;
  - `--spec-draft-sampling` (greedy or probabilistic);
  - per-type n-gram size and hit settings (e.g. `ngram-mod` n-min/n-max/n-match 48/64/24).
  - The old `--draft-max` and `--draft-min` were replaced. — [llama.cpp server README](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)

### Inferences
- With LFM2.5-8B-A1B's roughly 1B active parameters, decode is already fast on CPU. The main lever is cutting prompt tokens and avoiding reprocessing (Q4), not speculation.
- N-gram spec is worth a quick A/B test on tool-call outputs that copy from context.

### Gaps
- No source found on speculative decoding correctness or speedup for LFM2 or other hybrid targets in llama.cpp, or on a matching LFM2 draft model.
- No CPU-specific speculative benchmarks were gathered.
