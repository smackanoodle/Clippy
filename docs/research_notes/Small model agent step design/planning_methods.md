# LLM Agent Planning, Task Decomposition and Replanning: Mechanics, Results, Weak-Model Evidence

Scope: ADaPT, AdaPlanner, Reflexion, ReWOO, Plan-and-Act, LLM+P, Tree of Thoughts, Voyager, Self-Refine, LATS, plus the evidence on self-correction. Target use: a CLI/coding agent running LFM2.5-8B-A1B (about 1B active params, CPU only, about 58 tok/s prompt reading, about 20 tok/s generation).
Sources are the arXiv full-text HTML versions, fetched 2026-12-16. Dates are the arXiv v1 submission month.

## Q1. How does each method work step by step, what did it find, and on which models?

### Takeaway
All of these methods get their gains from one of three things: (a) a structured plan or code format that limits what the model can do wrong (AdaPlanner, ReWOO, LLM+P); (b) decomposing or replanning only when something fails (ADaPT, AdaPlanner); (c) retries or search driven by an external signal (Reflexion, LATS, Voyager, ToT). Almost every headline number came from GPT-3.5, GPT-4 or 70B models. The only sub-10B results are ReWOO's distilled 7B planner and Plan-and-Act's fine-tuned Llama-3.1-8B.

### Cited Findings

