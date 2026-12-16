# Step driver: making weak local models good agents

Design notes for an optional daemon mode (`daemon_mode: steps`). Goal: let small models (LFM2.5-8B-A1B and the
like) finish multi-step work on CPU-only machines, where reading the prompt (~58 tok/s on the T480) is the bottleneck.

Status: idea list, not built yet. Research findings will be added below.

## Why

- The current loop re-sends the whole conversation on every step. By step 10 that is 4-5k tokens, about 80 s of
  reading before the model writes anything.
- Small models plan badly, make the smallest possible change, and claim success the checks contradict.
  - Measured on the "fix the script and its desktop shortcut" request: 2 of 6 runs fixed both files.
- What helped so far was always code, not prompt wording: file checks, near-match edits, JSON rescue, re-checks.

## Core design

1. **Plan** (one call, thinking on): break the request into 2-6 steps of about one file each, as a checklist.
   Known task types can use a plan template instead.
2. **Each step gets a fresh, small prompt** (~1-1.5k tokens), never the full history:
   - the original request
   - the checklist, with done items ticked
   - a **state card written by code, not the model:** files changed, the last command and its exit code, and
     current check results
   - only the files that step needs
3. **Code verifies each step** with file checks, syntax checks and test commands. On failure, retry once with the
   error, then split the step smaller (ADaPT-style).
