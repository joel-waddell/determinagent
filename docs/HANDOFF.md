# Handoff: where the program stands and what to do next

Phase 0 branches based on main 0951d08. Merge #52, #53, #54, #55 and the combined analysis in order. PR 50 remains a separate draft-label PR.

Read this first if you are picking up the work. It says what is done, what is waiting and on whom, which decisions are open, and where everything lives. Update it at the end of any session that changes the state below, in the same PR as the change.

The plan itself is [program-of-work.md](program-of-work.md). Effort actuals are in [loe-actuals.md](loe-actuals.md). Working rules for agents are in [CLAUDE.md](../CLAUDE.md).

## Active plan

Start with the [feasibility plan](feasibility-30-days.md). Use the historical program below for context. Resolve any overlap with draft PR #57 before merging. Keep the time limit and evidence requirements intact.

## The current trajectory in one paragraph

The program is in **Phase 0 (Foundations)**. Phases 1 to 4 have not started. The infrastructure for Phase 0 is built: both conformance cores, the golden set format and tooling, the v1.0 contract release candidate, the eval harness and gate, the screen runner, the J2 sandbox, and the economics calculator. Model screening has picked candidates (T1 on Qwen3 14B, T2 and T3 on Qwen3 8B), but measured with Joel's rubric labels no task reaches the 85% target, and Gherkin (T3) has stalled at about 60% after prompt work. [Combined R1](rules-first-pipeline.md#combined-r1-results-from-the-labelling-agent) is complete for the agent series. C passed 25/60 versus B at 32/60. The decision is Not supported. Stop before R2.

## External inputs and decisions

Joel delegated the workbook assessments to the Labelling Agent. Preserve that provenance. Stage returns outside `golden/v1/rubric` and pass the agent label set explicitly to the scorer for provisional analyses. The default human benchmark remains unchanged. All 452 agent assessments are complete across five packets. Packet 05 covered 35 additional screen 6 outputs. The [screen results](slm-strategy.md#agent-review-of-screens-6-through-10) use isolated agent labels under `screen-results/Labelling-Agent/Returns/` (ignored by Git). No human labels were replaced.

The 120 golden reviews changed four T2 form verdicts. Preserve both reference versions and the original R1 check IDs. If promoting any agent decisions, resolve the stated convention and reference concerns first. PR 50 contains the original R1 proposals only.

| # | Item | File | Next action |
| --- | --- | --- | --- |
| J5 | **Run J2 screen 1** (JavaScript generation, six code models, 27 pilot cases). Set up in PR 41, never run. | Notebook `SCREEN = "screen-j2-1"` | Scored deterministically with `python -m determinagent.eval.screen score <zip>`; no labelling. Write it up under "J2 screen 1" in [slm-strategy.md](slm-strategy.md). |
| J6 | **0.6 intake user tests** (step 4 of the sprint, needs real users) | [intake-ux.md](intake-ux.md#4-test-plan-needs-joel) | Picks the intake pattern, which unblocks the 0.7 contract freeze. |

How Joel runs a model screen: Kaggle, **Save Version → Save & Run All (Commit)** on a GPU T4 x2 with Internet on, then download `determinagent-<screen>.zip` from the version's Output tab and upload it to the project. See [colab-runs.md](colab-runs.md#kaggle-unattended-through-save--run-all) and `notebooks/kaggle-run-handoff.md` in the shared folder. The notebook clones `main`, so anything a run depends on must be merged first, and Joel must re-import the notebook on Kaggle when its cells change. The cloud agent environment cannot download model weights or reach Kaggle, and Colab refused GPUs on Joel's account when driven through the Colab connector (2026-12-01), so screens are run by Joel.

## Next agent steps, in order

The [30-day feasibility plan](feasibility-30-days.md) controls near-term work. Update the [scorecard](feasibility-scorecard.md) at each milestone. The decision date is January 16, 2027. Routine labelling is closed. No R2, additional Gherkin tuning, domain expansion or fine-tuning during this trial.

1. Check the run manifest, GPU authority, strong-model credentials and cap. Run J2 first. If access is missing, proceed with local integration and simulation while preserving the live comparison as a dependency.
2. Deliver the local J2 and RuleSpeak demo by December 31. Keep the candidate allowlist experimental. The final intake choice and contract freeze remain open.
3. Verify three improvements, freeze the candidate and run the paired comparison. The 30-day investment decision is separate from the original phase gates.

## Open decisions for Joel

None of these blocks the next agent steps above. Ask once, with a recommendation, when the work reaches them.

| Decision | Context | Where |
| --- | --- | --- |
| Adopt Amendments 2, 3 and 4 (all marked *proposed*) | R1 did not support Amendment 3 for T3 quality | [program-of-work.md](program-of-work.md) |
| How to close the Gherkin gap: larger hosted model for T3 only, narrower scope or a lower bar with human review, or close Phase 0 with T3 flagged | 8B and 14B tie at 60% after screens 7 to 9; R1 did not close the gap | [slm-strategy.md](slm-strategy.md), README status |
| LLM baseline (0.3): an Anthropic API key as an environment secret, and a spending cap | Claude Sonnet 5.5 recommended, under $3 for the pilot, $15 to $30 for 900 cases | [slm-strategy.md](slm-strategy.md#llm-baseline) |
| Where production SLM serving runs | Needed for the final 0.5 verdict | [finetune-readiness.md](finetune-readiness.md) |
| Build requirements quality (EARS) as a domain (10 to 16 sessions) | Offered 2026-11-30, unanswered | [economics/requirements-quality.md](economics/requirements-quality.md) |
| Add DMN as the last step of the rules-and-tests plan (6 to 10 sessions) | Offered 2026-11-30, unanswered | [economics/dmn-rego.md](economics/dmn-rego.md) |
| The quality bar for charging for Gherkin (85% rubric and ≥ 10 points over Haiku 5.5 DIY, on held-out) | Proposed, not adopted | [economics/gherkin.md](economics/gherkin.md) |
| Screen Qwen3 30B-A3B on Cloudflare Workers AI (the free host's model) | Needs Joel's Cloudflare token | [economics/gherkin.md](economics/gherkin.md) |
| spaCy follow-up: a plural table in the RuleSpeak profile (both cores), or a one-session test of spaCy prefilling the intake form | spaCy stays out of the runtime because it is Python-only and the cores must agree; offline use is fine | Thread "Evaluate spaCy tradeoffs"; scripts in the shared folder `spacy-eval/` |
| Kaggle CLI automation (agent pushes kernels and fetches output) | Local Kaggle CLI read access verified on 2026-12-17. Joel still decides whether to delegate private GPU submissions. | [colab-runs.md](colab-runs.md) |

## Model screening results so far

Full write-ups are in [slm-strategy.md](slm-strategy.md). The short version, on Joel's labels unless marked:

| Task | Current choice | Best measured | Notes |
| --- | --- | --- | --- |
| T1 RuleSpeak generation | Qwen3 14B, prompt 1.4.0 (ambiguity checklist) | 85% deterministic on the pilot (screen 5); 70% with the rubric | Misses are scope, timing and completeness; subject errors about 9% |
| T2 RuleSpeak validation | Qwen3 8B | 90% on the pilot; 75% on batch 2 (agent labels) | Screen 6 needs review of the system-wording convention |
| T3 Gherkin | Qwen3 8B, prompt 1.5.0 with expectation rules (arm B) | 60% human rubric (36 of 60), screen 9; 14B ties | Prompt work has plateaued; R1 agent review did not support the rules-first input |
| J2 JavaScript generation | none yet | not run | J5 above |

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
