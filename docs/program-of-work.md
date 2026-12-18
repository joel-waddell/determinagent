# DeterminAgent Program of Work — v1.1 (draft)

Baseline v1.0, Nov 18, 2026 · v1.1 draft, Dec 18, 2026 · @Joel

v1.1 is Baseline v1.0 with Amendments 1 to 5 folded in. Amendment 1 is adopted. Amendments 2 to 5 are proposed: their direction comes from Joel, and their new targets, thresholds and estimates apply only once he adopts them.

> **Amendment 1 (Nov 24, 2026): a JavaScript domain, J2 first.** Joel decided to add JavaScript as a third domain, inside Phase 0 and before the 0.7 freeze. It is delivered in two tranches. Tranche 1 is J2 Generate with the execution sandbox (new workstream 0.8). Tranche 2 is J1 Advise and J3 Correct. The input and output contracts for all three are frozen with v1 now. TypeScript and frameworks are out of the POC. The JS checker is JavaScript-only, called from Python and exempt from the parity test. Joel labels. The changes are marked "Amendment 1" below, and the estimate is in [JavaScript domain](#javascript-domain-amendment-1).

> **Amendment 2 (Nov 30, 2026): service economics, proposed.** Joel asked for a workstream that tests whether each service can be monetized: the cost to serve, pricing, the market and alternatives, the quality bar customers would pay for (including human review), freemium limits and break-even. Workstream E runs alongside the phases, starting with Gherkin. It produces a reusable template and a ranked list of further domains, each with performance targets set by monetization feasibility. It proposes target changes but does not make them. The program's targets change only by Joel's decision. See [Workstream E](#workstream-e-service-economics-amendment-2) and its [estimate](#service-economics-amendment-2).

> **Amendment 3 (Nov 30, 2026): a rules-first pipeline for Gherkin, proposed.** Joel asked for a workstream in which RuleSpeak generation and validation are the lead service and validated rules become the input to Gherkin generation. His hypothesis is that more predictable input improves Gherkin significantly. New workstream 0.9 tests it on the existing golden set first, separating the effect of the RuleSpeak form from the extra information the rules carry, and it measures the compounding of T1 and T2 errors before anything is adopted. No target, contract or golden case changes until the experiment decides. See [0.9](#phase-0-foundations), the [design](rules-first-pipeline.md) and its [estimate](#rules-first-pipeline-amendment-3).

> **Amendment 4 (Dec 1, 2026): clarification rounds, proposed.** Joel asked whether the harness can gather missing detail over more than one round, where one answer raises a further question. Today it can't. A request is one shot: an ask returns questions and the request ends, the v1 contract has no way to send answers back, and nothing links a follow-up to the request it answers. This amendment adds clarification rounds across four places: an optional answers field in the 0.7 contracts (it must land before the v1 freeze), the answer step in the 0.6 intake sprint, a round loop with a round limit and a receipt per round in the 1.4 orchestrator, and multi-round golden cases to measure it. See [0.10](#phase-0-foundations) and its [estimate](#clarification-rounds-amendment-4).

> **Amendment 5 (Dec 18, 2026): scope by parity, two levels of routing and orchestration, and shrinking inference, proposed.** Joel set three directions. First, each small model is screened for its aptitude in a narrow domain and its prompts are tuned to get the most out of it there, so the program needs a repeatable way to put further domains through the same process. Second, production DeterminAgent should only serve domains that have reached parity with a powerful model. A primary router sends in-scope requests to DeterminAgent and everything else to one more powerful model, and that model's harness can delegate in-scope parts of its work back to DeterminAgent, so the system routes and orchestrates at two levels. Third, the program should evolve toward replacing inference with deterministic processes in general, not only in routing. This amendment adds a design principle and metrics for each, a [two-level architecture](#architecture-two-levels-of-routing-and-orchestration-amendment-5), a parity verdict per task and a scope registry (0.11, 0.12), routing and delegation contract fields (0.13), the primary router, powerful-model route and delegation interface (1.5 to 1.7), inference replacement, parity monitoring and scope signals (3.6 to 3.8), and [Workstream D](#workstream-d-domain-onboarding-amendment-5) for onboarding further domains. See its [estimate](#scope-routing-and-inference-replacement-amendment-5).

## Purpose and design principles

DeterminAgent routes structured requests to narrow, specialized small language models (SLMs) using deterministic logic, and improves itself from its own execution traces. This program delivers it in five phases, each closed by a measurable exit gate.

Small models are only good inside narrow domains, so DeterminAgent is never the whole system (Amendment 5). It serves the domains where it has proven parity with a powerful model, and one powerful model serves everything else. Over time, more traffic moves into DeterminAgent's scope as domains are onboarded, and more of the work inside that scope moves from models to deterministic processes.

- **Constrain input at the edge.** User intent is captured in a strongly typed schema before processing begins. Free text is the exception, not the default.
- **Deterministic at runtime, optimized offline.** Every routing decision is reproducible and explainable. Learning happens offline from traces and ships as versioned configuration.
- **Routing is a tunable policy.** Reflex, lookup and pattern rules are tiers, and the powerful-model route is the fallback for anything they can't place (Amendment 5). Their order, thresholds and rule set are parameters under optimization.
- **Replace inference with deterministic processes (Amendment 5).** Every model call is a cost and a source of variance to be engineered away where the evidence allows. Work moves down a ladder: from the powerful model, to an SLM at parity, to a deterministic process such as a cache, a lookup, a rule, a template, a parser, a solver or generated code. Each improvement cycle should move some work down at least one rung, and the deterministic share of requests is measured and expected to rise.
- **Serve a domain only at parity (Amendment 5).** DeterminAgent handles a task in production only once it has matched the powerful model on that task's held-out cases. Every other request goes to the powerful model. Scope grows by onboarding domains through the same measured process, never by stretching a model past its evidence.
- **Route and orchestrate at more than one level (Amendment 5).** A primary router chooses between DeterminAgent and the powerful model, and DeterminAgent's own router chooses the task and SLM. The powerful model's harness can delegate in-scope parts of its work to DeterminAgent, so orchestration nests too. Delegation only ever goes down a level, never back up.
- **Nothing ships unmeasured.** Every change, whether code, prompt, rule or routing config, passes the same evaluation gate.
- **Every node leaves a receipt.** Each node transition emits a structured, tamper-evident record.
- **Build the loop before the lens.** The automated improvement loop comes before visual developer tooling.

## Architecture: two levels of routing and orchestration (Amendment 5)

```mermaid
flowchart TD
  U[Request: typed intake or free text] --> R1{Level 1: primary router<br/>scope registry lookup}
  R1 -- in scope --> DA[DeterminAgent orchestrator]
  R1 -- out of scope, or unsure --> PM[Powerful-model harness]
  DA --> R2{Level 2: task router<br/>reflex, lookup, pattern rules}
  R2 --> S[SLM or deterministic process<br/>per admitted task]
  S --> V[Output validation]
  PM -- delegated in-scope step --> DA
  PM -- deterministic checks --> C[Conformance cores<br/>parsers and checkers]
  R2 -- no tier matches --> X[Rejected: NO_ROUTE or OUT_OF_SCOPE]
  X -. direct request .-> PM
  X -. delegated request .-> PM2[Back to the harness, which does the step itself]
```

- **Level 1 routing: the primary router.** It reads the scope registry (0.12), a versioned list of the tasks that hold parity status, each with its input contract, model, prompt version and the evidence behind its verdict. A typed request for an admitted task goes to DeterminAgent; that check is a lookup. Anything else, including free text that no deterministic rule can place, goes to the powerful model. When unsure, it routes to the powerful model, because a wrong send to DeterminAgent costs quality and a wrong send to the powerful model only costs money.
- **Level 2 routing: DeterminAgent's task router.** The tiered cascade in 1.2, unchanged in kind. It picks the task and the SLM, or a deterministic process where one has replaced the SLM (3.6).
- **Level 1 orchestration: the powerful-model harness.** One powerful model, behind an adapter so the vendor can change, running in a harness that sees DeterminAgent's admitted tasks as tools. The tools are generated from the scope registry, so they grow and shrink with scope. The harness delegates in two ways: the model calls a tool for a step (for example, "write Gherkin for this requirement"), or a harness rule dispatches a step without asking the model (for example, every RuleSpeak statement the model writes goes through the deterministic checker). The deterministic checkers need no parity status, so the powerful-model route can use them from day one.
- **Level 2 orchestration: DeterminAgent's pipeline.** The 1.4 orchestrator: validation, routing, SLM execution, output validation, chained tasks (Amendment 3) and clarification rounds (Amendment 4).
- **No cycles.** A delegated request carries `origin: delegated` and a depth. DeterminAgent never escalates a delegated request back to the powerful model. If it can't do the step, it returns Rejected with a reason code and the harness does the step itself. The delegation depth limit is 1.
- **Free text.** "Constrain input at the edge" still holds. Free text goes to the powerful model, whose harness may turn part of it into a typed request and delegate it. That makes the powerful model the first formalizer of free text. A deterministic or SLM formalizer can replace it later for a domain, through the same parity method.
- **One trace.** Every request carries one trace across both levels. A delegated call's receipts nest under the powerful-model request that made it (2.3), so a run can be replayed and inspected end to end (4.2).

## Success criteria and program metrics

The program succeeds when routing is accurate, cheap and fully deterministic, and when failures turn into shipped, verified fixes without manual debugging. With Amendment 5 it also succeeds by growth: a rising share of production traffic is handled inside DeterminAgent's scope at parity, and a rising share is handled with no model call at all. The targets below are starting proposals for the two POC tasks; Phase 0 recalibrates them once baselines are measured.

Two reference points anchor them. First, typed input should make routing nearly a lookup, so routing tolerates no regression. Second, every golden-set run also goes through a general-purpose LLM as a comparison baseline, which makes the cost and quality case explicit.

| Metric | Definition | Initial target | Regression tolerance |
| --- | --- | --- | --- |
| Routing accuracy | Share of golden-set requests sent to the expected task and SLM | ≥ 99% | None; any drop fails the gate |
| Output well-formedness | Gherkin parses with the official parser; a RuleSpeak statement matches an approved sentence template | 100% after validator retry; ≥ 95% on first pass | None on final; −2 points on first pass |
| Task success rate | Ends Resolved and passes acceptance checks or the scoring rubric | ≥ 85% at POC exit; ≥ 90% at Phase 3 exit | −1 point |
| Validation precision / recall | RuleSpeak validation: share of flagged defects that are real / share of real defects flagged | ≥ 90% / ≥ 85% | −2 points each |
| Violation rate | Share of requests ending Violated | ≤ 1% | Any increase fails the gate |
| Quality vs. LLM baseline | Task success compared with the general-purpose LLM on the same cases | Within 5 points | Not gated; tracked. Amendment 5 turns it into the parity gate below |
| Parity status (Amendment 5, proposed) | Per task, on its held-out split: task success is non-inferior to the powerful model at a 5-point margin (one-sided paired test, 95%), task success meets its absolute target, violation rate ≤ 1%, and cost ≤ 20% of the powerful model | Required to admit a task to the scope registry | A task that loses parity on held-out or in shadow comparison (3.7) is demoted |
| Primary routing precision (Amendment 5, proposed) | Of requests the primary router sends to DeterminAgent, the share inside an admitted task's input contract | ≥ 99.5% | None; any drop fails the gate |
| In-scope share (Amendment 5, proposed) | Share of production requests that the primary router sends to DeterminAgent, plus delegated steps, over all requests and steps | Set at Phase 1 exit; rising as domains are admitted | Tracked |
| Deterministic share (Amendment 5, proposed) | Share of resolved requests that made no model call: reflex, lookup, rule, template, checker or generated code | Set at Phase 1 exit; rising each Phase 3 cycle | −1 point |
| Model calls per resolved request (Amendment 5, proposed) | Model calls, and tokens, per resolved request, split by route (SLM, powerful model) | Set at Phase 1 exit; falling each Phase 3 cycle | +10% |
| Delegation rate (Amendment 5, proposed) | Share of powerful-model requests that delegate at least one step to DeterminAgent, and the share of delegated steps that end Resolved | Tracked from Phase 1; delegated steps ≥ the task's parity success rate | −2 points on delegated success |
| Cost per request | Model and compute spend, relative to the LLM baseline | ≤ 20% of baseline | +10% |
| Routing latency (p95) | Time spent in validation and routing, excluding the model | ≤ 50 ms | +10% |
| End-to-end latency (p95) | Validated input to validated output | Set from the Phase 0 baseline | +10% |
| Fallback rate | Share of requests handled by the LLM fallback tier (Phase 3 on). With Amendment 5, split in two: the out-of-scope rate (the primary router sends the request to the powerful model) and the escalation rate (an in-scope request DeterminAgent rejects, which then goes to the powerful model) | Escalation ≤ 10% at Phase 3 entry, falling each cycle; out-of-scope falls as domains are admitted | +2 points on escalation |
| Time to remediate | New failure class appearing to a verified fix in production | Set after the first Phase 3 cycles | Tracked |
| Shipped regressions | Changes that passed the gate but degraded a metric in production | 0 | Each one triggers a gate review |

The general-purpose LLM baseline (0.3) becomes the powerful model of Amendment 5. Parity can't be declared without it, so measuring it moves onto the critical path.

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
- **0.11 Domain onboarding method (Amendment 5, proposed).** Writes down what Phase 0 has done for RuleSpeak, Gherkin and JavaScript as a repeatable method with a kit, so any further domain goes through the same steps (Workstream D):
  1. **Specify.** A YAML profile and a deterministic checker in both cores, with fixtures and parity tests. Decide which parts of the task the checker settles with no model.
  2. **Build the golden set.** Typed input, expected route, expected output or rubric, a held-out split, at least 300 cases, labelled by the domain expert.
  3. **Screen for aptitude.** Run the off-the-shelf candidates through a screen preset, scored on the expert's labels. The screen ranks the candidates; it does not drop them against the parity bar or the task target. An untuned score says little about what a model reaches after tuning, so the top two or three candidates per task go on to step 4 whatever their absolute score. A candidate is dropped at this step only if it fails the output contract outright or is clearly beaten by a similar-sized candidate on the same cases.
  4. **Tune, in two stages.** Both stages use dev cases only.
     - **Prompt tuning:** worked examples, checklists, expectation rules, checker-driven retries, and inputs made more predictable (as in Amendment 3).
     - **Fine-tuning:** parameter-efficient fine-tuning (LoRA or QLoRA) of the best one or two candidates once prompt work plateaus below parity, which means two prompt versions in a row add less than 3 points. Training data comes from the dev split, expert-corrected outputs and validated synthetic data, and never from held-out cases. Each fine-tuned model is scored as a new candidate on the same cases.

     Fine-tuning is a standard step of onboarding, not an exception reserved for a task that fails Phase 0.
  5. **Compare.** Run the powerful model over the same cases with the same contract.
  6. **Verdict.** Admitted (parity met), Candidate (below parity after both tuning stages, or fine-tuning not yet tried; keep working), or Not viable (below parity after fine-tuning with no sign of closing the gap, so the powerful model keeps the domain and the deterministic checker stays as a tool for the harness). No task is judged Not viable before it has been fine-tuned.

  The kit is a domain template (profile skeleton, golden-set scaffold, screen preset, prompt skeleton, workbook builders) and a checklist with per-step exit criteria.
- **0.12 Parity verdicts and scope registry v1 (Amendment 5, proposed).** Apply step 6 to T1, T2, T3 and J2 once the 0.3 baseline is measured, and record each verdict in a versioned scope registry (`config/scope/`), read by both cores. On today's numbers no task is likely to be admitted: T1 is at 70% rubric on the pilot, T2 at 90% on the pilot and 72.5% on batch 2 draft labels, T3 at 60%, and J2 is unrun. None of them has been fine-tuned yet, so each is a Candidate, not Not viable. T3 meets the plateau rule now (screens 7 to 9 tie at 60% on 8B and 14B), which makes it the first task for step 4's fine-tuning stage. A task that isn't admitted is not a Phase 0 failure. It means the powerful model serves it until it reaches parity.
- **0.13 Routing and delegation contract fields (Amendment 5, proposed; before the v1 freeze).** Additive and optional: on the request, `origin` (`direct` or `delegated`), `parent_request_id` and `delegation_depth`; on the response and the receipt, `route` (`determinagent` or `powerful_model`) and `scope_registry_version`; a new reason code, `OUT_OF_SCOPE`, for a known task that isn't admitted (distinct from `NO_ROUTE`, which means no task matched). In both cores, with examples and parity tests.

**Exit gate:** golden set v1 exists for the POC domains (with J2 under Amendment 1), the 0.8 sandbox runs J2 cases deterministically, baselines are measured and targets set, an off-the-shelf model is selected per task (or flagged for fine-tuning), the fine-tuning readiness verdict is in, the intake pattern is chosen, and the input and output schemas are frozen at v1. With Amendment 5: the powerful-model baseline is measured, each task has a parity verdict in scope registry v1, and the onboarding method and kit are written. Phase 1 can open with zero admitted tasks, but Phase 1's exit gate needs at least one.

## Phase 1: Proof of concept

The POC proves that constrained input can be routed to the right SLM, with no LLM in the routing path, at the accuracy targets set in Phase 0. With Amendment 5 it also proves the two-level system: in-scope requests reach DeterminAgent, the rest reach the powerful model, and the powerful model's harness can delegate an in-scope step.

- **1.1 Input formalization.** A middleware parser turns structured intake into the typed request object, validated against the JSON Schema and an AST check. Malformed input is rejected with a typed reason code.
- **1.2 Tiered routing engine (level 2).** The router is a cascade, tried cheapest first:
  1. **Reflex:** exact or cached matches return immediately.
  2. **Lookup:** typed fields map directly to a domain.
  3. **Pattern rules:** regex and if-then rules handle partial structure.

  The tier order, thresholds and rules live in versioned configuration, not code. In the POC, input no tier matches ends Rejected with a reason code. The LLM fallback tier arrives in Phase 3. With Amendment 5 the fallback is the powerful-model route: a direct request DeterminAgent rejects goes there through the primary router (1.5), and a delegated one goes back to the harness (1.7).
- **1.3 Parameter-bound execution.** Strict, parameter-bound system prompts are written for each POC domain. A templating engine injects the typed payload, and each output is validated against its downstream contract.
- **1.4 Pipeline orchestrator.** It moves each request through validation, routing, SLM execution and output validation, synchronously, behind an orchestration interface. A durable workflow engine can replace it later without changing any node. With Amendment 4 it also runs clarification rounds: each round is a new request that carries every earlier answer and the id of the request it follows, so the server stays stateless. A request still asking after the round limit (3 by default, set per task) ends with `CLARIFICATION_LIMIT` and its open questions. Every round emits its own receipt, linked to the previous round's (2.3).

- **1.5 Primary router and scope registry runtime (Amendment 5, proposed).** Level 1 routing. A deterministic check of each request against the scope registry: a typed request for an admitted task goes to DeterminAgent, everything else goes to the powerful model. Free text goes to the powerful model in v1. Every decision records the registry version and the reason, and the registry can be swapped without a deploy.
- **1.6 Powerful-model route (Amendment 5, proposed).** One powerful model behind an adapter, using the 0.3 baseline adapter and the same contracts, cost cap and receipts. A single model keeps the comparison and the parity verdicts meaningful. Changing it means re-running the parity comparisons.
- **1.7 Delegation interface (Amendment 5, proposed).** Level 1 orchestration. DeterminAgent's admitted tasks are exposed to the powerful model's harness as tools (an MCP server or function tools), each with its v1 input contract as the tool schema and generated from the scope registry. The deterministic checkers are exposed too, for every domain, admitted or not. Harness rules can dispatch a step without the model asking. Delegated requests carry `origin`, `parent_request_id` and `delegation_depth` (0.13), are limited to depth 1, and are never escalated back up.

**Exit gate:** routing accuracy and task success on the golden set meet their Phase 0 targets, the routing path makes zero LLM calls, and p95 latency and cost per request are recorded. With Amendment 5: at least one task is admitted and served end to end; primary routing precision meets its target on a routing golden set that mixes in-scope, near-scope and out-of-scope requests; a delegated step from the powerful-model harness resolves on golden cases at the task's parity success rate; and the in-scope share, deterministic share and model calls per request have Phase 1 baselines.

## Phase 2: Trace substrate

Phase 2 makes every execution observable and verifiable, so that failures become structured learning data rather than log archaeology.

- **2.1 Trace interceptor.** Middleware wraps each node and captures the node id, hashes of its input and output, state mutations, latency, the routing tier and rule that fired, and the exit status. With Amendment 5 it also records the routing level and route, the scope registry version, whether the node called a model (and which, with tokens), and the powerful-model harness's tool calls.
- **2.2 Exit status taxonomy.** Every node ends in one of three statuses, each documented with examples:
  - **Resolved:** completed and passed output validation.
  - **Rejected:** refused by a validator or the router, with a reason code.
  - **Violated:** completed, but broke a contract or policy.
- **2.3 Execution receipts.** One receipt is emitted per node transition, mirroring the capsule's AST structure. Receipts go to an append-only store. Each receipt carries the hash of the previous one, so any tampering breaks the chain. With Amendment 5, a delegated request's receipts form a child chain linked to the harness step that called it, so one trace spans both levels.
- **2.4 Trace query API.** Traces can be retrieved by request, node, rule, status and time range. This API is the input to Phase 3.

**Exit gate:** every node transition emits a receipt, chain verification passes, and any request can be replayed programmatically from its receipts, including a powerful-model request with its delegated steps (Amendment 5).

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
- **3.4 Routing policy optimization.** The LLM fallback tier joins the routing cascade; with Amendment 5 it is the powerful-model route. Its decisions are mined offline, and the optimizer may:
  - promote a recurring fallback decision into a deterministic rule
  - demote an unreliable rule back to fallback
  - prune unused or conflicting rules
  - reorder tiers and tune thresholds

  Candidate policies are scored on accuracy, latency and cost, then frozen as a new routing-config version. Runtime routing stays deterministic.
- **3.5 Staged rollout.** Changes go out through shadow traffic, then canary, then full release, with automatic rollback on any metric breach.
- **3.6 Inference replacement (Amendment 5, proposed).** The loop gains a fourth layer, **inference**, for model calls that a deterministic process could do. It mines Resolved traces, from SLMs and the powerful model alike, for:
  - repeated inputs with stable outputs, which become reflex cache entries
  - outputs fully determined by typed fields, which become lookups or templates
  - recurring transformations, which become rules or generated, tested code (for JavaScript, code the 0.8 sandbox verifies)
  - checker-settled judgements, where the deterministic checker already decides the verdict and the model call adds nothing (as the B0 baseline showed for most of T2)

  A replacement is a candidate like any other. It must match the model's results on the golden set and in shadow traffic, then ships through the gate and canary. Replacements are scored on deterministic share and model calls per request.
- **3.7 Parity monitoring and demotion (Amendment 5, proposed).** A small sample of in-scope traffic (2 to 5%) also runs on the powerful model in shadow, and both outputs are scored by the deterministic checks, with a periodic sample labelled by the domain expert. If a task falls below parity, the scope registry demotes it automatically and its traffic goes to the powerful model until it is fixed and re-admitted. No LLM judges the comparison.
- **3.8 Scope expansion signals (Amendment 5, proposed).** Out-of-scope and delegated traffic is clustered by task shape and volume. The largest clusters that fit a narrow, checkable domain become candidates for Workstream D, ranked together with Workstream E's monetization score.

**Exit gate:** at least one full cycle has run end to end for each layer, the fallback rate is falling, and no regression has shipped. With Amendment 5: at least one inference replacement has shipped, the deterministic share has risen and model calls per request have fallen across two cycles, and a parity demotion has been exercised in a drill.

## Phase 4: Developer tooling

Phase 4 lets engineers see why a run failed, starting from its receipts, without reading logs. It can begin once Phase 2 receipts exist and run alongside Phase 3.

- **4.1 Trace replay.** A dry-run mode overlays trace data on the visual canvas, with timeline scrubbing to step forward and backward through state changes.
- **4.2 Nested traces.** Breadcrumb navigation through nested capsules. Users can step over a sub-routine on the main canvas, or step into it to inspect the child capsule on its own. With Amendment 5 this includes stepping from a powerful-model request into the DeterminAgent steps it delegated.
- **4.3 Semantic diff.** A side-panel diff compares actual output with the golden expected output, and one version with the next. Array-aware longest-common-subsequence diffing (Myers) isolates exact insertions, deletions and correct items.
- **4.4 Routing inspector.** Shows which tier and rule fired for a request, and why. With Amendment 5 it shows both levels: the primary router's decision with the scope registry entry behind it, then the task router's.

The UI stack follows the Phase 0 intake-UX findings.

**Exit gate:** a developer can trace a Violated receipt to its root cause inside the tooling, and time to diagnose is measured against the baseline.

## Workstream D: Domain onboarding (Amendment 5)

Workstream D puts further domains through the 0.11 method, one at a time, so that DeterminAgent's scope can grow beyond the POC domains. It runs alongside the phases once the kit exists. Domains are picked from Workstream E's ranking (E.3) and, from Phase 3, from the scope expansion signals (3.8). The candidates already analysed are requirements quality (EARS) and DMN.

- **D.1 Pick.** Choose the next domain from the combined ranking: traffic volume, how much a deterministic checker can settle, monetization score, and the expert time it needs. Joel approves each domain.
- **D.2 Onboard.** Steps 1 to 5 of 0.11.
- **D.3 Verdict.** Step 6. An admitted task joins the scope registry through the governance table below. A Candidate keeps its checker as a harness tool and is revisited when new candidate models appear.
- **D.4 Re-screen.** When a new family of small models is released, re-screen the Candidate and Not viable domains with their existing presets. This is cheap, because the golden set and the kit already exist.

**Exit criterion (per domain):** a parity verdict in the scope registry, the golden set and checker merged, and the domain's onboarding actuals recorded in loe-actuals.md.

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
| Scope registry: admit a task (Amendment 5) | No | Joel approves, with the parity evidence | Demote the task |
| Scope registry: demote a task (Amendment 5) | Yes, on a parity breach | Reported to Joel | Re-admit through the admit row |
| Inference replacement (Amendment 5) | Yes, after gate, shadow and canary | Human review for a new class of replacement | Revert to previous config version |
| Powerful model or harness delegation rules (Amendment 5) | No | Joel approves; changing the model re-runs the parity comparisons | Revert to previous version |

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
| The primary router sends out-of-scope work to DeterminAgent (Amendment 5) | Typed scope checks only in v1; route to the powerful model when unsure; a routing golden set with near-scope cases; precision gated at 99.5% |
| Too few domains reach parity, so DeterminAgent handles little traffic (Amendment 5) | Deterministic checkers serve the powerful-model route regardless of parity; inference replacement (3.6) cuts cost inside the powerful-model route too; re-screen when new small models appear (D.4) |
| Parity holds on the golden set but not on production traffic (Amendment 5) | Shadow comparison on sampled traffic and automatic demotion (3.7); golden set refreshed from traces |
| The powerful model's vendor changes price, terms or behaviour (Amendment 5) | One adapter interface; any model change re-runs the parity comparisons before it ships |
| Delegation loops or runaway cost in the harness (Amendment 5) | Depth limit of 1, no escalation of delegated requests, a cost cap per request |
| Shadow parity checks cost too much (Amendment 5) | A 2 to 5% sample, deterministic scoring, expert labels on a small sample only |
| Clarification rounds don't converge, or users tire of answering (Amendment 4) | A round limit with a typed reason code, no repeated questions, alternatives offered where helpful, and rounds to resolution measured in 0.6 and on the multi-round golden cases |

**Decisions**

| Decision | Resolution |
| --- | --- |
| POC domains | RuleSpeak business rules (generation and validation) and Gherkin user requirements |
| SLM sourcing | Off-the-shelf first; fine-tune a task only if it misses targets after prompt work. Readiness assessed in Phase 0 (0.5). With Amendment 5 (proposed), fine-tuning becomes a standard onboarding step once prompt work plateaus, and the aptitude screen ranks candidates rather than dropping them before tuning |
| Orchestration | Synchronous behind an interface; durable engine added later, off the critical path. With Amendment 5, two levels: the powerful-model harness delegates to DeterminAgent's orchestrator, never the reverse |
| Production scope (Amendment 5, proposed) | DeterminAgent serves only tasks admitted at parity; everything else goes to one powerful model |
| Powerful model (Amendment 5, open) | The 0.3 LLM baseline model; Claude Sonnet 5.5 is recommended in [slm-strategy.md](slm-strategy.md#llm-baseline). Needs an API key and a spending cap |
| Parity definition (Amendment 5, proposed) | Non-inferior to the powerful model at a 5-point margin on held-out, plus the absolute task target, violation rate and cost; Joel to adopt or amend |
| Intake UX and UI stack | Decided by the Phase 0 design sprint (0.6) |
| Metric targets and tolerances | Initial proposals in the metrics table; recalibrated in Phase 0 |
| Planning unit | Estimated and actual level of effort per workstream, in agent sessions; no calendar dates |

## Level of effort

The whole program is estimated at 218 to 360 agent sessions, with Phase 0 and Phase 3 carrying the most effort. One agent session is assumed to produce one reviewed, committed increment. Recalibrate the estimates once the first workstreams have actuals. The amendments carry their own estimates in the sections that follow this table.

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

### Scope, routing and inference replacement (Amendment 5)

Amendment 5 is estimated at 48 to 81 sessions across the phases, 7 to 11 to set up fine-tuning the first time, plus 16 to 33 sessions for each further domain in Workstream D. The per-domain figure comes from Phase 0 so far: about 25 sessions have gone into RuleSpeak, Gherkin and J2, and a new domain reuses the cores, contracts, runner, notebook and workbook tooling. It includes 4 to 8 sessions for the fine-tuning stage, from the 0.5 readiness estimate of 7 to 11 sessions to set up fine-tuning once; after the first domain, that set-up is reused.

| Workstream | Estimated LOE (agent sessions) | What it covers |
| --- | --- | --- |
| **Phase 0** | **8–15** | |
| 0.11 Domain onboarding method and kit | 4–8 | Method write-up, domain template, screen preset and workbook generators, per-step checklist |
| 0.12 Parity verdicts and scope registry v1 | 3–5 | Paired non-inferiority test in the gate, verdicts for T1, T2, T3 and J2, registry format read by both cores |
| 0.13 Routing and delegation contract fields | 1–2 | `origin`, `parent_request_id`, `delegation_depth`, `route`, `scope_registry_version`, `OUT_OF_SCOPE`, in both cores |
| **Phase 1** | **17–29** | |
| 1.5 Primary router and scope registry runtime | 6–10 | Scope check, decision records, routing golden set with near-scope cases |
| 1.6 Powerful-model route | 3–5 | Adapter, cost cap, receipts, same contracts |
| 1.7 Delegation interface | 6–10 | Tools generated from the registry, checker tools, harness dispatch rules, depth limit |
| 1.4 Two-level orchestration | 2–4 | Request context across levels, rejection back to the harness |
| **Phase 2** | **3–5** | Level, route and model-call fields in traces; child receipt chains for delegated steps |
| **Phase 3** | **18–29** | |
| 3.6 Inference replacement | 10–16 | Trace mining, replacement candidates, shadow equivalence check |
| 3.7 Parity monitoring and demotion | 5–8 | Shadow sampling, deterministic comparison, expert sample workbook, automatic demotion |
| 3.8 Scope expansion signals | 3–5 | Clustering of out-of-scope and delegated traffic, joint ranking with E.3 |
| **Phase 4** | **2–3** | Cross-level nested traces and the two-level routing inspector |
| 0.11 Fine-tuning stage, first run | 7–11 | Training pipeline on Joel's Kaggle or Colab GPU, adapter export, scoring as a screen candidate (the 0.5 estimate); first applied to T3 |
| **Workstream D, per domain** | **16–33** | Steps 1 to 6 of 0.11 for one domain, including 4 to 8 for fine-tuning; outside the phase totals |

It also needs Joel's time: labelling each new domain's golden set (about 300 cases; the J2 figure was 20 to 40 hours, or 11 to 22 with sampling), a small expert sample for parity monitoring each cycle, and approving each admission. The powerful-model baseline needs an API key and a spending cap, the decision already open under 0.3.

Not included: the later move to a durable workflow engine. Fine-tuning, excluded in v1.0, is now estimated in the Amendment 5 table.
