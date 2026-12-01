# DeterminAgent Program of Work — Baseline v1.0

Nov 18, 2026 · @Joel

> **Amendment 1 (Nov 24, 2026): a JavaScript domain, J2 first.** Joel decided to add JavaScript as a third domain, inside Phase 0 and before the 0.7 freeze. It is delivered in two tranches. Tranche 1 is J2 Generate with the execution sandbox (new workstream 0.8). Tranche 2 is J1 Advise and J3 Correct. The input and output contracts for all three are frozen with v1 now. TypeScript and frameworks are out of the POC. The JS checker is JavaScript-only, called from Python and exempt from the parity test. Joel labels. The changes are marked "Amendment 1" below, and the estimate is in [JavaScript domain](#javascript-domain-amendment-1).

> **Amendment 2 (Nov 30, 2026): service economics, proposed.** Joel asked for a workstream that tests whether each service can be monetized: the cost to serve, pricing, the market and alternatives, the quality bar customers would pay for (including human review), freemium limits and break-even. Workstream E runs alongside the phases, starting with Gherkin. It produces a reusable template and a ranked list of further domains, each with performance targets set by monetization feasibility. It proposes target changes but does not make them. The program's targets change only by Joel's decision. See [Workstream E](#workstream-e-service-economics-amendment-2) and its [estimate](#service-economics-amendment-2).

> **Amendment 3 (Nov 30, 2026): a rules-first pipeline for Gherkin, proposed.** Joel asked for a workstream in which RuleSpeak generation and validation are the lead service and validated rules become the input to Gherkin generation. His hypothesis is that more predictable input improves Gherkin significantly. New workstream 0.9 tests it on the existing golden set first, separating the effect of the RuleSpeak form from the extra information the rules carry, and it measures the compounding of T1 and T2 errors before anything is adopted. No target, contract or golden case changes until the experiment decides. See [0.9](#phase-0-foundations), the [design](rules-first-pipeline.md) and its [estimate](#rules-first-pipeline-amendment-3).

> **Amendment 4 (Dec 1, 2026): clarification rounds, proposed.** Joel asked whether the harness can gather missing detail over more than one round, where one answer raises a further question. Today it can't. A request is one shot: an ask returns questions and the request ends, the v1 contract has no way to send answers back, and nothing links a follow-up to the request it answers. This amendment adds clarification rounds across four places: an optional answers field in the 0.7 contracts (it must land before the v1 freeze), the answer step in the 0.6 intake sprint, a round loop with a round limit and a receipt per round in the 1.4 orchestrator, and multi-round golden cases to measure it. See [0.10](#phase-0-foundations) and its [estimate](#clarification-rounds-amendment-4).

## Purpose and design principles

DeterminAgent routes structured requests to narrow, specialized small language models (SLMs) using deterministic logic, and improves itself from its own execution traces. This program delivers it in five phases, each closed by a measurable exit gate.

- **Constrain input at the edge.** User intent is captured in a strongly typed schema before processing begins. Free text is the exception, not the default.
- **Deterministic at runtime, optimized offline.** Every routing decision is reproducible and explainable. Learning happens offline from traces and ships as versioned configuration.
- **Routing is a tunable policy.** Reflex, lookup, pattern rules and an LLM fallback are tiers. Their order, thresholds and rule set are parameters under optimization.
- **Nothing ships unmeasured.** Every change, whether code, prompt, rule or routing config, passes the same evaluation gate.
- **Every node leaves a receipt.** Each node transition emits a structured, tamper-evident record.
- **Build the loop before the lens.** The automated improvement loop comes before visual developer tooling.

## Success criteria and program metrics

The program succeeds when routing is accurate, cheap and fully deterministic, and when failures turn into shipped, verified fixes without manual debugging. The targets below are starting proposals for the two POC tasks; Phase 0 recalibrates them once baselines are measured.

Two reference points anchor them. First, typed input should make routing nearly a lookup, so routing tolerates no regression. Second, every golden-set run also goes through a general-purpose LLM as a comparison baseline, which makes the cost and quality case explicit.

| Metric | Definition | Initial target | Regression tolerance |
| --- | --- | --- | --- |
| Routing accuracy | Share of golden-set requests sent to the expected task and SLM | ≥ 99% | None; any drop fails the gate |
| Output well-formedness | Gherkin parses with the official parser; a RuleSpeak statement matches an approved sentence template | 100% after validator retry; ≥ 95% on first pass | None on final; −2 points on first pass |
| Task success rate | Ends Resolved and passes acceptance checks or the scoring rubric | ≥ 85% at POC exit; ≥ 90% at Phase 3 exit | −1 point |
| Validation precision / recall | RuleSpeak validation: share of flagged defects that are real / share of real defects flagged | ≥ 90% / ≥ 85% | −2 points each |
| Violation rate | Share of requests ending Violated | ≤ 1% | Any increase fails the gate |
| Quality vs. LLM baseline | Task success compared with the general-purpose LLM on the same cases | Within 5 points | Not gated; tracked |
| Cost per request | Model and compute spend, relative to the LLM baseline | ≤ 20% of baseline | +10% |
| Routing latency (p95) | Time spent in validation and routing, excluding the model | ≤ 50 ms | +10% |
| End-to-end latency (p95) | Validated input to validated output | Set from the Phase 0 baseline | +10% |
| Fallback rate | Share of requests handled by the LLM fallback tier (Phase 3 on) | ≤ 10% at Phase 3 entry, falling each cycle | +2 points |
| Time to remediate | New failure class appearing to a verified fix in production | Set after the first Phase 3 cycles | Tracked |
| Shipped regressions | Changes that passed the gate but degraded a metric in production | 0 | Each one triggers a gate review |

Tolerances of 1 to 2 points only mean something with enough cases. Start with at least 300 cases per task, grow toward 1,000 from production traces, and compare candidates with a paired test on the same cases.

## Phase 0: Foundations

Phase 0 produces the yardstick and the contracts everything else is built against: a golden evaluation set for RuleSpeak and Gherkin, baseline metrics, a fine-tuning readiness verdict, the intake pattern and frozen v1 schemas.

- **0.1 Domain specification.** The POC covers two domains and three tasks:
  - **RuleSpeak generation:** business intent in, conformant rule statements out.
  - **RuleSpeak validation:** rule statements in, conformance verdict and defects out.
  - **Gherkin requirements:** user requirement in, a feature with Given/When/Then scenarios out.
  - **JavaScript generation (J2, Amendment 1, tranche 1):** a typed function spec in, an ES module that exports the function out. It is accepted if it parses, is lint-clean under the JS profile and passes the case's hidden tests in the sandbox.
  - **JavaScript advise (J1) and correct (J3), tranche 2:** code in, findings out (J1); code and a failure signal in, a corrected module out (J3).

  Formalize each grammar: the approved RuleSpeak sentence templates and keywords, and the official Gherkin grammar. Much of the checking can then be deterministic (parser and template match), leaving the SLM only the semantic work.
- **0.2 Golden evaluation set.** For each task, a versioned set of labelled cases: typed input, expected route, and expected output or an acceptance rubric. RuleSpeak validation cases carry labelled defects. Include edge cases and adversarial inputs, and a held-out split that is never used for tuning.
- **0.3 Baselines and targets.** Measure every metric on the golden set, both for candidate SLMs and for the general-purpose LLM baseline, then confirm or adjust the initial targets.
- **0.4 SLM strategy (off-the-shelf first).** Evaluate off-the-shelf candidates for each task, with prompt optimization, against the golden set. A task moves to fine-tuning only if it misses its targets after prompt work.
- **0.5 Fine-tuning readiness assessment.** Answers whether fine-tuning is feasible if needed, before it is needed. It inventories:
  - **Data:** enough labelled pairs per task from the golden set, expert-written examples and validated synthetic data.
  - **Compute:** GPU access for parameter-efficient fine-tuning (LoRA or QLoRA) of a small model.
  - **Skills:** someone who can run training, evaluation and hyperparameter work.
  - **Serving:** hosting for adapter-based or fully fine-tuned models.

  Output: a ready / not-ready verdict per resource, the gaps, and the LOE to close them.
- **0.6 Intake UX design sprint.** A time-boxed sprint that picks the intake pattern:
  1. Map who writes rules and requirements, and what they start from.
  2. Sketch three concepts: a typed form, a template-guided editor (pick a RuleSpeak template or fill Given/When/Then slots) and a node canvas.
  3. Prototype the two strongest as clickable mock-ups.
  4. Test with target users on real tasks. Measure completion, time taken, free-text leakage and schema rejection rate.
  5. Choose the pattern, then the UI stack.
- **0.7 Contracts.** Freeze the typed input schema and the output schemas for each task, plus the handoff schemas for downstream tools and governance registers. Orchestration starts synchronous behind an interface, so a durable workflow engine can be added later without touching nodes.
- **0.8 Execution sandbox (Amendment 1).** An isolated runner for model-written JavaScript. It has no network, file system or child processes, enforces CPU, memory and time limits, and uses a fixed clock and seed. It captures parse, lint and per-test results in the `js_execution` contract. Any escape attempt fails the gate.
- **0.9 Rules-first pipeline (Amendment 3, proposed).** Tests whether validated RuleSpeak rules, used as T3's input, improve Gherkin. Experiment R1 runs T3 on Qwen3 8B over the 60 T3 cases in five arms: requirement only, requirement plus the screen 10 expectation rules, plus validated rules, plus the same content as plain sentences, and (R2) plus rules from T1 and T2 with no human review. The rules are drafted blind to the golden expected outputs and frozen before any run, and Joel labels the arms blind. A positive result is confirmed on a fresh batch of chain cases (intent, rules, requirement) before the program adopts the pipeline. The design, decision rule and compounding-error analysis are in [rules-first-pipeline.md](rules-first-pipeline.md).
- **0.10 Clarification rounds (Amendment 4, proposed).** Lets a request gather missing detail over more than one round, so an ask is a step in a conversation rather than the end of one:
  - **Contracts (0.7, before the v1 freeze).** Each returned question gains an optional stable `id`. The request gains two optional fields: `clarifications` (the questions asked so far, each with the user's answer as text or a chosen alternative, and the round it came from) and `prior_request_id` (the request it follows). Both are additive and optional, so the change is allowed only until the 0.6 intake choice freezes v1. A new reason code, `CLARIFICATION_LIMIT`, ends a request that is still asking at the round limit.
  - **Model behaviour.** The prompts treat answers as part of the input. A model may ask again only about what is still open, never re-asks an answered question, and drafts once nothing is open. A deterministic check rejects a reply that repeats an answered question.
  - **Intake (0.6).** The sprint designs how questions and alternatives are shown and answered (pick an alternative or write an answer), and adds a two-round task to the user tests, timing each round.
  - **Golden cases (0.2).** About 40 multi-round cases, 20 for T1 and 20 for T3, seeded from the existing ask cases (the clarified copies the [rules-first design](rules-first-pipeline.md) already plans). Each carries scripted answers, and about half are built so the first answer leaves a further question open. They measure resolution within the limit, rounds taken, repeated questions and the final output's rubric score. The eval runner gains a scripted answerer to play the user.

**Exit gate:** golden set v1 exists for the POC domains (with J2 under Amendment 1), the 0.8 sandbox runs J2 cases deterministically, baselines are measured and targets set, an off-the-shelf model is selected per task (or flagged for fine-tuning), the fine-tuning readiness verdict is in, the intake pattern is chosen, and the input and output schemas are frozen at v1.

## Phase 1: Proof of concept

The POC proves that constrained input can be routed to the right SLM, with no LLM in the routing path, at the accuracy targets set in Phase 0.

- **1.1 Input formalization.** A middleware parser turns structured intake into the typed request object, validated against the JSON Schema and an AST check. Malformed input is rejected with a typed reason code.
- **1.2 Tiered routing engine.** The router is a cascade, tried cheapest first:
  1. **Reflex:** exact or cached matches return immediately.
  2. **Lookup:** typed fields map directly to a domain.
  3. **Pattern rules:** regex and if-then rules handle partial structure.

  The tier order, thresholds and rules live in versioned configuration, not code. In the POC, input no tier matches ends Rejected with a reason code. The LLM fallback tier arrives in Phase 3.
- **1.3 Parameter-bound execution.** Strict, parameter-bound system prompts are written for each POC domain. A templating engine injects the typed payload, and each output is validated against its downstream contract.
- **1.4 Pipeline orchestrator.** It moves each request through validation, routing, SLM execution and output validation, synchronously, behind an orchestration interface. A durable workflow engine can replace it later without changing any node. With Amendment 4 it also runs clarification rounds: each round is a new request that carries every earlier answer and the id of the request it follows, so the server stays stateless. A request still asking after the round limit (3 by default, set per task) ends with `CLARIFICATION_LIMIT` and its open questions. Every round emits its own receipt, linked to the previous round's (2.3).

**Exit gate:** routing accuracy and task success on the golden set meet their Phase 0 targets, the routing path makes zero LLM calls, and p95 latency and cost per request are recorded.

## Phase 2: Trace substrate

Phase 2 makes every execution observable and verifiable, so that failures become structured learning data rather than log archaeology.

- **2.1 Trace interceptor.** Middleware wraps each node and captures the node id, hashes of its input and output, state mutations, latency, the routing tier and rule that fired, and the exit status.
- **2.2 Exit status taxonomy.** Every node ends in one of three statuses, each documented with examples:
  - **Resolved:** completed and passed output validation.
  - **Rejected:** refused by a validator or the router, with a reason code.
  - **Violated:** completed, but broke a contract or policy.
- **2.3 Execution receipts.** One receipt is emitted per node transition, mirroring the capsule's AST structure. Receipts go to an append-only store. Each receipt carries the hash of the previous one, so any tampering breaks the chain.
- **2.4 Trace query API.** Traces can be retrieved by request, node, rule, status and time range. This API is the input to Phase 3.

**Exit gate:** every node transition emits a receipt, chain verification passes, and any request can be replayed programmatically from its receipts.

## Phase 3: Self-improvement loop

Phase 3 delivers the product's defining capability: failed traces become proposed changes, and only changes that pass the evaluation gate reach production.

```mermaid
flowchart LR
  T[Failed and Violated traces] --> C[3.1 Failure classifier]
  C --> P[3.2 Change proposal]
  P --> G{3.3 Evaluation gate}
  G -- fail --> P
  G -- pass --> R[3.5 Staged rollout]
  R -- new traces --> T
```

A candidate that fails the gate goes back for revision. Shipped changes produce new traces that feed the next cycle.

- **3.1 Failure classifier.** Failed and Violated traces are grouped into failure classes and assigned a layer:
  - **Harness (procedural):** tool loops, dropped state, contract breaks. These become an engineering change.
  - **Context (behavioral):** wrong tone or misclassification inside a domain. These become a prompt or skill-config change.
  - **Routing:** unmapped or misrouted requests. These become a routing-policy change.
- **3.2 Change proposal.** Candidate fixes are generated as diffs to versioned artifacts (prompts, skill configs, routing config). Harness fixes become engineering tickets and are never applied automatically.
- **3.3 Evaluation gate.** Every candidate runs against the golden set and the regression suite. It must improve its target failure class without moving any other metric past its tolerance. Confirmed failures are added to the golden set.
- **3.4 Routing policy optimization.** The LLM fallback tier joins the routing cascade. Its decisions are mined offline, and the optimizer may:
  - promote a recurring fallback decision into a deterministic rule
  - demote an unreliable rule back to fallback
  - prune unused or conflicting rules
  - reorder tiers and tune thresholds

  Candidate policies are scored on accuracy, latency and cost, then frozen as a new routing-config version. Runtime routing stays deterministic.
- **3.5 Staged rollout.** Changes go out through shadow traffic, then canary, then full release, with automatic rollback on any metric breach.

**Exit gate:** at least one full cycle has run end to end for each layer, the fallback rate is falling, and no regression has shipped.

## Phase 4: Developer tooling

Phase 4 lets engineers see why a run failed, starting from its receipts, without reading logs. It can begin once Phase 2 receipts exist and run alongside Phase 3.

- **4.1 Trace replay.** A dry-run mode overlays trace data on the visual canvas, with timeline scrubbing to step forward and backward through state changes.
- **4.2 Nested traces.** Breadcrumb navigation through nested capsules. Users can step over a sub-routine on the main canvas, or step into it to inspect the child capsule on its own.
- **4.3 Semantic diff.** A side-panel diff compares actual output with the golden expected output, and one version with the next. Array-aware longest-common-subsequence diffing (Myers) isolates exact insertions, deletions and correct items.
- **4.4 Routing inspector.** Shows which tier and rule fired for a request, and why.

The UI stack follows the Phase 0 intake-UX findings.

**Exit gate:** a developer can trace a Violated receipt to its root cause inside the tooling, and time to diagnose is measured against the baseline.

## Workstream E: Service economics (Amendment 2)

Workstream E asks, for each service, whether customers would pay for it, at what price and quality, and what volume pays for it. It runs alongside the phases. It needs measured quality and latency, so each service enters once its 0.4 screen is scored on expert labels. Each analysis is refreshed at Phase 1 exit, when serving cost is measured on production hardware.

- **E.1 Gherkin economics.** The first service, with a pay-per-request developer API as the base case, sold freemium. Free usage is capped to fit free hosting allowances, and capacity is bought only as paid requests arrive. It covers cost to serve on token APIs, serverless and dedicated GPUs, and the market and alternatives (including prompting a frontier model directly). It also covers a human-review model that prices quality, break-even, and the stages and triggers for scaling up ([docs/economics/gherkin.md](economics/gherkin.md)).
- **E.2 Template.** The method, inputs and calculator, so any free SLM-based service can be put through the same analysis. Each input is tagged measured, quoted or assumed ([docs/economics/template.md](economics/template.md), `config/economics/`, `tools/economics/model.py`).
- **E.3 Domain prioritization.** A monetization feasibility score that ranks further domains, and first performance targets for each, set by what would make it sellable ([docs/economics/domains.md](economics/domains.md)).
- **E.4 Do-it-yourself baseline arm.** Runs the cheapest frontier small model with the same prompt but without the checkers, next to the 0.3 LLM baseline. The gap between the two is what a customer would pay for. It needs the API access already open under 0.3.
- **E.5 Further domains.** The template applied to the top-ranked domains, two to four sessions each.
- **E.6 Refresh.** Rerun each analysis with measured serving cost at Phase 1 exit, and re-check vendor prices.

**Exit criterion (per service):** a verdict of charge now, free beta until the bar, bundle only, or keep free or drop. It comes with a proposed quality bar to start charging, freemium limits, and scale-up triggers, and Joel accepts or amends it. Any change to program targets goes through the normal decision table.

## Governance and change control

Automation stops at code: configuration changes can ship automatically after the gate, harness changes never do, and the golden set changes only with human review.

| Change type | Applied automatically? | Approval | Rollback |
| --- | --- | --- | --- |
| Routing config (promote, demote, prune, reorder) | Yes, after gate and canary | Human review for a new class of rule | Revert to previous config version |
| Prompt or skill config | Yes, after gate and canary | Spot review of a sample | Revert to previous config version |
| Harness or execution code | No | Engineering code review | Standard deployment rollback |
| Golden set and regression suite | No | Human review; it defines "correct" | Revert to previous set version |

- Every change is logged to the AI management system's governance register, linked to the receipts that triggered it and to its gate results.
- Each domain has a cap on its routing rules, set in Phase 0. A scheduled review prunes stale or overlapping rules.

## Sequencing, risks and open decisions

The phases run in order and each one opens only when the previous gate passes. The one planned overlap is Phase 4, which can start once Phase 2 receipts exist.

```mermaid
flowchart LR
  P0[Phase 0: Foundations] -->|gate| P1[Phase 1: Proof of concept]
  P1 -->|gate| P2[Phase 2: Trace substrate]
  P2 -->|gate| P3[Phase 3: Self-improvement loop]
  P2 -. receipts exist .-> P4[Phase 4: Developer tooling]
  P3 -->|gate| P4
  style P3 stroke-width:3px
```

The learning loop (Phase 3) is highlighted because it is the program's defining capability.

| Risk | Mitigation |
| --- | --- |
| Off-the-shelf SLMs know RuleSpeak poorly; it has far fewer public examples than Gherkin | Template-constrained generation plus a deterministic conformance checker; fine-tuning readiness assessed in Phase 0 |
| Intake is too strict, so users abandon it or free text leaks in | Intake design sprint in Phase 0; track the schema rejection rate |
| Golden set does not represent real traffic | Refresh it from production traces; keep a held-out split |
| Optimizer overfits the golden set | Score on the held-out split and shadow traffic before canary |
| Routing rules sprawl | Prune and demote moves, per-domain caps, scheduled review |
| An SLM falls short for its task | Fine-tune if ready; otherwise route that task to a larger model |
| Automated changes drift behavior | Evaluation gate, canary and automatic rollback |
| Clarification rounds don't converge, or users tire of answering (Amendment 4) | A round limit with a typed reason code, no repeated questions, alternatives offered where helpful, and rounds to resolution measured in 0.6 and on the multi-round golden cases |

**Decisions**

| Decision | Resolution |
| --- | --- |
| POC domains | RuleSpeak business rules (generation and validation) and Gherkin user requirements |
| SLM sourcing | Off-the-shelf first; fine-tune a task only if it misses targets after prompt work. Readiness assessed in Phase 0 (0.5) |
| Orchestration | Synchronous behind an interface; durable engine added later, off the critical path |
| Intake UX and UI stack | Decided by the Phase 0 design sprint (0.6) |
| Metric targets and tolerances | Initial proposals in the metrics table; recalibrated in Phase 0 |
| Planning unit | Estimated and actual level of effort per workstream, in agent sessions; no calendar dates |

## Level of effort

The whole program is estimated at 218 to 360 agent sessions, with Phase 0 and Phase 3 carrying the most effort. One agent session is assumed to produce one reviewed, committed increment. Recalibrate the estimates once the first workstreams have actuals.

| Workstream | Estimated LOE (agent sessions) | Actual LOE (agent sessions) |
| --- | --- | --- |
| **Phase 0: Foundations** | **54–94** |  |
| 0.1 Domain specification | 6–10 |  |
| 0.2 Golden evaluation set \* | 16–24 |  |
| 0.3 Baselines and targets | 6–10 |  |
| 0.4 SLM strategy | 8–14 |  |
| 0.5 Fine-tuning readiness | 4–6 |  |
| 0.6 Intake UX design sprint \* | 10–20 |  |
| 0.7 Contracts | 4–10 |  |
| **Phase 1: Proof of concept** | **32–56** |  |
| 1.1 Input formalization | 8–14 |  |
| 1.2 Tiered routing engine | 8–14 |  |
| 1.3 Parameter-bound execution | 10–16 |  |
| 1.4 Pipeline orchestrator | 6–12 |  |
| **Phase 2: Trace substrate** | **24–38** |  |
| 2.1 Trace interceptor | 8–12 |  |
| 2.2 Exit status taxonomy | 2–4 |  |
| 2.3 Execution receipts | 8–12 |  |
| 2.4 Trace query API | 6–10 |  |
| **Phase 3: Self-improvement loop** | **64–102** |  |
| 3.1 Failure classifier | 12–20 |  |
| 3.2 Change proposal | 12–20 |  |
| 3.3 Evaluation gate | 10–16 |  |
| 3.4 Routing policy optimization | 20–30 |  |
| 3.5 Staged rollout | 10–16 |  |
| **Phase 4: Developer tooling** | **44–70** |  |
| 4.1 Trace replay | 16–24 |  |
| 4.2 Nested traces | 10–16 |  |
| 4.3 Semantic diff | 12–20 |  |
| 4.4 Routing inspector | 6–10 |  |

\* Also needs human time that agent sessions don't cover: domain experts labelling golden cases (0.2) and target users taking part in testing (0.6).

### JavaScript domain (Amendment 1)

JavaScript adds an estimated 80 to 149 sessions for all three tasks. Tranche 1 (J2) costs 53 to 96 sessions, and tranche 2 (J1 and J3) costs 32 to 63, including 4 to 8 to reopen baselines. Freezing the J1 and J3 contracts now keeps that reopen cost near the low end. Phase 0's tranche 1 share breaks down as follows. The per-workstream split is my own allocation of the phase total.

| Workstream | Tranche 1: J2 (agent sessions) | What it covers |
| --- | --- | --- |
| **Phase 0, tranche 1** | **27–46** | |
| 0.1 Domain specification | 4–6 | JS profile (ESLint rule set as YAML), defect taxonomy, checker and fixtures, in `js/` only |
| 0.2 Golden evaluation set \* | 7–12 | 300 J2 cases: spec, reference solution, hidden tests, verified by mutation |
| 0.3 Baselines and targets | 2–4 | Test pass rate for candidates and the LLM baseline |
| 0.4 SLM strategy | 2–4 | Off-the-shelf code models, J2 prompt |
| 0.5 Fine-tuning readiness | 1 | J2 data inventory |
| 0.6 Intake UX design sprint \* | 2–3 | Function-spec intake concept |
| 0.7 Contracts | 3–4 | J1–J3 inputs and outputs, sandbox report, handoff (done as a draft) |
| 0.8 Execution sandbox | 6–12 | Isolated runner, limits, fixed clock and seed, result capture |
| Phases 1–4, tranche 1 | 26–50 | Phase 1 8–14, Phase 2 3–6, Phase 3 10–19, Phase 4 5–11 |

Joel's labelling for tranche 1 is the 300 J2 cases: 20 to 40 hours, or 11 to 22 hours if he reviews the held-out split in full and samples 30% of the tuning split.

### Service economics (Amendment 2)

Workstream E is estimated at 15 to 30 sessions. It sits outside the phase totals, because it doesn't gate any phase.

| Workstream | Estimated LOE (agent sessions) | What it covers |
| --- | --- | --- |
| E.1 Gherkin economics | 2–4 | Cost to serve, market, human-review model, break-even, freemium stages |
| E.2 Template | 2–3 | Method, input file and calculator, tests |
| E.3 Domain prioritization | 2–3 | Feasibility score, ranking, first targets |
| E.4 Do-it-yourself baseline arm | 1–2 | Runner arm without checkers, scored on the same cases (with 0.3) |
| E.5 Further domains (top three) | 6–12 | Two to four sessions each |
| E.6 Refresh at Phase 1 exit | 2–6 | One or two sessions per analysed service |

It also needs Joel's time, which sessions don't cover: developer interviews on price, a priced beta, and timing writers and reviewers in the 0.6 user tests.

### Rules-first pipeline (Amendment 3)

Workstream 0.9 is estimated at 11 to 18 sessions in Phase 0, and 7 to 13 more in Phase 1 if the pipeline is adopted. Each step after R1 runs only if the one before supports the hypothesis, so a negative R1 stops it at about 5 to 8 sessions.

| Workstream | Estimated LOE (agent sessions) | What it covers |
| --- | --- | --- |
| **Phase 0** | **11–18** | |
| 0.9.1 Rules layer | 2–3 | Blind requirement export, drafted rules for 60 cases, checker pass, plain-sentence control, validation workbook |
| 0.9.2 R1 run and scoring | 3–5 | T3 prompts for rules and prose input, notebook arms A to D, blind labelling workbook, paired analysis |
| 0.9.3 R2 chain run | 2–3 | T1 → T2 → T3 in the runner with ask propagation, arm E, T1 rule accuracy |
| 0.9.4 Confirmation batch | 3–5 | About 40 chain cases (intent, rules, requirement), half held-out, labelled and run |
| 0.9.5 Decision | 1–2 | Write-up; contract field and target proposals for Joel |
| **Phase 1, if adopted** | **7–13** | |
| 1.4 Chained orchestration | 3–6 | T1, T2 and T3 as one request, an ask stops the chain, a receipt per link |
| Rule-to-scenario trace check | 2–4 | Each rule has a scenario and each scenario cites a rule |
| Expectation rules from RuleSpeak | 2–3 | The PR 36 rules read limits from the templates |

It also needs Joel's time: validating the drafted rules (1 to 2 hours), labelling R1 blind (3 to 5 hours), and, if the steps continue, R2 (1 to 2 hours) and the confirmation batch (2 to 3 hours). The T2 fidelity check, the strongest guard against compounding errors, is not included; it would be scoped in 0.9.5.

### Clarification rounds (Amendment 4)

Workstream 0.10 is estimated at 7 to 12 sessions in Phase 0 and 3 to 5 in Phase 1. The contract fields come first, because they can only land before the v1 freeze.

| Workstream | Estimated LOE (agent sessions) | What it covers |
| --- | --- | --- |
| **Phase 0** | **7–12** | |
| 0.7 Clarification fields | 1–2 | Question `id`, request `clarifications` and `prior_request_id`, `CLARIFICATION_LIMIT`, schema tests, `to_request` support |
| 0.6 Answer step in intake | 1–2 | Question and alternative display in both concepts, a two-round user-test task |
| T1 and T3 prompts and checks | 1–2 | Answers as input, ask only what is still open, a check against repeated questions |
| Multi-round golden cases | 3–4 | About 40 cases (20 T1, 20 T3) with scripted answers, half needing two rounds, labelling workbook |
| Eval runner: scripted rounds | 1–2 | A scripted answerer, per-round records, round metrics in the scorer |
| **Phase 1** | **3–5** | |
| 1.4 Round loop | 2–3 | Stateless rounds, round limit per task, ask propagation through chained tasks |
| 2.3 hook: receipts per round | 1–2 | One receipt per round, linked to the previous round's |

It also needs Joel's time: labelling the multi-round cases (1 to 2 hours) and the extra 0.6 user-test task.

Not included: fine-tuning itself, if Phase 0 finds it is needed (scoped from the readiness assessment), and the later move to a durable workflow engine.
