# Level of effort: actuals

The baseline estimates are in [program-of-work.md](program-of-work.md#level-of-effort). One agent session is one reviewed, committed increment. Record actuals here as workstreams close, then recalibrate the estimates.

| Workstream | Estimate | Actual so far | Notes |
| --- | --- | --- | --- |
| Repo scaffold | (not estimated) | 1 (shared with 0.1) | README, packaging, CI |
| 0.1 Domain specification | 6–10 | 2 | Draft specs and checkers, then RuleSpeak profile v0.2.0 after Joel's review. |
| JavaScript core | (not estimated) | 1 | Port alongside Python, shared fixtures, parity test |
| 0.2 Golden evaluation set | 16–24 | 3 | Design, sizing, pilot batch of 60, workbook tooling; pilot labels imported, drafting lessons, B0 re-run; batch 2 of 120 drafted. Labelling is expert time, not counted. |
| 0.7 Contracts | 4–10 | 1 | v1.0 release candidate: request, response, task I/O, handoff and governance schemas, validators in both cores. |
| 0.3 Baselines and targets | 6–10 | 1 | Harness, gate, oracle and checker baselines. Model baselines pending model access. |
| 0.4 SLM strategy | 8–14 | 3 | Shortlist, selection method, prompts v1, adapters (Ollama/OpenAI-style, Claude) and the runner with checker-driven retries; screens 1 to 5 scored on expert labels, screen 6 (first batch 2 run) scored on draft labels with proposed rubric answers, with runner fixes (Gherkin from parts, per-scenario coverage, id clean-up, kept replies), prompts T1 1.4.0 (ambiguity checklist) and T3 1.2.0, a model warm-up in the notebook, and a runner guard on the binding item. |
| 0.7 Contracts, JS (Amendment 1) | 3–4 (tranche 1 share) | 1 | J1–J3 inputs and outputs, sandbox report, handoff `js_module`, two reason codes; examples in both cores. |
| 0.5 Fine-tuning readiness | 4–6 | 1 | Draft verdict for data, compute, skills and serving; 7–11 sessions to close the gaps if fine-tuning is needed. |
| 0.6 Intake UX design sprint | 10–20 | 1 | Steps 1–3: user map, three concepts, typed-form and template-editor mock-ups, test plan and decision rule. Testing pending. |
| 0.1 Domain specification, JS (Amendment 1) | 4–6 (tranche 1 share) | 1 (shared with 0.8) | JS profile v0.1.0 as YAML: ESLint rule set, defect taxonomy, export rule, checker and fixtures, in `js/` only. |
| 0.8 Execution sandbox | 6–12 | 1 (shared with 0.1) | Child process with permission model, network namespace, heap limit; vm context with fixed clock, seeded random and host-global traps; escape suite; Python bridge. |
| 0.2 Golden set, J2 (Amendment 1) | 7–12 (tranche 1 share) | 1 (shared with 0.3/0.4 J2) | J2 design, 20-case pilot with reference solutions and hidden tests, mutation verifier, workbook sheet. Labelling is expert time, not counted. |
| 0.3/0.4 J2 hooks (Amendment 1) | 4–8 (tranche 1 share) | (shared with 0.2 J2) | J2 scoring, `js_test_pass_rate` and `sandbox_violation_rate` in the gate, runner with sandbox feedback on visible examples, prompt v1. Model runs pending model access. |
| 0.2 Golden set, J2 pilot review | (within 0.2 J2) | 1 | Imported the pilot labels: 8 agreed, 5 corrected, 7 ask cases split into clarified variants; structural mutants; source check for adversarial cases; re-check workbook. |
| 0.2 Golden set, J2 pilot re-check | (within 0.2 J2) | 1 | Ported the expert's in-sheet edits to 7 cases, closed 2 test gaps the verifier found, comment-blind source check with P020 evidence, verifier on the Node 20 and 22 CI matrix. |
| 0.2 Golden set, J2-P020 final check | (within 0.2 J2) | 1 | ASCII vowel rule and dotted-I regression test; grader policy controls as a fixture, a runner script and recorded evidence. |
| E.1–E.3 Service economics (Amendment 2) | 6–10 | 1 | Workstream proposal; Gherkin analysis with a freemium developer API base case; template, calculator and tests; ranked domain list with first targets. |
| E.5 RuleSpeak economics (Amendment 2) | 2–4 | 1 | Validation alone and the rules-and-tests bundle, with the rules-first pipeline (PR 38) as the product; report text follows each config's unit. Measurements fold in when the three open inputs arrive. |
| E.5 Requirements quality economics (Amendment 2) | 2–4 | 1 | EARS and INCOSE-style checking, self-hosted licence base case, market scan of quote-only incumbents, build estimate. |
| E.5 DMN and Rego economics (Amendment 2) | 3–5 | 1 | Both domains in one pass; DMN folded into the rules plan, Rego not built; irregular unit plurals in the calculator. |
| 0.9 Rules-first pipeline (Amendment 3) | 11–18 | 1 | Workstream proposal; experiment R1/R2 design with structure and information arms, blind rules and labelling, decision rule; compounding-error and product analysis. |
| 0.4 SLM strategy, J2 screen set-up (Amendment 1) | 2–4 (tranche 1 share) | 1 | J2 preset in the screen notebook (Node 22 install, J2 metrics, sandbox info in the zip), code-model shortlist, dry run with a stub model. Run pending on Colab. |
| 0.4 SLM strategy, screen automation | (not estimated) | 1 | Notebook steps moved into `determinagent.eval.screen` (run with case-level resume, deterministic zip scoring with paired McNemar for R1 arms); Colab CLI driver and remote script, T4 default. |
| Handoff docs | (not estimated) | 1 | `docs/HANDOFF.md` (state, queue, decisions, locations), `CLAUDE.md` and `AGENTS.md` working rules, README status refresh. |
| Phase 0 Windows verification | (not estimated) | 1 | Preserve frozen R1 bytes on checkout and close the test archive before a resume replaces it. Update cross-spawn to 7.1.2 within the existing range. |
| 0.10 Clarification rounds (proposed Amendment 4) | 7–12 | 1 | Optional contract fields, reason code, shared examples, request builder parity and two-round intake script. |
| 0.4 RuleSpeak screen 11 | (not estimated) | 1 | Versioned T2 examples and T1 timing, scope and subject proposals. Dev presets, resume checks, dry runs and provisional readiness update. |
| 0.9 R1 pilot review | 11–18 | 1 | Verified the 70-row agent return, isolated its labels, rescored R1 and earlier archives, checked sensitivity and matched outstanding packet IDs. |
| 0.9 Combined R1 and batch 2 | 11–18 | 1 | Reconciled 347 more agent rows, rescored R1 and screens 6–9, and checked sensitivity to disputed judgments. |
| Feasibility planning and packet 05 | (not estimated) | 1 | Verified 35 additional reviews and recorded the scheduled comparison, demo and investment decision. |
| Feasibility subagent simulation | (not estimated) | 1 | File exchange, replay checks and fresh direct J2 and escalated T2 smoke runs. Provider spend and latency remain unknown. |
| Cloud handoff and J2 recovery | (not estimated) | 1 | Record GPU authority, recover the private run after missing zstd, and prepare cloud startup and verification. |
| Phase 0 direct pilots and reserve | (not estimated) | 1 | Verified 18 private edges and nine controls, ran 47 independent worker calls and reconciled both pilot scores. |
| Phase 0 paired comparison | (not estimated) | 1 | Added three arms, frozen visible decisions, offline replay, case ledger, paired scores and nine modeled scenarios. Live comparison pending. |
| Phase 0 J2 archive verification | (not estimated) | 1 | Added a pre-scoring check for the transfer revision, settings, models and all 162 record identities. Tested with fixtures only. |
| Phase 0 local demo | (not estimated) | 1 | Added typed intake, JS routing, two-round clarification, bounded repair, delegation and RuleSpeak review export. Replayed 51 decisions and exercised fresh workers separately from the benchmark. |
| Phase 0 evidence recovery | (not estimated) | 1 | Searched for the original reserve, recorded its unavailability, proposed a blinded replacement and tested archive integrity and restoration. |
| Owner review and label adjudication | (not estimated) | 1 | Reviewed six golden conflicts and 50 synthetic rows with agent provenance; recorded six wording fixes, PR dependencies and the completed J2 job with blocked download. |
| J2 archive recovery after access update | (not estimated) | 1 | Verified authentication, downloaded the completed private archive and checked all six model runs and 162 records. Recorded digest; private backup and scoring remain pending. |
| J2 private Drive recovery and scoring | (not estimated) | 1 | Verified owner-only permissions, uploaded raw and scored checkpoints, independently restored both and reproduced the screen results. Best result 6/27; no promotion. |
| J2 failure investigation and local repairs | (not estimated) | 1 | Diagnosed saved outputs; explicit non-thinking native requests, truncation-aware retries, mixed-output guard, versioned prompt and resume isolation. No live rerun or quality-gain claim. |
| J2 unattended validation setup | (not estimated) | 1 | Activated a bounded goal, delegated execution preparation and independent review, saved six-hour follow-ups and froze smoke gates/runtime budget. Live results remain pending. |
| J2 unattended smoke review and closure | (not estimated) | 1 | Retrieved and independently restored all private evidence; scored two cases per model and reviewed question relevance. Four protocol passes, neither model advances; full run and retry stopped. |
| J2 offline clarification handling | (not estimated) | 1 | Repaired omitted answer history; versioned a grounded decision protocol and shared JS checker, preserved legacy schemas, validated regression/parity/packaging and independent review. No GPU or model-quality claim. |
| J2 clarification-fix GPU setup | (not estimated) | 1 | Froze PR70 smoke protocol, independently reviewed capture and verifier, restored the private source package, submitted private smoke3 version1 once and verified provider source/settings, and scheduled bounded follow-ups. Live model results pending. |
| J2 clarification-fix smoke review | (not estimated) | 1 | Retrieved and privately restored all outputs; corrected a replay-host Node-version comparison without changing model gates; independently reviewed five attempts and separate relevance. Neither model advances; full run and retries stopped. |
| J2 explicit intake offline workflow | (not estimated) | 1 | Added shared JS declared-choice gate, Python demo integration and typed follow-ups; validated real runner/sandbox paths with scripted replies, full regressions and independent review. No GPU or benchmark change. |
| J2 fully specified smoke setup | (not estimated) | 1 | Froze the tested intake revision, separate engineering/control requests and conditional implementation-only expansion; independently reviewed/restored source and verifier, submitted private version1 once, verified provider source/settings, and scheduled bounded follow-ups. Live results pending. |
| J2 fully specified smoke review | (not estimated) | 1 | Retrieved all outputs and privately restored exact bytes before unchanged scoring; independent review reconciled eight attempts and separate engineering/control outcomes. Neither model advances; expansion and retries stopped. |
| J2 generation policy and repair offline | (not estimated) | 1 | Added explicit caller implementation mode, request-bound citation paths, visible repair evidence and immutable attempt identity; validated full scripted workflow, exact private response replays, full regressions and independent review. No GPU or benchmark change. |
