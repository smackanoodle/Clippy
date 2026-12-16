# PM-Inspired and Role-Based Multi-Agent Frameworks for Software Tasks: Mechanics, Evidence, and Transfer to a Single Weak Local Model

Research date: 2026-12-16. Items marked **[recalled, not re-fetched]** come from the researcher's prior knowledge of the paper. The URL is believed correct, but the exact numbers were not re-verified in this session, so check them before quoting.

## 1. Role/SOP frameworks (MetaGPT, ChatDev, AgileCoder, Self-Collaboration, MapCoder, AgentVerse, CodeAgent): mechanics and results

### Takeaway
Role-based frameworks gain mostly from three things: **structured intermediate artifacts** (PRD, design, task list, acceptance criteria), **executable test feedback loops**, and **decomposing the task into staged prompts**. The role-play persona itself matters much less. The gains were measured with GPT-3.5/GPT-4-class models on small benchmarks (HumanEval/MBPP) or tiny in-house project sets, and the heavier processes cost much more in tokens and time.

### Cited Findings
**MetaGPT** (Hong et al., arXiv 2308.00352, Aug 2023; ICLR 2024)
- SOP pipeline: Product Manager writes a PRD, Architect writes the system design, Project Manager allocates tasks, Engineer implements, and QA tests. Agents exchange **structured documents and diagrams rather than free-form dialogue** to reduce information loss and hallucination. A publish-subscribe message pool lets each role subscribe to the message types it needs, and an agent acts only once all its prerequisite inputs have arrived. — [MetaGPT paper](https://arxiv.org/html/2308.00352v6)
- HumanEval 85.9% and MBPP 87.7% Pass@1 (GPT-4). **Executable feedback** (the Engineer writes and runs unit tests, then debugs, with up to 3 retries) adds +4.2 points on HumanEval and +5.4 on MBPP. — [MetaGPT paper](https://arxiv.org/html/2308.00352v6)
- SoftwareDev results, ChatDev vs MetaGPT without feedback vs MetaGPT:
  - Executability (1-4 scale): 2.25 / 3.67 / 3.75.
  - Human revision cost: 2.5 / 2.25 / 0.83.
  - Tokens: 19,292 / 24,613 / 31,255.
  - Running time: 762 s / 503 s / 541 s.
  - Most of the drop in revision cost comes from executable feedback (2.25 to 0.83). — [MetaGPT paper](https://arxiv.org/html/2308.00352v6)
- Roles ablation: Engineer alone gave 83 LOC, executability 1.0 and 10 revisions. All four roles gave 191 LOC, executability 4.0 and 2.5 revisions, at $1.385 vs $0.915. The trend is not strictly monotonic. — [MetaGPT paper](https://arxiv.org/html/2308.00352v6)

**ChatDev** (Qian et al., arXiv 2307.07924, Jul 2023; ACL 2024)
- A waterfall-like "chat chain" (design, then coding, then testing) controls *what* agents talk about. "Communicative dehallucination" controls *how* they talk. The authors report that natural language helps system design, while communicating in code helps debugging. — [ChatDev abstract](https://arxiv.org/abs/2307.07924)
- Communicative dehallucination means the assistant asks the instructor for more specific details before it answers, a role-reversed clarification turn. **[recalled, not re-fetched]** — [ChatDev](https://arxiv.org/abs/2307.07924)

**AgileCoder** (Nguyen et al., arXiv 2406.11912, Jun 2024)
- Roles are Product Manager, Scrum Master, Developer, Senior Developer and Tester.
- The PM writes a **product backlog with acceptance criteria**, and the Scrum Master reviews it for feasibility.
- **Sprint planning** produces a sprint backlog.
- The Senior Developer does a three-step static review: basic checks, backlog compliance, and acceptance criteria/bugs.
- The Tester writes tests for changed files and their dependents, using a **Dynamic Code Graph** and reverse-topological test order.
- At sprint review the PM classifies tasks as completed, failed or incomplete, then decides whether to run another sprint. There is no explicit retrospective. — [AgileCoder](https://arxiv.org/html/2406.11912v2)
- Pass@1 with GPT-3.5-Turbo:

  | Framework | HumanEval | MBPP |
  |---|---|---|
  | ChatDev | 61.79 | 74.80 |
  | MetaGPT | 62.80 | 74.73 |
  | AgileCoder | 70.53 | 80.92 |

  With Claude 3 Haiku, AgileCoder scores 79.27/84.31 vs ChatDev 76.83/70.96. With GPT-4, AgileCoder reaches 90.85 on HumanEval vs MetaGPT's 85.9. — [AgileCoder](https://arxiv.org/html/2406.11912v2)
- ProjectDev results (GPT-3.5), ChatDev / MetaGPT / AgileCoder:
  - Executability: 32.79% / 7.73% / 57.79%.
  - Tokens: 7,440 / 3,029 / 36,818.
  - Time: 120 s / 48 s / 444 s.
  - Cost: $0.12 / $0.02 / $0.44.
  - AgileCoder averaged 1.64 sprints.
  - **Cost: about 5x ChatDev's tokens and about 12x MetaGPT's.** — [AgileCoder](https://arxiv.org/html/2406.11912v2)

**Self-Collaboration** (Dong et al., arXiv 2304.07590, Apr 2023; ACM TOSEM 2024)
- Analyst, coder and tester roles in a simplified waterfall. The analyst decomposes requirements and plans, and the coder revises based on tester feedback. Reported 29.9% to 47.1% relative Pass@1 improvement over a single ChatGPT. Adding a real compiler did not clearly help, because the LLM tester caught some errors on its own. — [Self-collaboration (ACM)](https://dl.acm.org/doi/10.1145/3672459); [arXiv](https://arxiv.org/pdf/2304.07590)

**MapCoder** (Islam et al., arXiv 2405.11403, May 2024; ACL 2024)
- Four agents: retrieval (recall similar examples), planning, coding and debugging.
- Pass@1 results: HumanEval 93.9%, MBPP 83.1%, APPS 22.0%, CodeContests 28.5%, xCodeEval 45.3%.
- Relative gains over direct prompting with GPT-4 were 73.7% on APPS, 41.2% on xCodeEval and 135.1% on CodeContests. — [MapCoder (ACL)](https://aclanthology.org/2024.acl-long.269); [arXiv](https://arxiv.org/pdf/2405.11403.pdf)
- MapCoder's comparison to AlphaCodium sets its own pass@1 against AlphaCodium's pass@5, so it is not like-for-like. — [MapCoder](https://arxiv.org/html/2405.11403v1)

**AgentVerse** (Chen et al., arXiv 2308.10848, Aug 2023)
- Four-stage loop: expert recruitment, collaborative decision-making (horizontal or vertical), action execution, and evaluation that feeds back into recruitment. **[recalled, not re-fetched]** — [AgentVerse](https://arxiv.org/abs/2308.10848)

**CodeAgent**
- The name covers two different papers:
  - Zhang et al., arXiv 2401.07339 (Jan 2024): repo-level code generation with tool use (search, navigation, documentation reading).
  - Tang et al., arXiv 2402.02172 (Feb 2024): multi-agent code review with a QA-Checker "supervisor" agent that keeps the conversation on topic.
- **[recalled, not re-fetched]** — [CodeAgent (repo)](https://arxiv.org/abs/2401.07339); [CodeAgent (review)](https://arxiv.org/abs/2402.02172)

**Small-model decomposition** (α-UMi; Shen et al., arXiv 2401.07324; EMNLP 2024)
- One LLaMA-2 backbone is split into **planner, caller and summarizer** roles, each fine-tuned separately. This beat a single-LLM agent on tool-use benchmarks across model and data sizes. It is the most direct evidence that role decomposition helps *small* models, but the gains depend on per-role fine-tuning. — [α-UMi](https://arxiv.org/html/2401.07324v2); [EMNLP](https://aclanthology.org/2024.emnlp-main.929)

### Inferences
- Across MetaGPT, AgileCoder and Self-Collaboration, the ingredients that consistently help are:
  - a written spec or acceptance criteria before coding;
  - a structured hand-off document between stages;
  - a run-tests-then-fix loop.
- None of these need separate agents. A single model can play each role in turn, as long as each role writes a typed artifact to disk or state and the next prompt reads only that artifact.
- AgileCoder's improvement over MetaGPT/ChatDev comes with a 5-12x token cost. On slow hardware, "sprints" should be capped at 1-2 iterations. The paper's average was 1.64 sprints, which suggests most tasks finish in 1-2.
- MetaGPT's roles ablation is confounded with total compute: more roles means more tokens. It is not a budget-matched test of whether roles help.

### Gaps
- No framework paper found here reports results with weak local models (for example, 7-8B models). All the main results use GPT-3.5/GPT-4/Claude 3 Haiku.
- ChatDev's quantitative results and the details of its dehallucination mechanism were not fetched this session.
- SWE-Dev-style feature-driven test-first benchmarks (for example arXiv 2505.16975) were not fetched.
- The surveys were not fetched: Liu et al., "LLM-Based Agents for SE: A Survey", [arXiv 2409.02977](https://arxiv.org/abs/2409.02977), and He et al., "LLM-Based Multi-Agent Systems for SE", [arXiv 2404.04834](https://arxiv.org/abs/2404.04834). **[recalled, not re-fetched]**

## 2. Test-first / acceptance-criteria-first, and executable verification vs LLM review

### Takeaway
The strongest single pattern in this literature is to put tests or acceptance criteria into the prompt and iterate against real execution. It shows the largest and most repeatable gains. LLM-only review or self-critique is weaker and less reliable, and generated tests need filtering because they can be wrong.

### Cited Findings
- **TDD for code generation** (Mathews and Nagappan, arXiv 2402.13521, Feb 2024): giving GPT-4 or Llama 3 the test cases along with the problem statement "consistently" raised success on MBPP and HumanEval. — [TDD for Code Generation](https://arxiv.org/abs/2402.13521)
- **AlphaCodium** (Ridnik et al., arXiv 2401.08500, Jan 2024): "flow engineering" in a fixed sequence:
  1. problem reflection;
  2. reasoning about the public tests;
  3. generating extra AI tests;
  4. iterative run-and-fix against public tests, then against AI tests.

  GPT-4 pass@5 on CodeContests rose from 19% to 44% (validation) and from 12% to 29% (test), with gains also on DeepSeek. — [AlphaCodium](https://arxiv.org/abs/2401.08500v1); [repo](https://github.com/Codium-ai/AlphaCodium); [VentureBeat on test-set numbers](https://venturebeat.com/business/new-open-source-ai-coding-tool-surpasses-its-inspiration-google-deepminds-alphacode)
- **MetaGPT executable feedback** improved HumanEval by 4.2 points and cut human revision cost from 2.25 to 0.83. — [MetaGPT](https://arxiv.org/html/2308.00352v6)
- **AgileCoder**: tests ordered by the code dependency graph, and acceptance criteria written up front in the backlog. — [AgileCoder](https://arxiv.org/html/2406.11912v2)
- **CodeT** (Chen et al., arXiv 2207.10397, 2022, before the 2023-2026 window): the model generates both code samples and tests, then ranks solutions by "dual execution agreement". This improved HumanEval pass@1 by about 18 points with code-davinci-002. **[recalled, not re-fetched]** — [CodeT](https://arxiv.org/abs/2207.10397)
- **LLM self-review limits**: Huang et al., "Large Language Models Cannot Self-Correct Reasoning Yet" (arXiv 2310.01798, Oct 2023; ICLR 2024) found that intrinsic self-correction without external feedback often fails to improve, and sometimes degrades, reasoning accuracy. **[recalled, not re-fetched]** — [Huang et al.](https://arxiv.org/abs/2310.01798)
- In MAST, "task verification" (premature termination, missing or incorrect verification) is one of the three top-level failure categories, alongside system design and inter-agent misalignment. — [MAST](https://arxiv.org/abs/2503.13657)
- Counterpoint: Self-Collaboration found that adding a compiler did not clearly help on top of an LLM tester on function-level tasks. — [Self-collaboration](https://dl.acm.org/doi/10.1145/3672459)

### Inferences
- For a weak local model, a "Definition of Done" should be machine-checkable: tests pass, the file exists, the linter is clean, or the command exits 0. It should not be "the reviewer role approves".
- When tests are AI-generated, AlphaCodium and CodeT-style practice treats them as possibly wrong. That means running public or user-given tests first, and using generated tests for ranking or for extra fixes, not as ground truth.
- A fixed, scripted flow such as AlphaCodium's beats open-ended agent chat. This fits a small model well, because the harness owns control flow and the model only fills in the steps.

### Gaps
- The exact pass-rate deltas in Mathews and Nagappan were not extracted.
- The "Tests as Prompt" (WebApp1K) paper was not fetched.
- No small-model (7-8B) replication of AlphaCodium-style flows was found in this session.

## 3. Critiques: does multi-agent role-play beat a single agent with the same budget? Failure taxonomies

### Takeaway
At matched budgets, a single well-prompted agent often equals multi-agent discussion. Multi-agent setups help mainly on decomposable or parallel tasks and when one context window would otherwise degrade. They hurt on sequential tasks. Their failures cluster around bad specifications or role design, misalignment between agents, and missing verification.

### Cited Findings
- **MAST, "Why Do Multi-Agent LLM Systems Fail?"** (Cemri et al., arXiv 2503.13657; v1 Mar 2025, v3 Oct 2025):
  - 14 failure modes in 3 categories: system design issues, inter-agent misalignment, and task verification.
  - The taxonomy was built from 150 traces, with inter-annotator kappa 0.88. MAST-Data now holds 1,600+ annotated traces from 7 frameworks.
  - It ships an LLM-as-judge annotator.
  - The authors note that MAS show only "minimal" gains on popular benchmarks.
  - The abstract reports no intervention percentages. — [MAST](https://arxiv.org/abs/2503.13657)
- **"Rethinking the Bounds of LLM Reasoning: Are Multi-Agent Discussions the Key?"** (arXiv 2402.18272, Feb 2024): a single agent with strong prompts performs nearly as well as the best multi-agent discussion across reasoning tasks and backbones. Multi-agent discussion won only when the prompt had no demonstrations. — [Wang et al.](https://arxiv.org/abs/2402.18272)
- **"Towards a Science of Scaling Agent Systems"** (Kim et al., arXiv 2512.08296; Dec 2025, v3 Apr 2026):
  - Covers 260 configurations, 6 benchmarks and 3 LLM families.
  - Multi-agent vs single-agent results range from **+80.8% on decomposable financial reasoning to -70.0% on sequential planning**.
  - Returns diminish once the single-agent baseline is strong.
  - Tool-heavy tasks incur coordination overhead.
  - Architectures without centralized verification amplify errors. — [Kim et al.](https://arxiv.org/abs/2512.08296)
- **Tran and Kiela** (arXiv 2604.02460, Apr 2026): under equal thinking-token budgets, single-agent setups generally match or beat multi-agent ones on multi-hop reasoning. Multi-agent wins mainly when single-agent context degrades or when more compute is spent. — [arXiv 2604.02460](https://arxiv.org/abs/2604.02460)
- Contrary evidence for SWE tasks:
  - **EvoMAS** (arXiv 2602.06511): at matched budget on SWE-bench Verified, a looped single SWE-agent at 29M tokens reached 33.6%, vs 42.7% for EvoMAS. — [EvoMAS](https://arxiv.org/pdf/2602.06511)
  - **arXiv 2610.17471**: teams of coding agents beat solo agents on long-horizon SWE tasks, but at 3-7x the cost. — [Teams of coding agents](https://arxiv.org/pdf/2610.17471)
- **arXiv 2605.08478**: on Codeforces at matched cost, k-shot sampling beat budget-partitioned agents and one full SWE-agent run. — [arXiv 2605.08478](https://arxiv.org/pdf/2605.08478)
- **Agentless** (Xia et al., arXiv 2407.01489, Jul 2024): a fixed localize, repair, validate pipeline with no agent autonomy reached about 27% on SWE-bench Lite at about $0.34 per issue. This was competitive with agent frameworks at the time. **[recalled, not re-fetched]** — [Agentless](https://arxiv.org/abs/2407.01489)

### Inferences
- A single weak model running roles in sequence avoids inter-agent misalignment entirely: there is no channel to drift on. It still faces the MAST "system design" failures (role or spec disobedience, step repetition, losing history) and "verification" failures (premature termination, weak checks). Those are what the harness should guard against.
- The -70% result on sequential planning warns against splitting a tightly coupled sequential chain into many hand-offs. Each hand-off should carry a complete, compact artifact, and the number of hand-offs should be small.
- Centralized verification limits error amplification. For a single-model pipeline, that means one harness-owned checker (tests or a schema check) after each stage, not peer review.

### Gaps
- No 2023-2025 paper was found that budget-matches role-based SE frameworks (MetaGPT, ChatDev) against a single agent on the same SE tasks.
- MAST's v3 intervention case studies (better role specification, verification) were not extracted from the full text.

## 4. Human-in-the-loop: plan approval, clarifying questions up front, editable plans/todos

### Takeaway
Clarifying ambiguous requirements before coding gives large, measured gains. However, models rarely notice on their own that a task is underspecified, so the harness should trigger clarification, for example through sampling disagreement. Commercial tools have converged on read-only "plan mode", plans the user approves or edits, and visible todo lists.

### Cited Findings
- **Ambig-SWE** (Vijayvargiya et al., CMU, arXiv 2502.13069; Feb 2025, v3 Feb 2026, ICLR 2026):
  - On underspecified SWE-bench Verified variants, interacting with a simulated user improved results by **up to 74%** over non-interactive runs.
  - Actionable clarifying questions drove most of the gain.
  - Without explicit prompting, models default to not asking. Even when prompted, they struggle to tell underspecified inputs from well-specified ones, and prompt engineering gives limited, model-dependent improvement.
  - Llama 3.1 70B often failed to get enough specificity from its questions.
  - The underspecified inputs were synthesized by the authors. — [Ambig-SWE](https://arxiv.org/abs/2502.13069v3); [HF summary](https://huggingface.co/papers/2502.13069)
- **ClarifyGPT** (Mu et al., arXiv 2310.10996, Oct 2023; FSE 2024):
  - Detects ambiguity with a **code-consistency check**: it samples several solutions and checks whether they disagree on test inputs. Only then does it ask targeted questions.
  - GPT-4 MBPP-sanitized Pass@1 rose from 70.96% to 80.80% in a human study.
  - Averages differ by version. The arXiv version reports GPT-4 going from 68.02% to 75.75% across 4 benchmarks. The FSE version reports 62.43% to 69.60% across 5. — [ClarifyGPT](https://arxiv.org/abs/2310.10996v1); [FSE 2024](https://2024.esec-fse.org/details/fse-2024-research-papers/89/ClarifyGPT-A-Framework-for-Enhancing-LLM-based-Code-Generation-via-Requirements-Clar)
- Follow-up on training code LMs to seek clarification: [arXiv 2504.16331](https://arxiv.org/html/2504.16331v2).
- **ChatDev** uses role-reversed clarification ("communicative dehallucination"). — [ChatDev](https://arxiv.org/abs/2307.07924)
- **Claude Code**: plan mode is a permission mode, entered with `claude --permission-mode plan` or Shift+Tab. Claude reads files and proposes a plan before working, and the status bar shows "plan mode on". The docs mention an approval flow and editing the plan in a text editor. — [Claude Code common workflows](https://code.claude.com/docs/en/common-workflows); [permission modes](https://code.claude.com/docs/en/permission-modes.md)
- Claude Code also has a TodoWrite task-list tool that shows a live checklist. **[recalled, not re-fetched]**
- **Cursor Plan Mode**: the agent researches the codebase, **asks clarifying questions**, and produces a plan the user can review and edit. The plan is a Markdown file where to-dos can be added or removed, and it can be saved to the workspace. — [Cursor docs](https://prod.cursor.com/docs/agent/plan-mode); [Cursor blog](https://cursor.com/blog/plan-mode)
- GitHub Copilot editor agent: one secondary blog says it shows a plan in the sidebar. — [mer.vin](https://mer.vin/2025/12/planning-mode-in-ai-coding-assistants/) (secondary; low confidence)

### Inferences
- ClarifyGPT's trigger transfers cheaply to a local model: generate 2-3 candidate interpretations or solutions, and ask the user only when they diverge. This works around weak models' poor self-detection of ambiguity, which Ambig-SWE documents.
- The industry pattern of read-only exploration, then a written editable plan or todo, then user approval, then execution is effectively "Definition of Ready" plus change control in practice. It is cheap on slow hardware, because a human review of the plan prevents long wasted generation.

### Gaps
- No controlled studies of plan-approval or todo-list UIs in commercial tools were found. The evidence is product documentation only.
- Devin's interactive planning and the GitHub Copilot coding agent's plan features could not be confirmed from primary docs in this session.

## 5. Other PM practices (risk registers, pre-mortems, WBS, critical path, DoR/DoD, change control, WIP limits, timeboxing): any evidence they help agents?

### Takeaway
There is little to no direct empirical evidence for most classic PM artifacts as agent techniques. The closest evidence is indirect: decomposition and planning (a WBS analogue), acceptance criteria (DoR/DoD), dependency-ordered testing (a critical-path analogue), and iteration caps (timeboxing).

### Cited Findings
- **Work breakdown / planning first**: MapCoder's planning agent, MetaGPT's Project Manager task allocation, and AgileCoder's sprint backlog all decompose before coding. — [MapCoder](https://aclanthology.org/2024.acl-long.269); [MetaGPT](https://arxiv.org/html/2308.00352v6); [AgileCoder](https://arxiv.org/html/2406.11912v2)
- Self-Planning code generation (Jiang et al., arXiv 2303.06689, 2023) reported up to about 25% relative Pass@1 gain from planning before coding. **[recalled, not re-fetched]** — [Self-planning](https://arxiv.org/abs/2303.06689)
- **Dependency ordering**: AgileCoder's Dynamic Code Graph orders tests in reverse topological order and scopes testing to changed files plus their dependents. — [AgileCoder](https://arxiv.org/html/2406.11912v2)
- **Definition of Done / acceptance criteria**: AgileCoder's backlog carries acceptance criteria, and both the Senior Developer review and the PM's sprint review check against them. — [AgileCoder](https://arxiv.org/html/2406.11912v2)
- **Timeboxing / retry caps**: MetaGPT caps debug retries at 3. AgileCoder ran 1.64 sprints on average. — [MetaGPT](https://arxiv.org/html/2308.00352v6); [AgileCoder](https://arxiv.org/html/2406.11912v2)
- MAST lists "step repetition" and "unaware of termination conditions" among its failure modes, which supports explicit stop criteria. **[failure-mode names recalled; taxonomy confirmed]** — [MAST](https://arxiv.org/abs/2503.13657)
- **Change control / supervisor**: CodeAgent (Tang et al.) uses a QA-Checker to stop conversation drift. **[recalled]** — [arXiv 2402.02172](https://arxiv.org/abs/2402.02172)

### Inferences
Each item below maps a PM practice onto a single sequential local-model harness.

- **Definition of Ready**: a short checklist before coding (inputs known, acceptance tests exist, ambiguity check passed). It is cheap and backed by ClarifyGPT and Ambig-SWE.
- **Definition of Done**: harness-run checks, not the model's say-so.
- **WIP limit = 1**: one todo in progress at a time. This matches the todo-list UX in Claude Code and Cursor, and keeps the weak model's context focused.
- **Timebox**: hard caps on retries per step (about 3) and on sprints (1-2).
- **Pre-mortem or risk register**: possibly useful as a single "what could break / edge cases" step, similar to AlphaCodium's problem reflection and test reasoning. However, there is no direct evidence for it as a separate artifact.
- **Change control**: re-plan only on test failure or user request, and diff the new plan against the old so the user can approve it.

### Gaps
- No studies were found that test risk registers, pre-mortems, critical-path analysis, change control boards or WIP limits as LLM-agent techniques. The recommendations above are inferences, not findings.
