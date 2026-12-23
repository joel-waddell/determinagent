# Handoff: where the program stands and what to do next

**Cloud sessions start with [the transfer runbook](cloud-handoff.md).** Use `codex/cloud-handoff` until the stack lands. Check the existing private Kaggle run before launching any work.

Read this first if you are picking up the work. It says what is done, what is waiting and on whom, which decisions are open, and where everything lives. Update it at the end of any session that changes the state below, in the same PR as the change.

The plan itself is [program-of-work.md](program-of-work.md). Effort actuals are in [loe-actuals.md](loe-actuals.md). Working rules for agents are in [CLAUDE.md](../CLAUDE.md).

## J2 generation and repair, offline December 23

[Offline generation workflow](j2-offline-generation.md): explicit caller implementation policy survives intake, generation, repair and escalation. Prompt 1.3 binds citations to present fields and repair feedback includes failing visible arguments and expected results. Legacy 1.2 remains archived. Full regressions and independent review passed; an owner-only 150-file checkpoint was independently restored and replayed. Private recorded-response replays retain failures, while separately scripted corrections pass the full workflow. No live model-quality improvement is claimed. No GPU run or new schedule; any later experiment needs a fresh pinned plan and 1.3-aware verifier. No new owner input is needed.

## Fully specified J2 smoke, December 23–24

[Smoke 4 complete](j2-smoke4-results.md): neither model advances. Qwen3 passed both answered engineering probes (2/2) but failed the implementation control (0/1) after ineffective repair. Coder passed one probe (1/2), repeated an invalid decision citation on the other, and asked unnecessarily on the control (0/1). All eight native attempts completed normally. Private raw evidence was independently restored before unchanged scoring and independent review. Stop expansion and retries; revise generation/repair offline. Retain the conservative 90-minute allocation. No new owner input is needed.

## Explicit J2 intake, December 23

[Offline workflow validated](j2-explicit-intake.md): caller-declared required choices now pause the demo before inference, exact selections enter typed answer history, and the CLI retains the intake plan across follow-ups. The real runner and sandbox are exercised with scripted engineering replies, including repeated questions and ineffective repairs. Full regressions and independent review passed. Public contracts, prompts and benchmarks are unchanged. This does not infer arbitrary prose ambiguity or establish live model quality. No GPU job or new schedule; a later implementation-only smoke needs its own bounded plan. No new owner input is needed.

## Clarification-fix GPU goal, December 21–23

[Smoke 3 complete](j2-smoke3-results.md): neither model qualifies. Qwen3 failed P001 after repeating the same response on repair and implemented P002 without clarifying; Coder asked unnecessary questions on both cases. Deterministic scores are 0/2 and 1/2 respectively, with neither passing question relevance. All five native attempts completed normally. Private raw evidence was independently restored before review. A verifier-only Node-version comparison correction preserves all substantive checks. Stop expansion and further retries; retain the caller-history fix and revise the clarification approach offline. The conservative 90-minute allocation is retained; no full run or retry. No new owner input is needed.

## Offline J2 clarification fix, December 21

[Offline increment validated](j2-clarification-offline.md): J2 now retains supplied clarification answers and requires a bounded decision record in prompt 1.2. The shared JS checker and Python bridge reject ungrounded or inconsistent evidence and exact repeats of answered questions before execution. Historical prompt/schema pairs remain available. Full regressions and independent review passed; semantic correctness and small-model improvement remain unmeasured. The offline increment used no GPU. The authorized [smoke 3 cycle](j2-smoke3-plan.md) now measures live behavior.

## Unattended J2 goal, December 21–23

[Bounded validation complete](j2-smoke2-results.md): all four native smoke attempts completed normally, but neither model qualifies for the full dev run. Qwen3 passed P001 and failed to ask on P002; Coder asked unnecessarily on P001 and asked an irrelevant question on P002. Raw evidence was privately backed up and independently restored before scoring. No full run or retry. Recommendation: retain transport fixes, revise clarification decisions offline and stop further screening in this cycle. No new owner input is required.

