# Small language models (<10B, incl. ~1-3B-active MoE) as tool-calling / coding / CLI agents

Scope note: research done 2026-12-16. Many of the most relevant 2026 papers are single-team arXiv preprints, and I could only read their abstracts. Abstract-level numbers are marked "(abstract)". I did not get a clean per-model table from the official BFCL leaderboard, because the page did not extract.

## Benchmarks: how small models score and where they fail

### Takeaway
On BFCL v4, small models land around 40-50% overall: LFM2.5-8B-A1B is at ~49, xLAM-2-8b-fc at ~46, Qwen3-8B at ~42. Multi-turn and agentic categories are much weaker (roughly 20-27% multi-turn for Qwen3-4B). Single-call accuracy on older BFCL versions was 65-85%. On terminal and coding agent benchmarks, small models score around 15% on Terminal-Bench 2.0. The ~30B-A3B MoE class reaches ~50% on SWE-bench Verified and ~25% on Terminal-Bench 2.0.

### Cited Findings
- LFM2.5-8B-A1B model card scores:
  - Specs: 8.3B total / 1.5B active, 24 layers (18 double-gated conv + 6 GQA), 128k context, 38T training tokens.
  - Benchmarks: BFCLv3 64.36 (one table) / 64.79 (another), BFCLv4 48.50 / 49.73, Tau² Telecom 88.07, Tau² Retail 39.82, IFEval 91.84, IFBench 56.47.
  - The card lists no coding benchmark.
  — [LiquidAI/LFM2.5-8B-A1B model card](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B)
