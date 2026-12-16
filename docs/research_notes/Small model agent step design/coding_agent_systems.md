# Coding/CLI agent systems: loop design, tool/edit interfaces, context handling and verification, with lessons for a weak local model (LFM2.5-8B-A1B, CPU-only, ~58 tok/s prompt reading)

Research date: 2026-12-16. All sources fetched this session unless marked otherwise. Dates are given per source.

## Agentless (localize -> repair -> validate)

### Takeaway
Agentless (UIUC, arXiv 2407.01489, v2 29 Oct 2024) replaces the free-form agent loop with a fixed three-phase pipeline. The LLM never chooses its next action. It made 32.0% on SWE-bench Lite at $0.70 per issue with GPT-4o, beating most agents of its time. Most of the gain came from sampling many cheap candidates and then filtering them with execution (reproduction and regression tests) plus majority voting. That is the pattern that best fits a weak model: it shifts work from model reasoning to the harness and to repeated sampling.

### Cited Findings
- **Phase 1, hierarchical localization.**
  - (a) The LLM gets a tree-style repo structure plus the issue and names the top-N suspicious files.
  - (b) In parallel, the LLM marks irrelevant folders. The remaining files are chunked at 512 tokens with no overlap and embedded with text-embedding-3-small for cosine retrieval. The final file set is the intersection of the two lists, top 3 by default.
  - (c) Each file is compressed to a "skeleton" (class/function headers, fields, method signatures, comments), and the LLM picks the relevant classes and functions.
  - (d) The LLM sees the full code of those elements and outputs precise edit locations (lines, functions or classes). Four independent location samples are taken per issue. — [Agentless arXiv 2407.01489](https://arxiv.org/html/2407.01489)
- **Phase 2, repair.** Each edit location gets about ±10 lines of context. The LLM emits Search/Replace diffs, which the authors chose because they are smaller and less error-prone than full-file rewrites. Each location set gets 10 patches (1 greedy plus 9 at temperature 0.8), for 40 candidates per issue. — [Agentless](https://arxiv.org/html/2407.01489)
- **Phase 3, validation.**
  - The LLM writes a reproduction test, sampled 40 times. A test is kept only if it prints "Issue reproduced" on the unpatched repo, and the most frequent normalized test is chosen.
  - Existing regression tests are run, after the LLM filters out tests that the fix may legitimately change.
  - Selection order: patches with the fewest regression failures, then those that pass the reproduction test, then AST-normalized majority vote. — [Agentless](https://arxiv.org/html/2407.01489)
- **Results.** 96/300 (32.00%) on SWE-bench Lite. Average cost $0.70 and about 78K tokens per issue. 38.80% (194/500) on SWE-bench Verified with GPT-4o. Correct-location rates were 69.7% at file level, 52.0% at function level and 35.3% at line level. — [Agentless](https://arxiv.org/html/2407.01489)
- **Localization ablations.** Ground-truth file found: prompting only 78.67%, embeddings only 67.67%, combined 81.67%. Skeleton input beat full-file input (58.33% vs 53.67%) and cost $0.02 vs $0.15. — [Agentless](https://arxiv.org/html/2407.01489)
- **Sampling ablations.** Four location sets × 10 samples resolved 96 issues, versus 88 for one greedy location × 40 samples. Gains plateau near 40 samples. The union of all candidates could solve 126 issues (42%), so selection is the bottleneck. — [Agentless](https://arxiv.org/html/2407.01489)
- **Selection ablations.** Majority vote alone: 77 (25.67%). Plus regression filtering: 81 (27.0%). Plus reproduction tests: 96 (32.0%), for about $0.25 extra. One reproduction test gave 90; 40 tests gave 96. — [Agentless](https://arxiv.org/html/2407.01489)
- **RAG baseline.** A BM25 retrieval baseline got only 2.67% to 4.33% on Lite, so naive retrieve-then-generate is far worse than structured localization. — [Agentless](https://arxiv.org/html/2407.01489)

### Inferences
- For a ~1B-active model, Agentless-style phases are attractive. Each phase is a single narrow prompt, such as "pick files from this tree" or "pick functions from these skeletons," rather than a long multi-turn trajectory. Skeleton compression also cuts the prompt-reading cost, which matters a lot at 58 tok/s.
- The cost is sample count. 40 patches plus 40 tests is too slow on CPU, so a local design probably needs far fewer samples (for example 3 to 5) with execution-based filtering kept. The paper's 1-test vs 40-test result (90 vs 96) suggests most of the value survives with few tests.

### Gaps
- No Agentless evaluation with sub-10B models was found in this session.

## SWE-agent: Agent-Computer Interface (ACI) findings, and mini-SWE-agent

### Takeaway
SWE-agent (arXiv 2405.15793, NeurIPS 2024) showed that interface design matters as much as the model. Its ablations give three concrete numbers: a 100-line viewer window, search results capped and summarized, and an edit command guarded by a linter. Each of these alone moved GPT-4 Turbo by 3 to 8 points on an 18% baseline. Keeping only the last 5 observations in full also beat full history. mini-SWE-agent later showed that roughly 100 lines of bash-only agent can score above 74% on Verified with frontier models.

### Cited Findings
- **ACI components.**
  - `find_file`, `search_file` and `search_dir` return summarized results capped at 50 matches, and broader queries get a prompt to refine the search.
  - The file viewer shows 100 lines at a time with line numbers, the path, the total line count and omitted-line counts. Navigation is via `open`, `goto`, `scroll_up` and `scroll_down`.
  - `edit` replaces a line range (start, end, text) in one step and re-displays the file.
  - A flake8 lint guardrail reverts edits that introduce syntax errors and shows the error, the attempted edit and the original code.
  - Only the last 5 observations are shown in full, and older ones collapse to a single line. — [SWE-agent arXiv 2405.15793](https://arxiv.org/html/2405.15793)
- **Ablations** (SWE-bench Lite, GPT-4 Turbo, 18.0% default). — [SWE-agent](https://arxiv.org/html/2405.15793)
  - Editor: edit without linting 15.0%; no edit command 10.3%.
  - Search: iterative search 12.0%; no search tools 15.7%; summarized search 18.0%.
  - File viewer: 30 lines 14.3%; full file 12.7%; 100 lines 18.0%.
  - Context: full history 15.0%; last-5 observations 18.0%; no demonstration 16.3%.
- **Main results.**
  - GPT-4 Turbo: 18.00% on Lite ($1.67 per issue) and 12.47% on full SWE-bench.
  - Claude 3 Opus: 13.00% on Lite.
  - Shell-only GPT-4 Turbo: 11.00% on Lite, and 7.33% without a demonstration. The ACI's relative gain over shell-only was 64%. — [SWE-agent](https://arxiv.org/html/2405.15793)
- **mini-SWE-agent.**
  - Bash only, with no tools other than bash and no use of the model's tool-calling interface.
  - Linear history: each step is appended, so the trajectory equals the prompt.
  - Each action runs as an independent `subprocess.run` with no persistent shell, which makes sandboxing easy.
  - The agent class is about 100 lines of Python. The README claims ">74% on SWE-bench verified" without naming the model, and positions the tool for FT/RL work. The page shows no date; it is v2 with "© 2026". — [mini-SWE-agent GitHub](https://github.com/SWE-agent/mini-swe-agent)

### Inferences
- SWE-agent's ablations directly support several weak-model design choices:
  - Windowed views of about 100 lines. A full file overwhelmed even GPT-4T; 30 lines was too little context.
  - Search tools that summarize and refuse over-broad queries.
  - A lint gate that rejects broken edits before they land.
  - Collapsing old observations.
- These help a small model even more because they cap prompt growth. At 58 tok/s, a 100-line window of about 1.5K tokens costs about 25 s to read, while a full 1,000-line file would cost minutes.
- mini-SWE-agent's high score depends on frontier models. For a weak model, bash-only removes the structural guardrails that SWE-agent showed are worth points. The shell-only baseline lost about 7 points even with GPT-4T.

### Gaps
- No mini-SWE-agent bash-only leaderboard numbers for small models were retrieved; the leaderboard page was not fetched.

## OpenHands: agent loop and condensers, with published comparisons

### Takeaway
OpenHands' default LLM-summarizing condenser keeps the first events plus recent events and summarizes the middle when history exceeds a size threshold. On its own SWE-bench Verified subset it roughly halved per-turn cost with no loss in solve rate (54% vs 53%). An independent study (The Complexity Trap, 2025) found that simple observation masking, which replaces old tool outputs with placeholders, matches or beats LLM summarization at similar cost savings. Summaries also lengthened trajectories.

### Cited Findings
- **Condenser mechanics (OpenHands blog, 9 Apr 2025).**
  - Condensation triggers past a size threshold, not on every turn.
  - Older interactions are summarized into the user's goals, progress made and remaining work, plus critical files and failing tests. Recent exchanges stay intact.
  - Running only at intervals amortizes prompt-cache rebuilds.
  - Claimed results: up to 2× lower per-turn cost; about 54% solved vs about 53% baseline on a Verified subset; the only downside was more turns. — [OpenHands blog](https://openhands.dev/blog/openhands-context-condensensation-for-more-efficient-ai-agents)
- **SDK docs.** The example configures `LLMSummarizingCondenser(max_size=10, keep_first=2)`, where `keep_first` preserves the system prompt and initial user messages. Custom condensers subclass `RollingCondenser` or `CondenserBase`. The docs claim "up to 2x" per-turn cost reduction and "equivalent or better" performance. — [OpenHands SDK condenser guide](https://docs.openhands.dev/sdk/guides/context-condenser)
- **The Complexity Trap** (arXiv 2508.21433, v3 27 Oct 2025): observation masking vs LLM summary on SWE-agent, SWE-bench Verified.
  - Qwen3-32B: raw 17.0%; masking 15.0% (−50.9% cost); summary 16.0% (−55.4% cost).
  - Qwen3-Coder-480B: raw 53.4%; masking 54.8% (−52.7% cost); summary 53.8% (−50.4% cost).
  - Gemini 2.5 Flash: raw 32.8%; masking 35.6%; summary 36.0%.
  - Gemini 2.5 Flash (thinking): raw 40.4%; masking 36.4%; summary 31.4%.
  - LLM summary did not consistently beat masking. — [Complexity Trap](https://arxiv.org/html/2508.21433)
- **Window and trajectory details.** The masking window was M=10 turns for SWE-agent but had to be re-tuned to M=58 for OpenHands, which keeps retry turns. Summaries lengthened trajectories: 52 turns vs 44 with masking for Gemini Flash, and about 15% longer than raw for Qwen3-Coder. The authors suggest summaries encourage the agent to keep going, and summary calls added up to about 7% of cost. A hybrid (mask early, summarize late) gained 2.6 points over raw. — [Complexity Trap](https://arxiv.org/html/2508.21433)

### Inferences
- For a slow local model, observation masking is the better default. It needs no extra model call (a summary call would be very expensive at 58 tok/s prompt reading), it is deterministic, and it performed as well as summarization.
- The weakest open model in the study (Qwen3-32B non-thinking) lost about 2 points with masking. Small models may need the masking window tuned, or key facts (file paths, failing test names) kept outside the masked region in a pinned scratchpad.

### Gaps
- The OpenHands condenser types beyond LLMSummarizing (e.g. ObservationMasking, RecentEvents, AmortizedForgetting, LLMAttention, StructuredSummary) were not confirmed from the fetched docs page.
- The OpenHands CodeAct loop and event-stream internals were not fetched.

## Aider: architect/editor, edit formats, repo map, and small-model evidence

### Takeaway
Aider defaults "lesser known" models to the `whole` format, where the model rewrites the full file, because it is the easiest for an LLM to follow. On Aider's (retired) edit leaderboard, every small open model listed used `whole` and hit about 98 to 100% format compliance. Splitting reasoning (architect) from formatting (editor) raised scores for every pair tested, including same-model pairs. One 2026 local benchmark found that a model scoring 0/100 with `diff` scored 100/100 with `whole`.

### Cited Findings
- **Edit formats.**
  - `whole`: returns the full updated file. It is simplest but slow and token-heavy.
  - `diff`: search/replace blocks with git-conflict-style markers, with the path before the fence.
  - `diff-fenced`: the path goes inside the fence; used for Gemini, which mis-fences.
  - `udiff`: a simplified unified diff, used for GPT-4 Turbo to curb "lazy coding" comments such as `# ... original code here ...`.
  - `editor-diff` and `editor-whole`: streamlined prompts for the editor in architect mode. — [Aider edit formats](https://aider.chat/docs/more/edit-formats.html)
- **Edit leaderboard (retired, replaced by polyglot).** Aider says `whole` "is the easiest for an LLM to use, but it uses a lot of tokens and may limit how large a file can be edited" and is the default for lesser-known models. Small-model rows (% correct / % correct format / format):

  | Model | % correct | % correct format | Format |
  |---|---|---|---|
  | Qwen2.5-Coder-7B-Instruct | 57.9% | 100% | whole |
  | qwen2.5-coder:7b q8_0 | 51.9% | 100% | whole |
  | Qwen2.5-Coder-14B | 69.2% | 100% | whole |
  | Qwen2.5-Coder-32B | 71.4% | 94.7% | diff |
  | Qwen2.5-Coder-32B (ollama) | 72.9% | 100% | whole |
  | llama-3.1-8b-instruct | 37.6% | 100% | whole |
  | codestral-22B Q4_K_M | 48.1% | 100% | whole |

  Note that Qwen2.5-Coder-32B complied with the format less often in diff (94.7%) than in whole (100%). — [Aider edit leaderboard](https://aider.chat/docs/leaderboards/edit.html)
- **Architect/editor mode (26 Sep 2024).** The architect describes the solution in plain text, and the editor turns it into well-formed edits. Results:
  - o1-preview + o1-mini/DeepSeek (whole): 85.0% vs 79.7% solo.
  - gpt-4o-mini + gpt-4o-mini (whole): 60.2% vs 55.6% solo.
  - gpt-4o + gpt-4o: 75.2% vs 71.4%.
  - Sonnet + Sonnet: 80.5% vs 77.4%.

  Even same-model two-pass beat a single pass. — [Aider architect blog](https://aider.chat/2024/09/26/architect.html)
- **Repo map (22 Oct 2023).**
  - Tree-sitter parses files to find definitions and references, using adapted `tags.scm` queries.
  - A graph-ranking algorithm over a file-dependency graph promotes heavily referenced identifiers.
  - The map is trimmed to the `--map-tokens` budget (default 1K tokens).
  - It shows classes, attributes and function signatures, with elisions marked ⋮. — [Aider repo map](https://aider.chat/2023/10/22/repomap.html)
- **Local harness benchmark (Los Techies, 3 Jun 2026, single-task A/B, 16 GB VRAM).**
  - qwen3-coder:30b scored 0/100 with `diff` and 100/100 with `whole`. devstral and qwen2.5-coder:14b passed with both.
  - Ollama's default `num_ctx=2048` filled within 2 to 3 turns and caused failures that looked like confusion but were truncation.
  - `/no_think` worked for qwen3.
  - Architect mode with two local models timed out because of model swapping.
  - Pre-scaffolding the project raised qwen3-coder from 0/100 to 90/100. — [Los Techies local LLM bench part 4](https://lostechies.com/erichexter/2026/06/03/local-llm-bench-part-4-harness-optimization/)

### Inferences
- For LFM2.5-8B-A1B, use `whole`-file output for small files and a search/replace format only with strict validation and a retry. The 2026 anecdote shows that a format failure can mask a capable model completely.
- Because `whole` is costly on large files and decoding is slow on CPU, a hybrid is reasonable: rewrite only a function-sized span selected by the harness (Agentless-style edit locations). This keeps the simplicity of "whole" while bounding output tokens.
- Architect/editor with the same small model (two passes) is supported by the gpt-4o-mini result (+4.6 points). On a single CPU model it avoids swap costs, but it doubles the calls.
- A 1K-token repo map is a cheap, compact way to give a small model global context (about 17 s of prompt reading at 58 tok/s).

### Gaps
- That the repo map uses PageRank specifically is not stated in the 2023 article fetched. It is widely reported to use networkx PageRank in `repomap.py`, but this was not verified this session.
- Aider's lint/test-after-edit loop (`--auto-lint`, `--test-cmd`, `--auto-test`) and per-model settings YAML were not fetched. The Los Techies post confirms that `.aider.model.settings.yml` sets `edit_format` per model.
- Polyglot leaderboard numbers for <10B models were not retrieved.

## Claude Code, Codex CLI, Goose, smolagents (CodeAct), OpenCode/Cline

### Takeaway
The commercial CLI agents share one loop: gather context, act, verify by running tests or commands, repeat. They add context hygiene on top: auto-compaction into a summary, project instruction files (CLAUDE.md/AGENTS.md), on-demand loading of skills and tools, and subagents with isolated context windows that return only a summary. smolagents argues for code-as-action instead of JSON tool calls, based on CodeAct (up to 20% higher success across 17 LLMs).

### Cited Findings
- **Claude Code loop.**
  - Three blended phases: gather context, take action, verify results.
  - Example flow: run tests → read errors → search → read → edit → rerun tests.
  - Tool categories: file operations, search (glob/regex), execution, web, and code intelligence (type errors after edits via plugins). — [Claude Code: How it works](https://code.claude.com/docs/en/how-claude-code-works)
- **Claude Code context handling.**
  - Auto-compaction summarizes the conversation near the window limit, keeping requests and key code snippets, though early instructions may be lost. A "Compact Instructions" section in CLAUDE.md or `/compact <focus>` steers what is kept.
  - Auto-compaction stops after a few attempts if a single huge output refills the context ("thrashing" guard).
  - MCP tool definitions are deferred and loaded on demand via tool search.
  - Skill bodies load only when used.
  - Subagents run in a fresh context and return only a summary.
  - File checkpoints allow rewind. — [Claude Code docs](https://code.claude.com/docs/en/how-claude-code-works)
- **Codex CLI (provisional, mostly third-party sources).**
  - Edits are emitted as `apply_patch` diffs in a V4A patch format rather than full rewrites.
  - `update_plan` is a built-in plan tool. A third-party post claims it became opt-in in Aug 2026; this is unverified.
  - AGENTS.md is read from the global config and from each directory between the git root and cwd, with closer files overriding.
  - The compaction threshold is set by `model_auto_compact_token_limit`. — [OpenAI Codex prompting guide (cookbook)](https://developers.openai.com/cookbook/examples/gpt-5/codex_prompting_guide); [Codex CLI tool surface reference (third-party, Jun 2026)](https://codex.danielvaughan.com/2026/06/03/codex-cli-built-in-tool-surface-complete-reference-shell-file-search-image-multi-agent/); [update_plan opt-in post (third-party, Aug 2026)](https://codex.danielvaughan.com/2026/08/31/codex-cli-update-plan-tool-opt-in-external-planning-competing-surfaces/); [Codex context research (third-party)](https://lin-guanguo.github.io/llm-memory-research/codex-context.research/)
- **smolagents.**
  - Loop: `memory=[task]; while llm_should_continue(memory): action=llm_get_next_action(memory); obs=execute(action); memory += [action, obs]`.
  - The framework includes a parser, error logging and retry.
  - It argues code actions beat JSON for composability, object management, generality and training-data representation.
  - It advises using deterministic workflows rather than agents whenever the workflow can be fixed in advance ("regularize towards not using any agentic behaviour"). — [smolagents: intro to agents](https://huggingface.co/docs/smolagents/conceptual_guides/intro_agents)
- **CodeAct** (arXiv 2402.01030, ICML 2024, v4 7 Jun 2024). Executable Python actions gave "up to 20% higher success rate" than JSON/text actions across 17 LLMs. CodeActAgent was fine-tuned from Llama2 and Mistral on 7K multi-turn CodeActInstruct trajectories. — [CodeAct arXiv](https://arxiv.org/abs/2402.01030)

### Inferences
- Pieces that transfer to a weak local model:
  - Deferred, on-demand tool and skill loading, which shrinks the fixed prompt that must be re-read each turn (critical at 58 tok/s, unless the KV prefix cache is reused).
  - A visible plan/todo list kept by the harness as state, not by the model's memory.
  - A thrashing guard on huge outputs.
- Subagents with isolated context and summaries are less useful on one CPU, since every subagent re-reads its own prompt serially. Narrow sub-calls, like Agentless phases, are the cheap version.
- Code-as-action evidence comes from larger models. For a ~1B-active model, writing correct Python is itself the failure point. A small, strictly validated action grammar may be safer, but this is untested.

### Gaps
- Goose (Block): the context-management docs URL returned 404, and no Goose mechanics (auto-compaction threshold, lead/worker model, recipes, subagents) were verified this session.
- OpenCode and Cline: not researched within the tool budget.
- Claude Code TodoWrite and subagent tool specifics come only from the general docs page. The tools-reference page was not fetched.
- Codex's official `apply_patch` grammar text was not retrieved (the GitHub `prompt.md` path returned 404).

## Which designs have been evaluated with small open models (<10B or small MoE), and what happened?

### Takeaway
Off-the-shelf small models do very poorly in full agent scaffolds: Qwen3-8B base scored 7.6% on Verified in OpenHands. The large jumps came from fine-tuning on agent trajectories in a specific scaffold, reaching 42.2% for SWE-Lego-Qwen3-8B and 49.6% with a verifier and 16 parallel rollouts. In edit-format tests, 7B to 14B models do fine with `whole`-file edits on single-file tasks, and harness factors (context size, format, scaffolding) can swing local results from 0 to 100%.

### Cited Findings
- **SWE-Lego** (arXiv 2601.01426, 4 Jan 2026; OpenHands scaffold; hack-free SWE-bench Verified).
  - SWE-Lego-Qwen3-8B: 42.2% (49.6% with TTS@16 and a generative verifier).
  - SWE-Lego-Pangu-7B: 40.4%.
  - Other <10B models: Klear-Agent-8B 39.0%; SWE-Dev-7B 23.4%; SWE-Mirror-LM-7B 22.8%; Lingma-SWE-GPT-7B 18.2%; SWE-agent-LM-7B (SWE-smith data) 15.2%; SWE-Gym-7B 10.6%; base Qwen3-8B 7.6%. — [SWE-Lego](https://arxiv.org/html/2601.01426v1)
- **SWE-Lego scaling and training findings.**
  - Sequential scaling saturates around 100 to 140 turns.
  - Turn count correlates strongly and negatively with resolve rate (r = −0.95).
  - Step-level error masking (no loss on failed tool steps) adds about 2 points at 8B.
  - Failure modes shift during training from "failed to reproduce" to "ran out of turns" to "incorrect implementation/localization". — [SWE-Lego](https://arxiv.org/html/2601.01426v1)
- **SWE-Gym and SWE-smith.** SWE-Gym fine-tuned Qwen2.5-Coder-32B on 491 trajectories to reach 20.6% on Verified, or 32.0% with a verifier. SWE-smith's SWE-agent-LM-32B reached 40.2% on Verified with SWE-agent. Both flagship results are at 32B. — [SWE-Gym arXiv 2412.21139](https://arxiv.org/html/2412.21139v2); [SWE-smith arXiv 2504.21798](https://arxiv.org/abs/2504.21798) (figures from search snippets)
- **Complexity Trap.** Qwen3-32B (non-thinking) scored only 17% raw on Verified in SWE-agent and lost points under both context strategies. Thinking mode helped (23%). — [Complexity Trap](https://arxiv.org/html/2508.21433)
- **Aider whole-format results.** Qwen2.5-Coder-7B scored 57.9% and Llama-3.1-8B 37.6% on Aider's edit benchmark, both with 100% format compliance in `whole`. — [Aider edit leaderboard](https://aider.chat/docs/leaderboards/edit.html)
- **Local MoE (Los Techies, 3 Jun 2026).** qwen3-coder:30b (a small-active MoE, ~3B active) failed totally with `diff` and succeeded with `whole`. It went from 0 to 90/100 when given a pre-built project scaffold. — [Los Techies](https://lostechies.com/erichexter/2026/06/03/local-llm-bench-part-4-harness-optimization/)

### Inferences
- A ~1B-active model like LFM2.5-8B-A1B is below even base Qwen3-8B in capability, so expect near-zero success on open-ended multi-turn repo agents without fine-tuning. The evidence favors three things:
  - Constraining the task into fixed pipeline steps (Agentless), each one short.
  - Harness-side guardrails from SWE-agent: windowed viewer, capped search, lint-gated edits and masked old observations.
  - Execution-based selection among a few samples instead of trusting one trajectory.
- The r = −0.95 turn/resolve correlation and the 100 to 140 turn saturation suggest hard turn budgets with early stopping and retrying. Long trajectories mostly signal failure.
- Pre-scaffolding (the harness creating files and structure) and a generous context setting are cheap, high-impact fixes for local models.

### Gaps
- No published SWE-bench-style evaluation of a ~1B-active MoE (such as LFM2-8B-A1B) in any of these scaffolds was found.
- The SWE-smith 7B and SWE-Gym 7B numbers come via SWE-Lego's comparison table, not their original papers.
- No mini-SWE-agent or Aider polyglot numbers for <10B models were retrieved.