## J2 failure investigation, December 21

[Investigation and local fixes](j2-failure-investigation.md): 91 Coder cases exhaust the token budget with unterminated JSON; Qwen3 has empty-answer and clarification failures as well as real semantic errors. Native non-thinking J2 requests, truncation-aware retries, exclusive code/question validation and prompt 1.1.0 are prepared. No live quality gain claimed. The subsequent [two-case smoke](j2-smoke2-results.md) verified transport on four calls but failed the behavioral advancement gate.

## Owner review, December 21

[Owner review and priorities](owner-review-2026-12-21.md): six golden conflicts assessed and the 50-row PR #60 synthetic spot-check completed, with explicit agent provenance and six proposed wording fixes. Human labels remain unchanged. Kaggle J2 reports COMPLETE. After the environment update, download and archive validation succeeded: six models, 27 cases each. [Private backup and scoring are complete](j2-screen1-results.md): best Qwen3 8B 6/27; none meets 23/27. No duplicate job was submitted.

## Cloud progress, December 19

The [direct pilot report](phase0-reference.md) is on #62 after #61. **Reserve v1 is unavailable** in this workspace. The original pin remains unchanged. Do not regenerate it. The [recovery record](private-evidence.md) includes the proposed independent v2 protocol and required private backup checks. Without a verified challenge, report pilot results only.

The [three-way comparison](comparison.md) on #63, [archive check](cloud-handoff.md) on #64 and [terminal demo](trial-demo.md) on #65 passed offline checks. On `codex/private-evidence` after #65, the authenticated Kaggle CLI confirmed the existing J2 job was running on December 19 at 09:06 UTC. No duplicate submission or Colab fallback. Recheck status before acting. Recover the archive once complete, validate it and secure a private backup before scoring. Keep the December 31 demo and January 16 decision dates.

Private backup status on December 19 — local restore verified for the demo and smoke receipts (99 files). Independent storage pending. The GitHub integration could not provision a separate private repository. The signed Kaggle upload host was blocked. No private evidence went to the public repository. Resolve storage before creating new indispensable evidence.

## Active plan

Start with the [feasibility plan](feasibility-30-days.md). Use the historical program below for context. Resolve any overlap with draft PR #57 before merging. Keep the time limit and evidence requirements intact.

## The current trajectory in one paragraph

The program is in **Phase 0 (Foundations)**. Phases 1 to 4 have not started. The infrastructure for Phase 0 is built: both conformance cores, the golden set format and tooling, the v1.0 contract release candidate, the eval harness and gate, the screen runner, the J2 sandbox, and the economics calculator. Model screening has picked candidates (T1 on Qwen3 14B, T2 and T3 on Qwen3 8B), but measured with Joel's rubric labels no task reaches the 85% target, and Gherkin (T3) has stalled at about 60% after prompt work. [Combined R1](rules-first-pipeline.md#combined-r1-results-from-the-labelling-agent) is complete for the agent series. C passed 25/60 versus B at 32/60. The decision is Not supported. Stop before R2.

## External inputs and decisions