4. **The final answer is built from the state card and checklist,** so the model can't claim work that wasn't done.
5. **Short requests skip the driver** ("what port is in config.toml?" doesn't need a planner).

Principle: summaries written by code, not by the model. Model-written summaries lose the details that matter
(which line failed). Masking old tool output did about as well as LLM summaries in a 2025 JetBrains study.

## Steps the executor can change

The model doing a step returns one of these instead of just "done":

| Result | Meaning | What code does |
|---|---|---|
| `done` | Says it finished | Runs the step's done-check; only a passing check counts as done |
| `blocked: <why>` | Missing a fact or a file | Adds a short "find out" step before it |
| `change: <new steps>` | This step is wrong or too big | Replaces the step with the new ones |
| `escalate` | Needs deeper thinking | Moves up the escalation ladder |

Guardrail: at most about 3 change requests per task. Otherwise weak models rewrite the plan instead of working.

## Project-management ideas

1. **Plan only the next step or two in detail ("rolling wave" planning).** The rest is a one-line outline, filled
   in when it's next and the earlier results are known. A bad early guess then costs only one step.
2. **Write the done-check before the step runs ("definition of done").** Every step gets a check code can run, for
   example "`desktop-file-validate` passes" or "`printf 'shake\n' | python3 f` prints `> `". Weak models write
   checks better than they do the work.
3. **Don't start a step that isn't ready ("definition of ready").** A step starts only when what it needs is known
   (the path, the error text). Otherwise insert a short "find out" step, like an agile spike.
4. **One change per step (a work-in-progress limit of 1).** Each step touches one file: smaller diffs, fewer
   failed edits, and it's clear which step broke something.
5. **Give each step a time box** (for example 4 model calls or 3 minutes). When it runs out, split the step or
   escalate instead of looping.
6. **An escalation ladder for "think harder":**
   1. a quick call with thinking skipped
   2. a call with thinking on
   3. thinking plus more context (the whole file, related files, the error history)
   4. a bigger model (Qwen3-30B-A3B, ~18 GB, fits alongside LFM2.5, ~5 GB, in 31 GB of RAM)
   5. asking the user a specific question
7. **Separate the doer and the reviewer.** Code checks first. For judgment calls, ask a narrow yes/no question with
   no history ("Here's the diff. Does it make the script show a prompt?").
8. **The user as product owner.** In ask mode, show the plan as an editable checklist before running it, and keep
   it ticking live. Ask one question up front when the request is unclear.
9. **Retrospectives that feed a per-model playbook / prompt optimizer.** After each task, code records which steps
   failed, which checks caught what, and how far it escalated. That builds plan templates and hints, scored by the
   test suite. Keep only lessons from tasks that passed their checks.
10. **Pick the best of several plans.** Write 3 short plans with thinking off (~5 s each) and pick one by
    code-scored rules: every step has a done-check, fewest files touched, no vague steps.

## Build order

1. **Step driver core:**
   - plan with done-checks, only the next one or two steps in detail
   - a fresh, small prompt per step, with a code-written state card
   - code-verified "done", and per-step time boxes
2. **Executor results** (`done`, `blocked`, `change`, `escalate`) with the change-request cap.
3. **Escalation ladder,** including handing a step to Qwen3-30B.
4. **Live checklist and plan approval** in the terminal.
5. **Retrospective log,** which later feeds the playbook and prompt optimizer.

After each stage, run the 17-task suite (`~/Documents/AI tests/daemon-test`) and the 8-ball repair request against
the current loop, and keep only what measurably helps.

## Research findings (2026-12-16)

Full report with citations: [reports/Small model agent step design.md](reports/Small%20model%20agent%20step%20design.md).
Raw notes: `research_notes/Small model agent step design/`.

**Headline:** small models succeed when code owns control flow, checks and state, and the model only fills narrow,
checkable blanks. This matches our own results: code fixes helped, prompt wording didn't.

**Changes to the ideas above, in priority order** (details and sources in the report's last section):

1. **Validation protocol first.** Use about 12 tuning tasks and 5 held-out tasks, with 3 paired, interleaved runs per
   variant. Compare per-task differences against an acceptance rule set in advance. Freeze sampling at Liquid's
   settings (temperature 0.2, top_k 80, repetition penalty 1.05). A single run is ±2 tasks of noise.
2. **Done-checks come from harness templates, not the model.** A check the model writes is kept only if it *fails*
   before the step runs (the Agentless rule). Drop "weak models write checks better than the work": it's unsupported.
3. **Edits rewrite a whole span the harness picks:** the whole file if it's small, otherwise one function or block of
   60-100 lines. Add a lint gate that reverts broken edits. Keep near-match search/replace as a fallback.
4. **Prompt layout for the hybrid cache floor:**
   - Keep a byte-identical prefix: system prompt, tools, original request.
   - Put everything that changes in the last user message, ending with the step goal.
   - Count calls as a cost: about 9 s each, from the ~510-token re-read.
   - Test raw llama-server against LM Studio.
5. **Windowed and skeleton file views:** 60-100 lines around the target, plus signatures for the rest of the file.
6. **Shorter escalation ladder:**
   1. one retry with a code-written error and more context
   2. Qwen3-30B-A3B for the step or the plan
   3. the user

   Escalate only on verifiable signals. Skipping thinking is a speed mode for trivial steps, not a rung.
7. **Measure planning against no planning** (`plan: off|template|lfm|qwen30b`). An untrained planner cut success
   from 37% to 24% in one study. Use a rigid schema: file, action and check ID per step. For single-file tasks, try
   ADaPT order: just do it, and decompose only if it fails.
8. **Specific error feedback written by code**, such as "closest match at line 42 differs in indentation". A/B test
   dropping the failed call from history.
9. **The reviewer is code or the bigger model, never the same weak model** (self-correction makes weak models
   worse). A same-model review may only flag "unsure".
10. **Tool interface:**
    - Use LFM's native tool-call format, or ask for JSON ("Output function calls as JSON" in the system prompt).
    - Show 2-4 tools per step, with familiar names.
    - Constrain tool names, but not free-text arguments.
11. **Best-of-N applies to failed steps, not plans.** Sample 2-3 candidate edits and keep the first that passes its
    check. If the candidates disagree, ask the user.
12. **`blocked` and `change` are accepted only when code confirms them.** Cap change requests at about 3.
13. **Timebox in calls:** about 3 per step. Escalate at once on the same action with the same result twice.
14. **Playbook entries are admitted only if they pass the validation protocol on held-out tasks.** A stronger model
    proposes them from failed runs.
15. **Clarifying questions are triggered by code:** a missing file, several matching targets, no checkable done
    condition, or sampled candidates disagreeing.
16. **Keep WIP 1, but aim for 2-4 steps.** Splitting coupled changes into many hand-offs backfires.
17. **Cheap experiments:** code pre-scaffolds files from templates, and llama.cpp's n-gram speculative decoding.

**Keep unchanged:** the code-written state card, the final answer built from it, the skip path for short requests,
and "summaries written by code, not by the model". These are the best-supported parts of the design.

**Quick wins for the current daemon:**
- Add "Output function calls as JSON" to the system prompt and set Liquid's sampling settings.
- Rewrite failed edits as whole spans.
- Re-test with the 3-run protocol.

## Two-model mode (draft, 2026-12-16)

### Settings

| Setting | Values | Default |
|---|---|---|
| `daemon_models` | `single` / `pair` | `single` |
| `daemon_worker_model` | the fast model | LFM2.5-8B-A1B |
| `daemon_lead_model` | the strong model (pair mode only) | Qwen3-30B-A3B (or Qwen3-Coder-30B-A3B for code) |
| `daemon_lead_role` | `plan` / `plan+rescue` / `plan+rescue+judge` | `plan+rescue` |
| `daemon_lead_budget` | most lead calls per request | 3 |
| `daemon_route` | `auto` / `worker` / `lead` | `auto` |

### Who decides what

1. **Code** runs the checks, keeps the state card, sets the budgets, and is the only thing that can mark a step done.
   Neither model can overrule a failed check.
2. **The lead** (Qwen3-30B) plans, approves change requests that widen the scope, takes over failed steps, and
   answers judgment questions that have no code check. It sees only a short briefing, never the whole history.
3. **The worker** (LFM2.5) does the steps. It can return `done`, `blocked`, `change` or `escalate`, but code must
   confirm each one.
4. **The user** is asked when the lead runs out of budget or can't settle something.

### How a request flows

1. **Route** (code, no model call):
   - Short or one-file requests go to the worker, tried directly first (ADaPT-style).
   - Multi-file requests, "fix"/"broken" requests, or an unknown target go to the lead for a plan.
   - Task types the retrospective log marks as too hard for the worker go to the lead from the start.
2. **Plan** (lead, once): a rigid schema of about 100-150 tokens, one line per step:
   `file | action | check template`. Code rejects a plan that breaks the schema and asks once more.
3. **Do each step** (worker), with a fresh small prompt:
   - the request, the checklist and the state card
   - a 60-100-line file window
   - the step goal last

   It rewrites a whole span, then the lint gate and the done-check run.
4. **When a step fails:**
   1. the worker retries once, with a specific error written by code
   2. the worker writes 2 candidate fixes, and the first that passes wins
   3. the lead takes over the step and rewrites the span; the worker then continues

   If the candidates disagree, the lead decides which is right or asks the user.
5. **Change requests:** code confirms `blocked` and in-scope `change` requests. A `change` that adds files or goals
   goes to the lead. At most 3 per request.
6. **Finish:** code builds the final answer from the state card. An optional yes/no judgment from the lead, without
   thinking.

### Speed tricks

**Cache each model the way it allows:**
- **Lead (Qwen3-30B):** not a hybrid model, so prefix caching should work. Give it one conversation per request,
  only ever added to (fixed system prompt plus request, then briefings appended).
- **Worker (LFM2.5):** re-reads about 510 tokens per call no matter what. Give it a fresh small prompt per step,
  with a fixed start that ends at a message boundary.

**Keep lead output tiny** (~8.4 tok/s): schema plans, one-word verdicts, one-span takeovers.

**Thinking:**
- **Lead:** on for plans and takeovers, off for verdicts (`/no_think`). Cap it with `max_tokens`.
- **Worker:** on, except for trivial action steps (the empty `<think>` prefill).

**Sampling:**
- **Worker:** temperature 0.2, top_k 80, repetition penalty 1.05, and "Output function calls as JSON" in its prompt.
- **Lead:** Qwen's recommended settings.

**Hardware:**
- Keep both models loaded, with no unload timer. Lead context 8k, worker context 16k.
- Never run both at once: they share 4 cores. One request slot each.
- Idle-time warming: while the user reads an approval prompt, pre-load the lead's fixed prompt start. A new request,
  or the worker needing the CPU, cancels it.

**Budgets:**
- Lead calls per request: `daemon_lead_budget`. When it's spent, ask the user.
- Worker: about 3 calls per step. The same action with the same result twice escalates at once.

**Learned routing:**
- Per task type, log how often the lead was needed.
- Types above about 50% start with the lead.
- Updated only after passing the 3-run protocol.

### Single-model mode

The same step driver runs, and the same model plays the lead (thinking on, fuller briefing).

**Lost:**
- Independent checks on judgments: those go to the user, since self-review doesn't help.
- Cheap lead calls, because LFM2.5's cache doesn't work well.

**Kept:** code checks, whole-span edits, file windows, candidate fixes on failure, and budgets.

### Estimate for the 8-ball repair (not measured)

| | Today | Pair mode |
|---|---|---|
| Calls | 8-15 worker calls with a growing history | 1 lead plan + about 4 worker steps, maybe 1 takeover |
| Time | 5-15 min, 2 of 6 runs fully fixed | about 3-5 min |

### Build order

1. Measure Qwen3-30B on the T480: prompt reading, cache hits, generation, RAM with both models loaded.
2. Build the 3-run test protocol, with multi-file repair tasks added.
3. Build the step driver in single-model mode and compare it against today's loop.
4. Add lead roles one at a time (plan, then takeover, then judgment), measuring each.
5. Add learned routing and idle-time warming.

### Measurements on the T480 (2026-12-16)

Same planning prompt on both models: about 1.2-1.3k tokens, LM Studio, 4 threads, no tools in the request.

| | LFM2.5-8B-A1B | Qwen3-30B-A3B |
|---|---|---|
| Read, cold | 59 tok/s (23 s) | 24 tok/s (51 s) |
| Same prompt again | 0.1 s | 0.1 s |
| ~110 tokens appended | 2.2 s | 5.2 s |
| Write | 20 tok/s | 9 tok/s |
| Plan, thinking off | ignores `/no_think`: 300 tokens of thinking, no plan | 69 tokens in 9.6 s, usable but loose format |
| Plan, thinking on | 705 tokens, 59 s; kept the invalid `ExecStart` | 720 tokens, 138 s; correct (`Exec=python3 ...`) |
| Load time | 14 s | 50 s |

Findings:
- **Qwen3-30B's cache works:** appending to the conversation costs only the new tokens. The append-only lead
  conversation is confirmed.
- **Changing the system prompt invalidates the whole cache.** Toggling `/no_think` there forced a 49 s re-read. Put
  per-call switches in the last user message only.
- **LFM2.5 also cached cleanly here** (2.2 s for an append), unlike the ~510-token re-read seen in the daemon. That
  floor may come from the tool definitions or the prompt layout, not the model itself. Investigate before designing
  around it.
- **Qwen3-30B with thinking off makes usable short plans in about 10 s** when cached. That is the cheap lead mode.
- **RAM: LM Studio refuses to load both** (Qwen needs ~18.3 GB). With Qwen alone, swap filled up (7/7 GB) for a while.

Options for pair mode:
1. Relax LM Studio's loading guardrail (a freeze risk on 31 GB).
2. Swap models on demand: about 50 s to load Qwen and 14 s to reload LFM. That only suits "plan once at the start".
3. Use a smaller lead, such as a Q3 quant of Qwen3-30B (~14 GB) or a smaller dense model.