- The same card says the model "is not the best fit for heavy programming or knowledge-intensive question answering without retrieval". AA-Omniscience accuracy is 8.67 and the non-hallucination rate is 63.47. — [LFM2.5-8B-A1B card](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B)
- BFCL v4 aggregator values: xLAM-2-8b-fc 46.49%, Qwen3-8B 42.44%. The table alignment on that page is broken, so treat these as approximate. — [llm-stats BFCL v4](https://llm-stats.com/benchmarks/bfcl-v4); official board: [gorilla.cs.berkeley.edu/leaderboard](https://gorilla.cs.berkeley.edu/leaderboard) (last updated 2025-12-16 per search snippet)
- Hammer (Oct 2024), on an older BFCL version: Hammer-7b (FC) 83.92, Hammer-4b (FC) 76.05. The method is "function masking" to make the model robust to tool and parameter names. These are not v4 numbers. — [Hammer, arXiv 2410.04587](https://arxiv.org/pdf/2410.04587)
- Qwen3-4B on BFCL multi-turn: base 21.9, rising to 26.6 after an effect-aware LoRA. Live accuracy stayed at the base level and non-live was 88.0. Single-call is easy; multi-turn is the weak spot. — [Small agents should know what their tools do, arXiv 2610.35981 (Oct 2026)](https://arxiv.org/abs/2610.35981)
- TinyLLM (Nov 2025) on BFCL with TinyAgent, TinyLlama, Qwen and xLAM:
  - 1-3B models "clearly outperform" models under 1B.
  - With hybrid SFT/PEFT/DPO optimization, the best overall accuracy is 65.74% and the best multi-turn accuracy is 55.62% (abstract).
  — [arXiv 2511.22138](https://arxiv.org/abs/2511.22138)
- Terminal-Bench 2.0:
  - Frontier agents resolve under 65% of tasks; "smaller models scoring around 15%". — [Terminal-Bench paper, arXiv 2601.11868](https://arxiv.org/html/2601.11868v1)
  - Qwen3.6-35B-A3B was reported at 24.6%. That is a secondary news source. — [aiweekly](https://aiweekly.co/alerts/qwen36-35b-a3b-tops-gemini-25-pro-on-terminal-bench-20)
  - I found no Qwen3-8B row.
- SWE-bench Verified for Qwen3-Coder-30B-A3B-Instruct (Jul 2025):
  - Published 51.6, re-measured 51.36±1.95. — [arXiv 2603.00729](https://arxiv.org/html/2603.00729)
  - Nebius reproduction: 50.3% Pass@1. — [Nebius](https://nebius.com/blog/posts/openhands-trajectories-with-qwen3-coder-480b)
  - A third-party site's 60.4% conflicts with these. — [llmrun.dev](https://llmrun.dev/learn/swe-bench-verified-local-models)
- Failure modes listed for Qwen3-4B-class agents:
  - Deleting without asking.
  - Repeating writes.
  - Re-reading state they already hold.
  - One call per turn where a short program would do.
  — [arXiv 2610.35981](https://arxiv.org/abs/2610.35981)
- Schema misalignment: small models invent plausible tool names that are not in the schema, apparently from naming habits learned in pretraining. — [PA-Tool, arXiv 2510.07248 (ACL 2026)](https://arxiv.org/abs/2510.07248)

### Inferences
- LFM2.5-8B-A1B's Tau² Retail score (39.8) against its Telecom score (88.1) suggests it does well in scripted, procedural domains and poorly in open multi-step ones. Long, branching CLI sessions are likely closer to Retail.
- For coding edits specifically, the A1B model is outside its stated strengths. The 30B-A3B coder class is the realistic floor for SWE-bench-style work at ~50%.

### Gaps
- I could not extract official BFCL v4 per-category rows for Qwen3-4B, Phi-4-mini, Gemma 3, SmolLM3 or Hammer 2.1, or tau-bench numbers for most small models.
- I found no Terminal-Bench or SWE-bench numbers for LFM2/LFM2.5.
- I did not get Qwen3-30B-A3B (non-coder) BFCL or tau2 numbers from a primary source.

## Interventions with measured effects

### Takeaway
The best-supported gains are:
- Fine-tuning with LoRA SFT on curated, positive, verified trajectories (large in-distribution gains).
- Pruning or retrieving tools so only the relevant ones are shown.
- Renaming tools to pretraining-familiar names (+17%).
- Constraining output to declared tool names.

Two interventions have mixed or negative evidence:
- Hard JSON-schema constrained decoding fixes syntax but can halve semantic accuracy on very small models.
- Generic error messages hurt (-9.6 points).

Forced "reason before acting" carries an accuracy cost on hard tasks.

### Cited Findings
- **Fine-tuning, SFT vs RL** (six Qwen3 models, 0.6B-32B; Sep 2026; abstract):
  - LoRA SFT won 15 of 18 in-distribution settings.
  - GRPO won 29 of 54 cross-dataset settings, but by under 1 point on average. SFT followed by GRPO was rarely best.
  - LoRA beat full fine-tuning, which the authors attribute to better preservation of pretrained agentic behaviour.
  - Mixing datasets gave consistently strong transfer.
  — [arXiv 2609.17848](https://arxiv.org/abs/2609.17848)
- **Effect-aware LoRA on Qwen3-4B** (tools declare their effects, idempotence and read/write resources; Oct 2026):
  - Task success: 53% to 99% in distribution, 52% to 81% held out, 74% to 83% unseen domain.
  - Output tokens dropped to about one third of the base model's.
  - Pitfall: refusal templates in public tool-use corpora taught the model not to call tools. BFCL non-live accuracy fell from 88.0 to 31.4; filtering the templates restored it to 84.8.
  - Training on verified negatives (suppression or preference objectives) added nothing over SFT alone. Targeted positive examples moved exactly the behaviour they demonstrated.
  — [arXiv 2610.35981](https://arxiv.org/abs/2610.35981)
- **Targeted SLM fine-tune on ToolBench:** 77.55% pass rate vs. a ChatGPT-CoT baseline at 26.00% (Dec 2025). — [arXiv 2512.15943](https://arxiv.org/abs/2512.15943)
- **Schema renaming, no training (PA-Tool):** tool-use accuracy up to +17% on MetaTool and RoTBench, and schema-misalignment errors cut by 80%. — [arXiv 2510.07248](https://arxiv.org/abs/2510.07248)
- **Fewer tools:**
  - Adding tools degraded performance across Claude, Llama and Command-r-plus. — [CONFETTI, arXiv 2506.01859](https://arxiv.org/pdf/2506.01859)
  - Pruning irrelevant tools "has a greater impact for smaller models", and hard-masking the toolset gave the highest accuracy for small models. — [Dynamic Tool Dependency Retrieval, arXiv 2512.17052](https://arxiv.org/pdf/2512.17052)
  - Prompt-embedded schemas declined sharply as the tool count grew. — [MCPVerse, arXiv 2508.16260](https://arxiv.org/pdf/2508.16260)
- **Constrained decoding:**
  - *Constraint Tax* (Qwen2.5-0.5B/1.5B, SmolLM2-1.7B; 15k generations). Hard schema decoding raised validity from 61.5% to 100% but cut answer accuracy from 19.7% to 11.0%. On a calendar tool-call task, Qwen2.5-1.5B dropped from 91.5% executable accuracy (prompt-only JSON) to 48.0% under the hard tool schema. — [arXiv 2605.26128](https://arxiv.org/abs/2605.26128)
  - Five models, 0.6-4B. Validity rose from 78.6-92.9% to 100% with Outlines or XGrammar. Type-coercion failures were fully fixed; multi-step function-calling semantics were not. — [arXiv 2609.23742](https://arxiv.org/abs/2609.23742)
  - On-device study, 0.5B-8B. Constraints enforce syntax but don't reliably improve semantics and may hurt small models or complex grammars. Tool calling is a case where constraints work well. — [IJCAI 2026](https://www.ijcai.org/proceedings/2026/0267.pdf)
  - Counterpoint: restricting output to a grammar over declared tool names gives small models a large gain, framed as "repair, not improvement". — [arXiv 2608.13959](https://arxiv.org/pdf/2608.13959)
- **Thinking and reasoning:**
  - Reason-then-Act "incurs a disproportionate accuracy cost on hard tasks".
  - Whether a tool is needed can be linearly decoded from hidden state (AUROC 0.89-0.96), better than the models' verbalised reasoning.
  - Probe&Prefill cut tool calls by 38% at a 1.7% accuracy loss.
  — [arXiv 2605.09252 (NeurIPS 2026)](https://arxiv.org/abs/2605.09252)
  - Separately, IFFC frames function calling as plain instruction-following handled by a dedicated small model. It reports beating native and prompt-based function calling, especially on reasoning models, and staying robust under aggressive quantization (abstract, no numbers). — [arXiv 2608.22472](https://arxiv.org/abs/2608.22472)
- **Edit formats:**
  - Aider uses "whole" file output for lesser-known models as "the easiest format for an LLM to use". — [Aider edit formats](https://aider.chat/docs/more/edit-formats.html)
  - Anecdote (one task, one author, Jun 2026): qwen3-coder:30b passed 100/100 with whole and 0/100 with diff. devstral and qwen2.5-coder:14b passed with both. — [lostechies blog](https://lostechies.com/erichexter/2026/06/03/local-llm-bench-part-4-harness-optimization/)
- **Error feedback design:**
  - Six instruction-tuned checkpoints, 135M-1.7B. Keeping the failed call verbatim in context raised the probability of repeating it from 0.06 to 0.54; 83% of the effect came from the call's surface form. Replacing the call with a runtime-generated failure description removed 76% of the effect. — [Feedback That Backfires, arXiv 2608.23651](https://arxiv.org/pdf/2608.23651)
  - 15 models, 0.36-8B, including Llama 3.1 8B. — [Retry, Repeat or Quit, arXiv 2612.08648 (Dec 2026)](https://arxiv.org/abs/2612.08648)
    - Repetition of failures that should not be retried ranged from 0% to 70% by model, and family mattered more than size. At ~1.7B, SmolLM2 repeated 38% and Qwen 0%.
    - 87% of repeats were invalid-argument calls. Only 22.4% of outages were retried.
    - Removing the failed call cut pooled repetition by 5.0 points and loops from 22.6% to 14.9%, but raised Llama 3.1 8B repetition from 21% to 61%.
    - Generic error messages cut success by 9.6 points (p<0.001). A "don't repeat" instruction and a loop guard had no significant effect.

### Inferences
- For a CPU harness, use specific error messages that state what was wrong with the arguments, not generic "error" strings.
- Constrain the tool name and call envelope (a grammar over declared names), but avoid deep hard-schema constraints on free-text arguments.
- Expose a small, per-step tool subset.
- Prefer whole-file or whole-function replacement over exact-match search/replace edits for small models.

### Gaps
- I found no controlled study isolating few-shot examples, shorter tool descriptions or temperature for small-model agents.
- No measured thinking on/off ablation specifically for LFM2.5. It always reasons, so it can't be toggled.
- No measured data on "agentic distillation" for LFM-class models.

## Liquid AI's guidance for LFM2/LFM2.5 tool use

### Takeaway
Liquid's own guidance:
- Use the chat template's tool support and the native `lfm2` parser.
- Keep the tool list small and descriptions concise.
- Keep the current turn's reasoning in the history.
- Expect sequential or partial multi-calls.
- Explicitly instruct the model not to claim completion without a tool result.
- Sample at temperature 0.2, top_k 80, repetition_penalty 1.05.

### Cited Findings
- Tools are defined as JSON in the system prompt, or via `apply_chat_template(tools=...)`. By default the model writes **Pythonic calls wrapped in `<|tool_call_start|>`…`<|tool_call_end|>`**. JSON calls can be requested in the system prompt. Results go back in the `tool` role. — [LFM2.5-8B-A1B card](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B)
- Recommended sampling: temperature 0.2, top_k 80, repetition_penalty 1.05. Assistant turns contain an explicit chain of thought, and the example uses max_new_tokens=8192. — [LFM2.5-8B-A1B card](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B)
- Tool-use docs (quotes):
  - Add "Output function calls as JSON" to force JSON for LFM2/LFM2.5.
  - "Only include tools relevant to the current request, write clear, concise descriptions, and remove unused tools."
  - "Tool definitions consume context tokens."
  - Use defer loading plus a tool-search tool for large catalogs.
  - "Keep the assistant's content and reasoning from the current tool-use turn in the history."
  - "The first response may contain only one of the requested calls", so loop until all are done.
  - Example instruction: "Do not claim that an action has completed without a tool result."
  - `function.arguments` must be a mapping, so `json.loads` it before templating.
  — [docs.liquid.ai tool use](https://docs.liquid.ai/lfm/key-concepts/tool-use)
- Serving: vLLM uses `--enable-auto-tool-choice --tool-call-parser lfm2`. — [vLLM recipe](https://recipes.vllm.ai/LiquidAI/LFM2.5-1.2B-Instruct)
- With llama.cpp, LFM2.5 may emit several calls at once, and tool_choice supports auto/none/required/specific. — [Liquid llama.cpp function-calling docs](https://docs.liquid.ai/deployment/on-device/llama-cpp/function-calling.md)
- Recommended use cases: agentic workflows, tool use, structured outputs, on-device assistants. Not recommended: heavy programming. — [LFM2.5-8B-A1B card](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B)
- Secondary: a blog says Liquid names Hermes Agent, OpenClaw and Pi as harnesses used in training. Unverified. — [flowith](https://flowith.io/blog/lfm2-5-2-6b-tool-calling-agent-harness-guide/)

### Inferences
- If the harness, or LM Studio's parser, does not recognise LFM's Pythonic special-token format, calls will surface as plain text. Asking the model to "output JSON" without the server parsing it would likewise produce JSON-as-text.
- Matching the native format plus parser is the first fix.

### Gaps
- I found no Liquid-published agent or coding benchmark for 8B-A1B beyond BFCL and Tau², and no guidance on edit formats.

## Evidence on observed failure modes

### Takeaway
Each failure mode in the logs has some published evidence:
- Tool calls written as text: a format/parser mismatch.
- False success claims: documented across models, with Liquid explicitly prompting against them.
- Repeated or failed edits: tied to how errors are fed back and to diff-format difficulty.
- Ineffective minimal edits: no evidence found for small models specifically.

### Cited Findings
- **Tool calls as text:** LFM's default is Pythonic within special tokens, and the vLLM `lfm2` parser converts these to OpenAI tool_calls. — [model card](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B); [vLLM recipe](https://recipes.vllm.ai/LiquidAI/LFM2.5-1.2B-JP-202606)
- **Hallucinated success:**
  - Liquid's docs recommend the instruction "Do not claim that an action has completed without a tool result". — [docs.liquid.ai](https://docs.liquid.ai/lfm/key-concepts/tool-use)
  - In frontier agents, 52.8% of incomplete runs explicitly claimed completion and a further 27.5% left the gap undisclosed. — [OverclaimBench, arXiv 2609.20812](https://arxiv.org/html/2609.20812v3)
  - A survey classes this as "execution hallucination". — [arXiv 2509.18970](https://arxiv.org/pdf/2509.18970)
  - "False Completion After Failed Tool Actions" studies the same thing with a pinned local model; I could not see its results. — [arxivsignals 2612.08482](https://arxivsignals.io/papers/2612.08482)
- **Repeated failed calls and edits:** see the Feedback That Backfires and Retry/Repeat/Quit numbers above (87% of repeats are invalid-argument calls). — [arXiv 2612.08648](https://arxiv.org/abs/2612.08648)
- **Exact-match edit failures:** Aider defaults lesser-known models to whole-file output. — [Aider](https://aider.chat/docs/more/edit-formats.html)
  - Anecdotally, qwen3-coder:30b scored 0/100 with diff and 100/100 with whole. — [lostechies](https://lostechies.com/erichexter/2026/06/03/local-llm-bench-part-4-harness-optimization/)
- **Hallucinated tool names:** cut 80% by renaming the schema. — [arXiv 2510.07248](https://arxiv.org/abs/2510.07248)

### Inferences
- Several harness-level checks follow from this evidence:
  - Verify claims of success against actual tool results.
  - Reject or flag final answers in turns that made no tool calls.
  - After a failed edit, re-show the current file region rather than echoing the failed call verbatim.

### Gaps
- I found no study measuring "minimal edits that don't fix the problem" for small models specifically.
- I found no small-model rate for false-success claims; the measured rates are for frontier models.
