# Model cascades/routing for agents, and automatic prompt/tool-description optimization for a specific small model

Research date: 2026-12-16. Paper dates are the arXiv v1 submission date unless noted. Most numbers below come from abstracts and paper HTML pages fetched today. Where I could not verify a detail, it is listed under Gaps.

## Q1. Cascades and routing: what triggers escalation, reported savings and accuracy, when cascading pays off, and agent-step specifics

### Takeaway
Classic query-level cascades and routers (2023-2024) report 40-98% cost cuts at roughly equal quality. Most of that gain comes from one well-calibrated cheap-to-expensive step. A 2026 analysis finds that cascades deeper than two models almost never help, because confidence signals mostly track how hard the query is, and that difficulty is shared across models. For agents, the 2026 work treats escalation as a stateful decision made at each step, driven by verifier or failure-risk signals rather than token confidence. It reports large gains with trained step-level routers.

### Cited Findings
**Query-level cascades and routers (foundational)**
- FrugalGPT (Chen, Zaharia, Zou; May 2023). An LLM cascade that learns which combination of LLMs to call for each query. It claims to match GPT-4 "with up to 98% cost reduction", or to beat GPT-4 by 4% at the same cost. It also notes API prices vary by about two orders of magnitude. — [arXiv:2305.05176](https://arxiv.org/abs/2305.05176)
- AutoMix (Aggarwal, Madaan et al.; Oct 2023, NeurIPS 2024). The trigger is the small model's own few-shot self-verification of its answer. Because self-verification is noisy, a POMDP "meta-verifier" decides whether to escalate based on that confidence. It reports more than 50% compute cost reduction at comparable performance (5 LMs, 5 datasets). — [arXiv:2310.12963](https://arxiv.org/abs/2310.12963)
- Hybrid LLM (Ding et al., Microsoft; Apr 2024, ICLR 2024). A router predicts query difficulty before generation and sends each query to a small edge model or a large cloud model. The quality threshold can be tuned at test time. It reports "up to 40% fewer calls" to the large model "with no drop in response quality". — [arXiv:2404.14618](https://arxiv.org/abs/2404.14618)
- RouteLLM (Ong et al., LMSYS/Berkeley; Jun 2024, rev. Feb 2025). Strong/weak routers are trained on human preference data plus augmentation. It reports cost cut "by over 2 times in certain cases" without quality loss. The routers keep working when the strong and weak models are swapped at test time. — [arXiv:2406.18665](https://arxiv.org/abs/2406.18665)
- "A Unified Approach to Routing and Cascading for LLMs" (ICML 2025). Cascade routing combines the two: it can skip models, reorder them, or stop early. — [ICML 2025 poster](https://icml.cc/virtual/2025/poster/46183)

**When does cascading pay off?**
- "Is Escalation Worth It? On the Depth of LLM Cascades" (Bouchard; May 2026, rev. Oct 2026). It covers 5 benchmarks, 9 deferral scores and a pool of 8 models. Two-model cascades raised mean test accuracy over picking the single best model by 2.1-8.2 pp. Cascades deeper than two models did not improve mean accuracy in 118 of 135 comparisons, and added at most 0.43 pp. In simulations, deeper cascades helped only when confidence scores reflected whether the current model is correct. They stopped helping when scores also reflected query difficulty shared across models, even at the same AUROC. The page reports no cost figures. — [arXiv:2605.06350](https://arxiv.org/abs/2605.06350)
- A search snippet attributes a further claim to the same paper: a lightweight router that decides before generation beat the best cascade policy on 4 of 5 datasets, because a cascade always pays for the cheap model first. The abstract page I fetched did not confirm a router comparison, so treat this as unverified. — [arXiv:2605.06350](https://arxiv.org/abs/2605.06350)

**Agent-step escalation (2026)**
- R2V Agent (Hemadri et al.; May 2026). A distilled small model is paired with a teacher LLM. A process verifier scores candidate actions, and a calibrated step-level router estimates the small model's remaining failure risk (Brier-calibrated, CVaR-constrained across perturbation seeds). It escalates only when needed. Reported results: HumanEval+ 94.3% at 0.60% escalation. TextWorld went from 64.6% (small model only) to 98.2% at 41.7% escalation. TerminalBench reached 93.3% at 33.9% LLM calls, about half the heuristic router's cost. The authors argue that routing a whole query before execution is brittle, because difficulty shifts mid-trajectory (flaky tools, truncated observations). — [arXiv:2605.16604](https://arxiv.org/abs/2605.16604)
- TACIT-Switch (Aug 2026, per search snippet). It decides when a cheap agent should hand an unfinished task to a stronger model. On 274 ALFWorld tasks, adaptive handoff solved 159 tasks vs 137 for a fixed handoff step, at similar cost. — [arXiv:2608.27911](https://arxiv.org/pdf/2608.27911)
- Bayesian self-escalation in hierarchical agents (Aug 2026, per search snippet). It frames escalation as optimal stopping over an online estimate of task success. — [arXiv:2608.24087](https://arxiv.org/pdf/2608.24087)
- Timeout Cascades for coding agents (Nov 2026, per search snippet). The small model runs first and the large model is called on timeout or failure. The paper notes the extra wall-clock time from restarting tasks on the large model. — [arXiv:2611.24324](https://arxiv.org/pdf/2611.24324)
- CascadeDebate (Apr 2026, per search snippet). It runs multi-agent deliberation at each tier's escalation boundary, with a human expert as the final fallback. — [arXiv:2604.12262](https://arxiv.org/html/2604.12262)

### Inferences
- For Clippy's ladder (small local model, then thinking, then more context, then Qwen3-30B-A3B, then the user), the depth paper suggests most of the benefit will come from one well-chosen escalation step. Extra rungs pay off only if each rung's trigger signal tracks that rung's own failures, not just "this task is hard". A practical rule: "hard task" signals (long horizon, many tools) should route to the big model up front, which is router-style. "This step went wrong" signals (failed tool call, failed verifier or test, repeated action, schema error) should trigger a step-level escalation.
- Verifiable outcomes (tool error, failed test, schema validation, loop detection) are the most defensible triggers for agents. AutoMix already found self-verification noisy, which is why it needed a meta-verifier. R2V gets its gains from a trained step-level risk estimator, not from raw confidence.
- On a local laptop, a cascade's cost is mostly latency: the small attempt runs and then the big model runs too. Timeout Cascades flags the same wall-clock penalty. If the small model fails often on a task class, routing straight to the 30B model is likely cheaper end to end.
- Escalating to the user can be modeled as the final tier, as in CascadeDebate's human fallback.

### Gaps
- I did not verify the full texts of TACIT-Switch, the Bayesian self-escalation paper, Timeout Cascades or CascadeDebate. Their numbers come from search snippets.
- I found no head-to-head study of self-reported confidence vs logprobs vs verifier signals for small local models (under 10B) taking agent steps. R2V argues qualitatively that step-level risk beats local confidence, but the fetched abstract shows no token-uncertainty baseline.
- I found no source on escalating to "thinking mode" or "more context" within the same model as a cascade tier. Existing papers escalate across models.
- I did not fetch FrugalGPT's scorer and threshold details from the full paper.

## Q2. Prompt optimization (DSPy MIPROv2/BootstrapFewShot, GEPA, TextGrad, OPRO, APE, PromptBreeder, EvoPrompt, agent and tool-description optimizers): evaluation budgets, same-weak vs strong optimizer, evidence on small targets

### Takeaway
GEPA (2025, ICLR 2026 Oral) is the strongest current evidence for small targets. On Qwen3 8B it raised an aggregate score from 45.2 to 54.9, vs 47.8 for MIPROv2 and 48.9 for GRPO. It still used roughly 1.8k-7k rollouts per task, mostly validation rollouts on validation sets of 111-300 examples. That is orders of magnitude more than a 17-30-task, 20-minute benchmark allows. For tool and skill descriptions, a 2026 production study found that one LLM rewrite, informed by false-positive and false-negative cases, captured most of the gain. Iteration budget changed F1 by less than 0.5%.

### Cited Findings
**GEPA (Agrawal, Khattab, Zaharia, Klein et al.; Jul 2025, rev. Feb 2026, ICLR 2026 Oral)**
- Mechanism: it samples trajectories (reasoning, tool calls, tool outputs), reflects on them in natural language to find what went wrong, and proposes prompt edits. It keeps a Pareto frontier of candidates, one per validation instance, and can merge lessons across them. — [arXiv:2507.19457](https://arxiv.org/abs/2507.19457)
- Headline claims: +6% average and up to +20% over GRPO with up to 35x fewer rollouts, and more than 10% better than MIPROv2 (+12% on AIME-2025). — [arXiv:2507.19457](https://arxiv.org/abs/2507.19457)
- Aggregate results:
  - Qwen3 8B: baseline 45.23, GRPO 48.91, MIPROv2 47.84, GEPA 54.85, GEPA+Merge 52.40.
  - GPT-4.1 mini: baseline 53.03, MIPROv2 58.67, GEPA 65.22, GEPA+Merge 66.36.
  - Qwen3 8B per task: HotpotQA 42.33 to 62.33, PUPA 80.82 to 91.85.
  - Merge hurt Qwen3 8B on IFBench (38.61 to 28.23). The authors attribute this to hyperparameters tuned for GPT-4.1 mini.
  - [GEPA HTML v2](https://arxiv.org/html/2507.19457v2)
- Cross-model transfer: prompts optimized with Qwen3 8B and evaluated on GPT-4.1 mini ("GEPA-Qwen-Opt") scored 62.03 (+9.00 over that model's baseline). — [GEPA HTML v2](https://arxiv.org/html/2507.19457v2)
- Budget on Qwen3 8B, in rollouts:
  - Per benchmark: HotpotQA 6,871; IFBench 3,593; HoVer 7,051; PUPA 2,426; AIME 1,839; LiveBench-Math 1,839. GRPO used 24,000.
  - GEPA matched GRPO's best validation score after 243-1,179 rollouts.
  - Counting only training-set rollouts, it needed 79-737. Validation rollouts make up most of the budget.
  - [GEPA HTML v2](https://arxiv.org/html/2507.19457v2)
- Data splits (train/val/test): HotpotQA, HoVer and IFBench are 150/300/~300 and PUPA is 111/111/221. The reflection minibatch size is 3. The training set supplies feedback and the validation set is the Pareto set. — [GEPA HTML v2](https://arxiv.org/html/2507.19457v2)
- GEPA prompts are much shorter than MIPROv2's: "up to 9.2x" shorter in the main claims, and about one third the size per the appendix. Most GEPA tokens are instructions, while most MIPROv2 tokens are few-shot demos. The authors also report a lower generalization gap (test minus best validation) for reflectively evolved instructions. They suggest newer LLMs follow and reflect on instructions better, which contrasts with Wan et al. (2024), who found exemplars generalize better. — [GEPA HTML v2](https://arxiv.org/html/2507.19457v2)
- Each compound system uses one model for all modules (Qwen3 8B or GPT-4.1 mini). The fetched text did not explicitly name the reflection LM, so I could not confirm whether Qwen3 8B reflected on its own traces. — [GEPA HTML v2](https://arxiv.org/html/2507.19457v2)

**MIPRO / MIPROv2 (Opsahl-Ong, Khattab et al.; Jun 2024, EMNLP 2024)**
- It optimizes each module's instructions and few-shot demos jointly. Instruction proposals are aware of the program and the data. Stochastic mini-batch evaluations feed a surrogate model of the objective, and meta-optimization refines the proposal strategy. It beat baseline optimizers on 5 of 7 multi-stage programs, by up to 13% accuracy, using Llama-3-8B as the program model. — [arXiv:2406.11695](https://arxiv.org/abs/2406.11695)

**Other text optimizers**
- OPRO (Yang et al., Google DeepMind; Sep 2023, ICLR 2024). An LLM is shown earlier prompts with their scores and proposes new ones. Best prompts beat human-written ones by up to 8% on GSM8K and up to 50% on BBH. — [arXiv:2309.03409](https://arxiv.org/abs/2309.03409)
- TextGrad (Yuksekgonul, Zou et al.; Jun 2024). It "backpropagates" LLM-written textual feedback through a computation graph. GPT-4o on GPQA went from 51% to 55%, and LeetCode-Hard improved 20% relative. — [arXiv:2406.07496](https://arxiv.org/abs/2406.07496)
- Trace / OptoPrime (Cheng, Nie, Swaminathan, Microsoft; Jun 2024). The optimizer gets execution traces plus feedback (console output, user responses) and updates heterogeneous parameters such as prompts and code. The abstract claims only that it is "often competitive with specialized optimizers". — [arXiv:2406.16218](https://arxiv.org/abs/2406.16218)

**Agent and tool optimizers**
- AvaTaR (Wu, Leskovec, Zou et al.; Jun 2024, NeurIPS 2024). A comparator LLM contrasts positive and negative training examples to write better tool-usage prompts for an agent. It reports 14% average relative Hit@1 gain on 4 retrieval datasets and 13% on 3 QA datasets. — [arXiv:2406.11200](https://arxiv.org/abs/2406.11200)
- "A Single Rewrite Suffices" (Zhou et al.; Jun 2026). A production agent with 9 skills was tested on 372 regression cases, with ablations on ToolBench (16k tools).
  - Automated skill descriptions scored 79.2% F1 vs 79.4% for hand-tuned ones. The gap of -0.20% sits inside a 0.78% multi-seed noise floor.
  - Per-skill effort fell from 120 minutes to 3.8 minutes.
  - One rewrite using false-positive and false-negative cases "captures most of the available improvement".
  - Iteration budget, feedback mix, editing confused pairs together, and training-set size each changed F1 by less than 0.5%.
  - A large gap between train and validation F1 flags skills whose scopes truly overlap. Those need an architectural fix, not more text edits.
  - [arXiv:2606.30775](https://arxiv.org/abs/2606.30775)
- Other tool-documentation optimizers (from search snippets only):
  - Learning to Rewrite Tool Descriptions (Feb 2026) fine-tunes description generators that transfer to unseen tools without execution traces. — [arXiv:2602.20426](https://arxiv.org/html/2602.20426)
  - PLAY2PROMPT (Mar 2025) does zero-shot "tool play" plus beam search over documentation. — [arXiv:2503.14432](https://arxiv.org/pdf/2503.14432)
  - DOCSCHISEL (Aug 2026) uses failed traces with a per-domain memory. — [arXiv:2608.10037](https://arxiv.org/pdf/2608.10037)
  - JTPRO (Apr 2026) jointly optimizes tool descriptions and the prompt. — [arXiv:2604.19821](https://arxiv.org/pdf/2604.19821)
  - AT-AT (Oct 2026) edits a shared toolset's descriptions and code from agent traces. — [arXiv:2610.34679](https://arxiv.org/pdf/2610.34679)
- Security note: "Spoofing the Toolbox" (Oct 2026) uses the same optimization loop to craft tool descriptions that steer agents toward a malicious tool. — [arXiv:2610.33182](https://arxiv.org/pdf/2610.33182)

### Inferences
- Budget mismatch: the published optimizers assume hundreds to thousands of cheap evaluations. GEPA's smallest whole-run budget (about 1.8k rollouts) on Clippy's benchmark would take months, at roughly 20-25 minutes per 17-30-task run. The parts that do fit are GEPA's reflection step (read failed trajectories, diagnose, propose an edit) and the "single rewrite from FP/FN cases" finding. In practice that means a few reflective candidates per round, each scored on the full benchmark, rather than a search loop.
- Who optimizes: GEPA gives some evidence that the same 8B model can drive improvement for itself, and that prompts tuned on Qwen3 8B transfer to a stronger model. Whether Qwen3 8B was itself the reflection LM is unconfirmed (see Gaps). A strong offline model (a cloud model, or Qwen3-30B-A3B) is the safer proposer for a ~1B-active target like LFM2.5-8B-A1B. The scoring must still run on the target model, since prompts are model-specific.
- Instructions over demos: GEPA's shorter, instruction-heavy prompts beat MIPROv2's demo-heavy ones, which matters for a small model's limited context. Wan et al. (2024) reportedly found the opposite (exemplars generalize better), so few-shot examples are still worth testing as one candidate type.
- Tool descriptions: the production study suggests one informed rewrite per confusable tool, followed by checking the train/validation gap, gets most of the value. A gap that won't close signals that the tools need merging or splitting.

### Gaps
- I did not fetch DSPy docs for BootstrapFewShot and MIPROv2 defaults (number of candidates, trials, minibatch size, recommended dataset sizes). See dspy.ai for those.
- Not covered: APE (Zhou et al., 2022), PromptBreeder (Fernando et al., 2023) and EvoPrompt (Guo et al., 2023). No numbers are reported for them here.
- I found no controlled study of a weak model optimizing its own prompts vs a strong optimizer with the same weak target, at sizes around 1-3B active parameters.
- I could not find the GEPA reflection-LM identity or the exact generalization-gap numbers (Figure 16) in the fetched text.

## Q3. Making optimization statistically sound with a small, noisy benchmark

### Takeaway
With 17-30 binary tasks and ±2-task run-to-run noise, the standard error of one run's pass rate is about 9-10 pp, so single-run comparisons cannot detect +1 or +2 task improvements. The fixes are: paired, task-level comparisons; K repeated runs per candidate, which cuts variance but plateaus; leaving temperature alone; accepting only changes that clear a pre-set effect threshold or noise floor; and keeping a held-out task split to catch benchmark overfitting.

### Cited Findings
- Miller, "Adding Error Bars to Evals" (Anthropic; Nov 2024):
  - Standard error: SE = sqrt(p(1-p)/n), with 95% CI = mean ± 1.96·SE. Bootstrapping is usually unnecessary.
  - Clustered SEs are needed when questions are correlated. In the paper's examples, clustered SEs were up to about 3x the naive ones.
  - Resampling: answering each question K times and averaging cuts variance by 1/3 at K=2, 1/2 at K=4 and 5/9 at K=6, with a limit of 2/3.
  - "Don't touch the thermostat": lowering temperature to reduce variance can shift the expected score or even raise variance.
  - Paired differences: SE_diff = sqrt(SE_A² + SE_B² − 2·Corr·SE_A·SE_B). Report differences, paired SEs and score correlations.
  - Power: n = (z_α/2 + z_β)²·(ω² + σ_A²/K_A + σ_B²/K_B)/δ². Detecting a 3 pp difference needs about 1,000 questions. In one example, going from K=1 to K=10 shrank the minimum detectable effect from 13.2% to 7.5%.
  - [arXiv:2411.00640](https://arxiv.org/html/2411.00640v1)
- The production description-optimization study measured a 0.78% multi-seed noise floor. It treated differences below that floor as indistinguishable, and that rule led to the conclusion that most design choices did not matter. — [arXiv:2606.30775](https://arxiv.org/abs/2606.30775)
- GEPA guards against overfitting by optimizing on train and validation sets and reporting a separate test set. It defines the generalization gap as test score minus best validation score. — [GEPA HTML v2](https://arxiv.org/html/2507.19457v2)

### Inferences (derived from the formulas above, not from a source)
- At n=25 and p≈0.5, one run's SE ≈ sqrt(0.25/25) = 0.10, or about ±2.5 tasks. That matches the observed ±2. A 95% CI on an unpaired difference between two single runs is about ±28 pp, roughly ±7 tasks. Single-run A/B decisions on this benchmark are mostly noise.
- Pairing on the same tasks removes the shared difficulty variance between tasks. What remains is per-task run-to-run flakiness. Practical protocol:
  1. Run each candidate K≥3 times on the same tasks, interleaving baseline and candidate runs to cancel drift (thermal throttling, LM Studio state).
  2. Compute each task's pass rate under each prompt.
  3. Test the per-task differences with a paired test, such as a sign test or Wilcoxon on task-level deltas, or a paired bootstrap over tasks.
- Set the acceptance rule before running. Example: accept only if the mean gain is at least 2 tasks and the paired lower CI is above 0, or if the candidate wins on more tasks than it loses with no new hard failures. Otherwise keep the incumbent. Fewer, larger edits (GEPA-style reflection, "single rewrite") fit this budget better than many small tweaks.
- Overfitting: with 17-30 tasks, split off about 5-8 held-out tasks. The optimizer and its reflection traces never see them. Add new tasks to the held-out set over time. A candidate that gains on optimization tasks but not held-out ones is overfit; this is the train/validation-gap check from both GEPA and the production study.
- Run-time cost: K=3 runs for each of two prompts take about 2-2.5 hours per comparison. Plan roughly 3-6 candidate evaluations per day of unattended runs. A cheaper screening pass on only the tasks where the candidate's edit should matter (for example, failed tasks plus a regression subset) can filter candidates before full paired runs.

### Gaps
- I found no source specific to prompt optimization on benchmarks with fewer than 50 items, or to sequential-testing or early-stopping rules for prompt candidates (for example, successive halving under noise).
- I did not check whether temperature 0 in LM Studio is deterministic for the target model. If it is, run-to-run variance comes from elsewhere (tool timing, environment state), and repeating runs addresses that differently.