**ADaPT: As-needed Decomposition and Planning (Prasad et al., Nov 2023, NAACL 2024 Findings)**
- Loop: (1) the executor LLM tries the whole task with ReAct-style iterative actions. (2) The executor self-reports "task completed" or "task failed", and this self-assessment is the success heuristic. (3) Only on failure is the planner called. It writes a short plan, typically 3-5 steps, joined with "And" logic (all steps must succeed) or "Or" logic (any one succeeding is enough). (4) ADaPT runs recursively on each sub-task until the maximum depth d_max (3 for ALFWorld, 4 for TextCraft) — [ADaPT, arXiv 2311.05772](https://arxiv.org/html/2311.05772v2)
- Test success rates (ALFWorld / WebShop / TextCraft): ReAct 43.3 / 32.0 / 19.0; Plan-and-Execute 43.3 / 17.0 / 27.0; Try-Again-with-ReAct 47.8 / 30.0 / 15.0; Reflexion 57.5 / 35.0 / 32.0; **ADaPT 71.6 / 44.0 / 52.0**. LATS scored 38.0 on WebShop — [ADaPT](https://arxiv.org/html/2311.05772v2)
- Models: GPT-3.5 variants by default (text-davinci-003 on ALFWorld, gpt-3.5-turbo on WebShop, gpt-3.5-turbo-instruct on TextCraft). Also tested: GPT-4, LLaMA-2-70B, Lemur-70B — [ADaPT](https://arxiv.org/html/2311.05772v2)
- Strong-planner plus weak-executor result (ALFWorld dev): a LLaMA-2-70B executor alone scored 20.4, and 43.3 with a GPT-3.5 planner. A GPT-3.5 executor alone scored 38.4, and 58.3 with ADaPT — [ADaPT, Table 4](https://arxiv.org/html/2311.05772v2)
- Cost: the paper reports LLM-call counts comparable to Try-Again and Reflexion, and the planner is called sparingly. Exact counts are only in a figure — [ADaPT](https://arxiv.org/html/2311.05772v2)
- Caveat: the LLM's self-assessed success overestimates true success, by more than 30 points on WebShop. All results are single runs — [ADaPT, App. F](https://arxiv.org/html/2311.05772v2)

**AdaPlanner: Adaptive planning from feedback (Sun et al., May 2023, NeurIPS 2023)**
- The plan is Python code. The LLM writes `solution(agent, start_from=1)`. Each sub-goal has a step label and ends with an `assert` that checks it succeeded — [AdaPlanner, arXiv 2305.16653](https://arxiv.org/html/2305.16653)
- In-plan feedback: an `ask_LLM()` action pulls details (for example an object ID) out of an observation that matched expectations. The plan itself is not changed — [AdaPlanner](https://arxiv.org/html/2305.16653)
- Out-of-plan feedback: replanning happens only when an assertion fails. `report()` returns the current state, the LLM revises the whole plan, and execution resumes from step `start_from` in the same episode rather than restarting ("refine-then-resume") — [AdaPlanner](https://arxiv.org/html/2305.16653)
- Memory, called skill discovery: successful solutions are archived as few-shot exemplars. One is kept only if adding it to the prompt raises the success rate. This roughly doubles ALFWorld success on the harder tasks and adds about 15% on MiniWoB++ — [AdaPlanner](https://arxiv.org/html/2305.16653)
- Results: ALFWorld 91.79% with text-davinci-002, and 80.60% with gpt-3.5-turbo. Baselines: Reflexion 88.06%, ReAct 61.94% (47.76% on gpt-3.5-turbo). MiniWoB++ 92.87% with 59 examples, which the paper describes as about 600x fewer samples than CC-Net (94.00% with more than 23k samples per task) — [AdaPlanner](https://arxiv.org/html/2305.16653)
- **Removing the code interface dropped ALFWorld from 81% to 46% and MiniWoB++ from 93% to 66%.** The authors credit AdaPlanner's robustness on the weaker gpt-3.5-turbo to the constrained code format — [AdaPlanner](https://arxiv.org/html/2305.16653)

**Reflexion: verbal self-reflection memory (Shinn et al., Mar 2023, NeurIPS 2023)**
- Components: an Actor (CoT or ReAct), an Evaluator that scores each trajectory, and a Self-Reflection LLM that turns the score and trajectory into verbal feedback. Each reflection is appended to episodic memory, capped at Ω = 1-3 reflections (1 for code). The loop repeats until the Evaluator says the attempt passed or the trial budget is used up — [Reflexion, arXiv 2303.11366](https://arxiv.org/html/2303.11366)
- Triggers: on ALFWorld, reflection fires when the agent repeats the same action and gets the same response for more than 3 cycles, or takes more than 30 actions. HotpotQA uses a binary exact-match signal. Code uses self-generated unit tests — [Reflexion](https://arxiv.org/html/2303.11366)
- Results: ALFWorld 130/134 tasks (+22% absolute in 12 trials); HotpotQA about +20%; HumanEval 91% pass@1 versus 80% for GPT-4 — [Reflexion](https://arxiv.org/html/2303.11366)
- **Weak model: with StarChat-beta, HumanEval stayed at 0.26 before and after Reflexion.** The authors conclude that "the ability to specify self-corrections is an emergent quality of stronger, larger models" — [Reflexion](https://arxiv.org/html/2303.11366)
- Self-generated test false-positive rate: 16.3% on MBPP Python, 1.4% on HumanEval Python — [Reflexion](https://arxiv.org/html/2303.11366)

**ReWOO: Reasoning WithOut Observation (Xu et al., May 2023)**
- The Planner writes the entire plan up front, before any tool runs, as steps with variables, for example `Plan: ... #E1 = Wikipedia[Jon Raymond Polito]`. Later steps can reference earlier results (`#E2 = LLM[... Given context: #E1]`). Workers run the tools and fill in the variables. The Solver reads the plan and the evidence and writes the answer. Tool observations are never fed back into the planner — [ReWOO, arXiv 2305.18323](https://arxiv.org/html/2305.18323)
- HotpotQA with gpt-3.5-turbo: ReWOO accuracy 42.4 versus ReAct 40.8; **tokens 1,986 versus 9,795 (about 5x fewer)**; $3.97 versus $19.59 per 1k queries. Across six benchmarks: 64% fewer tokens on average and +4.4% absolute accuracy — [ReWOO](https://arxiv.org/html/2305.18323)
- Tool-failure robustness (every tool returns "No evidence found"): ReAct lost 40.8 points and used more tokens; ReWOO lost 29.2 points and used fewer tokens — [ReWOO](https://arxiv.org/html/2305.18323)
- **Small model: Alpaca-7B was LoRA fine-tuned on about 2k planner traces from text-davinci-003, on one RTX 4090, to make "Planner 7B".** The paper says it matches the 25x larger GPT-3.5 on HotpotQA, TriviaQA and StrategyQA. The exact numbers are only in Fig. 7 — [ReWOO](https://arxiv.org/html/2305.18323)

**Plan-and-Act (Erdogan et al., Mar 2025, ICML 2025)**
- A Planner LLM writes a structured high-level plan and a separate Executor LLM turns it into web actions. Both are fine-tuned Llama-3.3-70B-Instruct models. **With dynamic replanning, the Planner updates the plan after every Executor step**, using the current state and the previous plans and actions. The authors say this per-step replanning is inefficient and slow — [Plan-and-Act, arXiv 2503.09572](https://arxiv.org/html/2503.09572v3)
- Ablation on WebArena-Lite (success %, with an executor fine-tuned on synthetic trajectories): no planner (ReAct) 36.97 → base planner 23.63 → fine-tuned planner 20.60 → plus synthetic trajectories 30.30 → plus plan expansion with 10k synthetic plans 39.40 → plus targeted augmentation 43.63 → **plus dynamic replanning 53.94** → plus CoT 57.58 — [Plan-and-Act, Table 1](https://arxiv.org/html/2503.09572v3)
- **An untrained planner made a fine-tuned executor worse (36.97 down to 23.63).** Planning helped only after the planner was trained on large synthetic plan data — [Plan-and-Act, Table 1](https://arxiv.org/html/2503.09572v3)
- Model size: Llama-3.1-8B with CoT scored 53.33, about the same as the 70B without CoT (53.94). QwQ-32B with CoT scored 54.88. On WebVoyager, the 8B scored 58.08% and QwQ-32B 81.36% — [Plan-and-Act, Table 2](https://arxiv.org/html/2503.09572v3)
- The synthetic data was built with GPT-4o (queries and plans), WebRL-Llama-3.1-70B (actor) and an 8B outcome reward model as filter — [Plan-and-Act](https://arxiv.org/html/2503.09572v3)

**LLM+P: classical planner backend (Liu et al., Apr 2023)**
- Loop: the LLM gets a human-written domain PDDL file and one example of a natural-language problem paired with its problem PDDL. It translates the new problem into problem PDDL. Fast Downward solves it (optimal alias with a 200 s limit, or LAMA). The LLM then translates the plan back into natural language. GPT-4 at temperature 0 — [LLM+P, arXiv 2304.11477](https://arxiv.org/html/2304.11477)
- 7 domains × 20 problems. Success, LLM as planner versus LLM+P: Blocksworld 15 vs 90; Grippers 35 vs 95; Storage 0 vs 85; Barman 0 vs 20 (100 counting sub-optimal plans); Floortile 0 vs 0; Termes 0 vs 20 — [LLM+P](https://arxiv.org/html/2304.11477)
- Without the in-context example, the LLM failed to write correct problem files. Most failures came from incomplete problem files, such as missing initial conditions. The domain file must be written by a human — [LLM+P](https://arxiv.org/html/2304.11477)

**Tree of Thoughts (Yao et al., May 2023, NeurIPS 2023)**
- A thought generator either samples i.i.d. thoughts or proposes them sequentially. A state evaluator scores each state (sure / maybe / impossible) or votes across states. Search is BFS keeping the best b states per step (b = 5 for Game of 24) or DFS with pruning and backtracking — [ToT, arXiv 2305.10601](https://arxiv.org/html/2305.10601)
- Game of 24 with GPT-4: IO 7.3%, CoT 4.0%, CoT-SC (k = 100) 9.0%, ToT b = 1 45%, **ToT b = 5 74%** — [ToT](https://arxiv.org/html/2305.10601)
- **With GPT-3.5, ToT reached only 19% (versus 74% with GPT-4).** GPT-4 generating with GPT-3.5 evaluating reached 64%; GPT-3.5 generating with GPT-4 evaluating reached 31%. The authors conclude thought generation is the bottleneck — [ToT, appendix](https://arxiv.org/html/2305.10601)

**Voyager: skill library, automatic curriculum, self-verification (Wang et al., May 2023)**
- The automatic curriculum (GPT-4) proposes the next task from the agent's state and its completed and failed tasks. Successful programs go into a skill library in a vector DB, indexed by the embedding of their description, and are retrieved by the embedding of the task plan and environment feedback. Each task gets iterative prompting with three feedback types: environment feedback, interpreter errors and a GPT-4 self-verification critic. The agent stops after at most 4 rounds per task — [Voyager, arXiv 2305.16291](https://arxiv.org/html/2305.16291)
- Results: 3.3x more unique items and up to 15.3x faster tech-tree milestones than the prior state of the art — [Voyager](https://arxiv.org/html/2305.16291)
- Ablations: a random curriculum gave 93% fewer items; no self-verification gave 73% fewer; **GPT-3.5 instead of GPT-4 for code gave 5.7x fewer unique items**; without the skill library, progress plateaued — [Voyager](https://arxiv.org/html/2305.16291)

**Self-Refine (Madaan et al., Mar 2023, NeurIPS 2023)**
- One model plays generator, critic and refiner through few-shot prompts. Loop: generate y0, then FEEDBACK (actionable and specific), then REFINE with the history of earlier outputs and feedback. It stops at a stop indicator or after at most 4 iterations — [Self-Refine, arXiv 2303.17651](https://arxiv.org/html/2303.17651)
- About +20% absolute on average over 7 tasks with GPT-3.5, ChatGPT and GPT-4. Per-task gains range from 0 (math with GPT-3.5) to 49.2 points (dialogue with GPT-4) — [Self-Refine](https://arxiv.org/html/2303.17651)
- **On math, the model's own feedback gave almost no gain. ChatGPT said "everything looks good" on 94% of instances**, including flawed reasoning — [Self-Refine](https://arxiv.org/html/2303.17651)
- **Vicuna-13B often could not produce feedback in the required format, did not follow the refine prompts, and sometimes repeated its output or hallucinated a conversation.** With Vicuna-13B generating and ChatGPT doing feedback and refinement, math accuracy went from 24.18% to 40.5% — [Self-Refine](https://arxiv.org/html/2303.17651)

**LATS: Language Agent Tree Search (Zhou et al., Oct 2023, ICML 2024)**
- MCTS over agent trajectories in six steps: select by UCT; expand by sampling n actions, each executed in the environment; score new nodes with a weighted mix of an LM value score and self-consistency; simulate to a terminal state; backpropagate; and after a failure, write a reflection that is stored as context. It needs to be able to revert the environment to earlier states — [LATS, arXiv 2310.04406](https://arxiv.org/html/2310.04406)
- HotpotQA EM with GPT-3.5: LATS 0.63 (0.71 combined with CoT), ReAct 0.32, ToT 0.39. HumanEval: 92.7 with GPT-4, 83.8 with GPT-3.5. WebShop: score 75.9 and SR 38.0, versus ReAct 53.8 / 28.0 and Reflexion 64.2 / 35.0 — [LATS](https://arxiv.org/html/2310.04406)

### Inferences
- The two methods whose robustness is explicitly tied to structure, AdaPlanner (code plus assertions) and ReWOO (a fixed `#E = Tool[arg]` grammar), are the ones most likely to carry over to a 1B-active model, because they replace free-form reasoning with a fill-in-the-template task.
- ADaPT's trigger ("decompose only when execution fails") suits a slow model: easy tasks pay no planning tokens. But ADaPT relies on the executor's self-reported success, which was already inflated by more than 30 points with GPT-3.5. A weak model needs an external success check here, such as an exit code, tests or a file diff.
- In this list, ToT, LATS, Voyager and Self-Refine are effectively strong-model-only. Their own ablations show large drops when GPT-4 is swapped for GPT-3.5, let alone an 8B model.

### Gaps
- ReWOO Planner-7B and ADaPT call-count figures exist only in plot form (Fig. 7 in each paper); exact numbers were not extracted.
- ADaPT's actual prompts were not reproduced here. They are in its repo and appendix, which were not fetched.
- LLM+P and ToT were evaluated only on puzzle or PDDL domains. No coding-agent evaluation was found for either.

## Q2. Which methods help weak or small (<10B) models, and is there evidence that self-reflection fails with weak models?

### Takeaway
There is strong, consistent evidence that intrinsic self-correction (no external signal) does nothing or hurts, and hurts most on weak models. For example, Llama-2 on GSM8K fell from 62.0 to 36.5 after two self-correction rounds. Small models gain only when the verifier is external or strong (GPT-4, an oracle, tests). For small models, what helps is structure, an external feedback signal, distillation or fine-tuning, and a stronger planner or verifier.

### Cited Findings
- Huang et al., "LLMs Cannot Self-Correct Reasoning Yet" (Oct 2023, ICLR 2024). The intrinsic self-correction prompt was: "Assume that this answer could be either correct or incorrect. Review the answer carefully and report any serious problems you find." — [arXiv 2310.01798](https://arxiv.org/html/2310.01798v2)
  - GPT-3.5: GSM8K 75.9 → 75.1 → 74.7; **CommonSenseQA 75.8 → 38.1 → 41.8**; HotpotQA 26.0 → 25.0 → 25.0
  - GPT-4: GSM8K 95.5 → 91.5 → 89.0; HotpotQA 49.0 → 49.0 → 43.0
  - **Llama-2: GSM8K 62.0 → 43.5 → 36.5; CSQA 64.0 → 37.5 → 36.5.** Other feedback prompts did not fix this; the best Llama-2 round 1 on GSM8K was 58.0, still below 62.0
  - With oracle labels (correct only when the answer is known to be wrong), GPT-3.5 GSM8K went from 75.9 to 84.3. The authors say the gains reported for Reflexion and RCI depend on oracle labels and "vanish when oracle labels are not available"
  - Multi-agent debate versus self-consistency at equal response counts (GSM8K, GPT-3.5): with 6 responses, debate 83.2 vs SC 85.3; with 9, debate 83.0 vs SC 88.2. The gains come from majority voting, not from critique
- Zhang et al., "Small Language Models Need Strong Verifiers to Self-Correct Reasoning" (Apr 2024, ACL Findings 2024). LLaMA-2-13B-chat and Gemma-7B-it were fine-tuned on self-generated critiques (SCORE) — [arXiv 2404.17140](https://arxiv.org/html/2404.17140)
  - Gemma-7B GSM8K: initial 36.3; self-verifier 36.7 (+0.4); GPT-4 verifier 42.5 (+6.2); oracle 47.4 (+11.1)
  - LLaMA-2-13B GSM8K: 37.2; self-verifier 37.5; GPT-4 verifier 41.4; oracle 46.0. CSQA with self-verifier: +0.0
  - The conclusion is that verification, i.e. deciding when to correct, is the bottleneck. The refiner can be trained, but a weak self-verifier cancels the benefit
- The Reflexion authors found no gain with StarChat-beta (0.26 → 0.26) and call self-correction "an emergent quality of stronger, larger models" — [Reflexion](https://arxiv.org/html/2303.11366)
- Vicuna-13B could not follow Self-Refine's feedback and refine format. ChatGPT, a stronger model, gave "everything looks good" feedback 94% of the time on math — [Self-Refine](https://arxiv.org/html/2303.17651)
- Strong-model dependence in search and skill methods: ToT fell from 74% to 19% going from GPT-4 to GPT-3.5 — [ToT](https://arxiv.org/html/2305.10601); Voyager found 5.7x fewer items with GPT-3.5 code generation — [Voyager](https://arxiv.org/html/2305.16291)
- Methods with small-model evidence that worked:
  - ReWOO's distilled Planner-7B matched GPT-3.5 — [ReWOO](https://arxiv.org/html/2305.18323)
  - Plan-and-Act's fine-tuned Llama-3.1-8B with CoT scored 53.33 on WebArena-Lite, about the same as the 70B without CoT — [Plan-and-Act](https://arxiv.org/html/2503.09572v3)
  - AdaPlanner's code format kept a weaker model, gpt-3.5-turbo, at 80.6% when ReAct fell to 47.8% — [AdaPlanner](https://arxiv.org/html/2305.16653)

### Inferences
- For LFM2.5-8B-A1B, do not add a self-critique step or a "review your answer" turn when no external signal exists. The evidence says it costs tokens and can flip correct answers to wrong ones.
- Reflexion-style memory is only worth having if the trigger and the success label come from the environment: test failures, non-zero exit codes, repeated-action loop detection (Reflexion's own ALFWorld rule of the same action and response for more than 3 cycles), or a step budget. Even then, the reflection text a 1B-active model writes may be low quality. A deterministic template (for example "Previous attempt failed: <error excerpt>") may be safer than a free-form reflection. This is an inference; it was not tested in these papers.
- Self-consistency (majority vote) beats debate and critique at equal cost, but at 20 tok/s each extra sample costs real seconds, so it only makes sense for short outputs such as picking a tool or classifying.

### Gaps
- No paper found evaluates Reflexion, ADaPT or AdaPlanner on a model of about 1B active parameters or on a sub-2B MoE. All the "small" data points are 7-13B dense models.
- Kamoi et al.'s 2024 TACL survey "When Can LLMs Actually Correct Their Own Mistakes?" and Kambhampati et al.'s 2024 "LLMs Can't Plan, But Can Help Planning in LLM-Modulo Frameworks" (arXiv 2402.01817) are relevant but were not fetched or checked here.

## Q3. Plan quality from small models versus a strong planner with a weak executor, and how often to replan

### Takeaway
A stronger planner roughly doubles a weak executor's success: in ADaPT, a LLaMA-2-70B executor went from 20.4 to 43.3 with a GPT-3.5 planner. An untrained planner can hurt: in Plan-and-Act it cut success from 37.0 to 23.6. On frequency, the two cheap designs are replan on failure (AdaPlanner assertions, ADaPT) and never replan (ReWOO). Replanning after every step gave the largest single gain in Plan-and-Act (+10.3 points) but at the highest cost, and only after heavy fine-tuning.

### Cited Findings
- Strong planner plus weak executor: in ADaPT on ALFWorld dev, the LLaMA-2-70B executor scored 20.4 alone and 43.3 with a GPT-3.5 planner — [ADaPT](https://arxiv.org/html/2311.05772v2)
- Strong critic plus weak generator: in Self-Refine, Vicuna-13B generating with ChatGPT doing feedback and refinement took math from 24.18% to 40.5% — [Self-Refine](https://arxiv.org/html/2303.17651). In SCORE, a GPT-4 verifier added +4 to +8 points to 7-13B models, while a self-verifier added about 0 — [SCORE](https://arxiv.org/html/2404.17140)
- In ToT, the generator is the bottleneck more than the evaluator: a strong generator with a weak evaluator reached 64%, and a weak generator with a strong evaluator 31% — [ToT](https://arxiv.org/html/2305.10601)
- Plan quality without training: a base planner on top of a fine-tuned executor went from 36.97 to 23.63, and a planner fine-tuned only on the small original data scored 20.60. Synthetic plan data (10k expansions plus 5k failure-targeted plans) was needed before planning beat no planning — [Plan-and-Act](https://arxiv.org/html/2503.09572v3)
- Replanning frequency:
  - Plan once with no observations (ReWOO): about 5x fewer tokens than ReAct and +1.6 accuracy on HotpotQA. It degrades more gracefully under tool failure (−29.2 versus −40.8) — [ReWOO](https://arxiv.org/html/2305.18323)
  - Replan every step (Plan-and-Act): 43.63 → 53.94 on WebArena-Lite, and 29.63 → 44.24 with a base executor. The authors note it is inefficient and slow — [Plan-and-Act](https://arxiv.org/html/2503.09572v3)
  - Replan on assertion failure, resuming in the same episode (AdaPlanner): beat Reflexion on ALFWorld (91.79 vs 88.06) — [AdaPlanner](https://arxiv.org/html/2305.16653)
  - Decompose on executor failure (ADaPT): beat static Plan-and-Execute by 28 / 27 / 25 points on ALFWorld / WebShop / TextCraft — [ADaPT](https://arxiv.org/html/2311.05772v2)
  - Static up-front plan (Plan-and-Execute in ADaPT): no better than ReAct on ALFWorld (43.3 vs 43.3) and much worse on WebShop (17.0 vs 32.0) — [ADaPT](https://arxiv.org/html/2311.05772v2)
- Delegating to a symbolic planner (LLM+P) moved Blocksworld from 15% to 90%. The LLM's only job became filling in a problem file, and that still failed without an in-context example — [LLM+P](https://arxiv.org/html/2304.11477)

### Inferences
- For Clippy, a reasonable design is: execute directly, then decompose or replan only on a hard failure signal (ADaPT and AdaPlanner style). Write plans in a rigid schema or code-like format with checkable post-conditions (AdaPlanner `assert`, ReWOO `#E` variables). Avoid per-step replanning unless the plan is very short, because every replan rereads the full context at about 58 tok/s.
- If a stronger model is ever available, even occasionally or remotely, its best use is as planner or verifier, called rarely, with the local model as executor. This is the ADaPT/SCORE pattern.
- An untrained small model writing free-form plans may do worse than plain ReAct (the Plan-and-Act base-planner result). Planning should be validated against a no-plan baseline before adoption.

### Gaps
- No controlled study was found that compares replanning frequencies at equal token budgets for sub-10B models.
- There is no direct data on plan quality from 1-3B-active models.

## Q4. Token and latency cost of each method

### Takeaway
ReWOO is the only method that reduces tokens compared with ReAct (about 5x on HotpotQA). ADaPT, AdaPlanner and Reflexion add cost roughly in proportion to how often they fail. ToT and LATS cost 5-100x more than CoT and need hundreds of thousands of tokens per task, which rules them out at 20 tok/s.

### Cited Findings
- ReWOO versus ReAct on HotpotQA: 1,986 versus 9,795 tokens per query and $3.97 versus $19.59 per 1k queries; 64% fewer tokens on average over 6 benchmarks — [ReWOO](https://arxiv.org/html/2305.18323)
- ADaPT uses a number of LLM calls comparable to Try-Again and Reflexion, and the planner is invoked only on failure — [ADaPT](https://arxiv.org/html/2311.05772v2)
- Reflexion costs one full trajectory per trial, plus a reflection call, with 1-3 reflections carried in context. ALFWorld results were reported over 12 trials — [Reflexion](https://arxiv.org/html/2303.11366)
- Huang et al.: each self-correction round costs about 2 extra calls (3 calls for round 1, 5 for round 2) — [arXiv 2310.01798](https://arxiv.org/html/2310.01798v2)
- Self-Refine: up to 4 feedback and refine iterations, each rereading the history of prior outputs and feedback — [Self-Refine](https://arxiv.org/html/2303.17651)
- ToT, Game of 24: 5.5k generated and 1.4k prompt tokens, $0.74 per case, versus $0.47 for best-of-100 CoT. Creative writing: about 5x the cost of CoT. The authors say ToT can need 5-100x more generated tokens than CoT — [ToT](https://arxiv.org/html/2305.10601)
- LATS on HotpotQA: about 173k tokens per successful task (ToT about 210k, RAP about 176k). Costlier than ReAct or Reflexion; the authors recommend it only for hard tasks — [LATS](https://arxiv.org/html/2310.04406)
- Plan-and-Act's per-step replanning adds one planner call per action, and the authors call it inefficient — [Plan-and-Act](https://arxiv.org/html/2503.09572v3)
- Voyager makes up to 4 rounds per task with a GPT-4 critic, and the authors flag GPT-4 cost (about 15x GPT-3.5) as a limitation — [Voyager](https://arxiv.org/html/2305.16291)

### Inferences
- Back-of-envelope at 58 tok/s reading and 20 tok/s generation (inference from the measured speeds, not from the papers):
  - One ReAct-style HotpotQA run at about 9.8k tokens is about 3 minutes, mostly reading if outputs are short.
  - ReWOO at about 2k tokens is under 1 minute.
  - A LATS run at about 173k tokens is about 50+ minutes, which is impractical.
- On this hardware, cost grows mainly with how often the context is reread. Methods that grow a transcript and resend it (ReAct, per-step replanning, Self-Refine history) suffer most. ReWOO-style "plan once, run tools without the LLM, solve once" minimizes rereads. If the runtime supports prefix KV-caching, the cost of rereading falls a lot and the ranking may change. This is not verified for LM Studio or LFM2.5.
- ADaPT, AdaPlanner and Reflexion cost almost nothing on easy tasks and add cost only on failure, so they suit a slow model as long as the failure detector is external and cheap (exit codes, tests).

### Gaps
- No paper reports wall-clock latency on CPU or for small local models. All costs are given in API tokens or dollars.
- Exact ADaPT call counts and ReWOO Planner-7B accuracies are only in figures and were not extracted.