Joel delegated the workbook assessments to the Labelling Agent. Preserve that provenance. Stage returns outside `golden/v1/rubric` and pass the agent label set explicitly to the scorer for provisional analyses. The default human benchmark remains unchanged. All 452 agent assessments are complete across five packets. Packet 05 covered 35 additional screen 6 outputs. The [screen results](slm-strategy.md#agent-review-of-screens-6-through-10) use isolated agent labels under `screen-results/Labelling-Agent/Returns/` (ignored by Git). No human labels were replaced.

The 120 golden reviews changed four T2 form verdicts. Preserve both reference versions and the original R1 check IDs. If promoting any agent decisions, resolve the stated convention and reference concerns first. PR 50 contains the original R1 proposals only.

| # | Item | File | Next action |
| --- | --- | --- | --- |
| J5 | **Recover J2 screen 1**, six code models and 27 pilot cases. | [Archive recovered, privately backed up, restored and scored](j2-screen1-results.md) | Investigate malformed-output and clarification failures on dev before any bounded retry; no candidate promoted per [cloud handoff](cloud-handoff.md). No labelling needed. |
| J6 | **0.6 intake user tests** (step 4 of the sprint, needs real users) | [intake-ux.md](intake-ux.md#4-test-plan-needs-joel) | Picks the intake pattern, which unblocks the 0.7 contract freeze. |

Joel authorized autonomous monitoring, private free GPU runs, retrieval and retries. Prefer Kaggle. Use Colab only if Kaggle capacity is insufficient and Colab is reasonably available. No paid compute, public notebooks, credential exposure or removal of existing user assets. Access must be verified in each environment.

## Next agent steps, in order

The [30-day feasibility plan](feasibility-30-days.md) controls near-term work. Update the [scorecard](feasibility-scorecard.md) at each milestone. The decision date is January 16, 2027. Routine labelling is closed. No R2, additional Gherkin tuning, domain expansion or fine-tuning during this trial.

1. Check the run manifest, GPU authority and [Codex delegation protocol](subagent-runs.md). No strong-model API access is required. Check J2 version 2 first. Do not duplicate it. If access is missing, proceed with local integration and simulation while preserving the measured small-model comparison as a dependency.
2. Deliver the local J2 and RuleSpeak demo by December 31. Keep the candidate allowlist experimental. The final intake choice and contract freeze remain open.
3. Verify three improvements, freeze the candidate and run the paired comparison. The 30-day investment decision is separate from the original phase gates.

## Open decisions for Joel

None of these blocks the next agent steps above. Ask once, with a recommendation, when the work reaches them.

| Decision | Context | Where |
| --- | --- | --- |
| Adopt Amendments 2, 3 and 4 (all marked *proposed*) | R1 did not support Amendment 3 for T3 quality | [program-of-work.md](program-of-work.md) |
| How to close the Gherkin gap: larger hosted model for T3 only, narrower scope or a lower bar with human review, or close Phase 0 with T3 flagged | 8B and 14B tie at 60% after screens 7 to 9; R1 did not close the gap | [slm-strategy.md](slm-strategy.md), README status |
| Strong reference (0.3) | Codex delegates fresh simulation calls. No API key or budget needed. | [Proxy protocol](subagent-runs.md) |
| Where production SLM serving runs | Needed for the final 0.5 verdict | [finetune-readiness.md](finetune-readiness.md) |
| Build requirements quality (EARS) as a domain (10 to 16 sessions) | Offered 2026-11-30, unanswered | [economics/requirements-quality.md](economics/requirements-quality.md) |
| Add DMN as the last step of the rules-and-tests plan (6 to 10 sessions) | Offered 2026-11-30, unanswered | [economics/dmn-rego.md](economics/dmn-rego.md) |
| The quality bar for charging for Gherkin (85% rubric and ≥ 10 points over Haiku 5.5 DIY, on held-out) | Proposed, not adopted | [economics/gherkin.md](economics/gherkin.md) |
| Screen Qwen3 30B-A3B on Cloudflare Workers AI (the free host's model) | Needs Joel's Cloudflare token | [economics/gherkin.md](economics/gherkin.md) |
| spaCy follow-up: a plural table in the RuleSpeak profile (both cores), or a one-session test of spaCy prefilling the intake form | spaCy stays out of the runtime because it is Python-only and the cores must agree; offline use is fine | Thread "Evaluate spaCy tradeoffs"; scripts in the shared folder `spacy-eval/` |
| Kaggle CLI | Authorized. Local access verified. Check private access again in Cloud. | [Transfer runbook](cloud-handoff.md) |

## Model screening results so far

Full write-ups are in [slm-strategy.md](slm-strategy.md). The short version, on Joel's labels unless marked:

| Task | Current choice | Best measured | Notes |
| --- | --- | --- | --- |
| T1 RuleSpeak generation | Qwen3 14B, prompt 1.4.0 (ambiguity checklist) | 85% deterministic on the pilot (screen 5); 70% with the rubric | Misses are scope, timing and completeness; subject errors about 9% |
| T2 RuleSpeak validation | Qwen3 8B | 90% on the pilot; 75% on batch 2 (agent labels) | Screen 6 needs review of the system-wording convention |
| T3 Gherkin | Qwen3 8B, prompt 1.5.0 with expectation rules (arm B) | 60% human rubric (36 of 60), screen 9; 14B ties | Prompt work has plateaued; R1 agent review did not support the rules-first input |
| J2 JavaScript generation | none promoted | Qwen3 8B best at 6/27 (22.2%) | [Recovered screen 1](j2-screen1-results.md); no candidate meets 23/27 |

Screen 10 (the expectation rules, prompt 1.5.0) was never run on its own. R1's arm B is the same configuration in the same session, so R1 arm B supplies the provisional screen 10 result (32/60, agent labels).

## R1 archive verified

On 2026-12-17 the local Kaggle CLI retrieved `determinagent-r1.zip` from the December 2 notebook. SHA-256 is `2247a439d31cfd94fcb64648c6412e4a48c33f22b77dce735b42d9ecc9c49e16`. The manifest says complete. All four arms cover the same 60 distinct case IDs. Scoring reproduced A 97%, B 97%, C 95%, D 95% on deterministic checks. Both blind returns were scored separately from the human benchmark. Keep the archive outside version control.

## Local verification on Windows

Use Python 3.13 in a virtual environment with UTF-8 mode enabled and Node 22. Set `DETERMINAGENT_PYTHON=python` with the environment active so parity runs. Git must check out the frozen rules with LF endings. If an older checkout fails the digest check, compare the bytes with the tracked file before restoring it. Never regenerate the digest to accommodate line endings.

## Where things live

| What | Where |
| --- | --- |
| Plan, amendments, exit gates | [docs/program-of-work.md](program-of-work.md) (repo copy of Joel's Baseline v1.0, plus amendments) |
| Golden cases | `golden/v1/pilot.yaml` (60, labelled), `batch2.yaml` (120, draft), `j2-pilot.yaml` (27, labelled) |
| Rubric labels per screen | `golden/v1/rubric/` |
| R1 rules layer (frozen, sha256-checked) | `golden/v1/rules-first/` |
| Labelling workbooks, completed and blank | Project shared folder `golden-set/` (not in the repo) |
| Screen zips | Project shared folder `golden-set/screen-results/` (`determinagent-screen*.zip`, `determinagent-r1.zip`) |
| Run handoffs for Joel | Project shared folder `notebooks/` |
| spaCy evaluation scripts | Project shared folder `spacy-eval/` |
| JavaScript workstream effort estimate | Artifact "JavaScript Workstream — LOE Estimate" in the project |
| Joel's RuleSpeak review ruleset (`RuleSpeak-Agent.md`) | Uploaded to the project; deliberately **not** in the repo. The RS IDs it defines are cited in `docs/domain/rulespeak.md` |

The repository is the source of truth for code, specs, golden cases and results. The shared folder holds the spreadsheets and zips that move between Joel and the agents.

## Merged PR history, for orientation

PRs 1 to 49 and 51 (handoff) are merged. Milestones: 1 scaffold and both cores; 2 RuleSpeak profile v0.2.0 after Joel's review; 3 to 6 golden set, contracts, eval harness, model runner; 7 and 11 JavaScript contracts, profile and sandbox; 12 and 13 pilot labels and batch 2; 16 to 21 screens 2 to 5; 22 to 24 J2 pilot labels; 25 to 36 rubric checks and screens 6 to 9, expectation rules; 37, 39, 40, 43 Workstream E economics; 38, 42, 44, 45 rules-first pipeline and Amendment 4; 41 J2 screen set-up; 46 to 49 screen automation (Colab CLI, blind workbooks, 600 s timeout, Kaggle unattended). PR 50 (R1 rubric drafts) is open.
