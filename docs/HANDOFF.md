# Handoff: where the program stands and what to do next

Updated 2026-12-17 on the Phase 0 branches based on main 0951d08. PR 50 remains open. Merge the Windows fixes (#52), clarification contracts (#53), then the RuleSpeak screen changes (#54) and the pilot analysis in order.

Read this first if you are picking up the work. It says what is done, what is waiting and on whom, which decisions are open, and where everything lives. Update it at the end of any session that changes the state below, in the same PR as the change.

The plan itself is [program-of-work.md](program-of-work.md). Effort actuals are in [loe-actuals.md](loe-actuals.md). Working rules for agents are in [CLAUDE.md](../CLAUDE.md).

## The current trajectory in one paragraph

The program is in **Phase 0 (Foundations)**. Phases 1 to 4 have not started. The infrastructure for Phase 0 is built: both conformance cores, the golden set format and tooling, the v1.0 contract release candidate, the eval harness and gate, the screen runner, the J2 sandbox, and the economics calculator. Model screening has picked candidates (T1 on Qwen3 14B, T2 and T3 on Qwen3 8B), but measured with Joel's rubric labels no task reaches the 85% target, and Gherkin (T3) has stalled at about 60% after prompt work. The live thread of work is **experiment R1** (Amendment 3, the rules-first pipeline): does feeding validated RuleSpeak rules into T3 lift Gherkin quality? The R1 run is done and the four arms tie on the deterministic checks (A 97%, B 97%, C 95%, D 95%), so the answer depends on rubric review. The [provisional agent pilot](rules-first-pipeline.md#r1-pilot-with-labelling-agent-judgments) is complete. Batch 2 remains open.

## External inputs and decisions

Joel delegated the workbook assessments to the Labelling Agent. Preserve that provenance. Stage returns outside `golden/v1/rubric` and pass the agent label set explicitly to the scorer for provisional analyses. The default human benchmark remains unchanged. The first return matched 70 of 70 pilot output IDs with no unresolved rows. All 142 batch 2 IDs match the R1 archive. All 85 screen 6 IDs match the recovered batch 2 run. The local analysis is under `screen-results/Labelling-Agent/Returns/01-R1-Pilot/` (ignored by Git).

Only human review supplies human benchmark labels. The import commands below default to domain expert attribution. For agent returns use a separate copy and explicitly supply the labeller to the Python import function.

| # | Item | File (project shared folder, `golden-set/`) | What happens when it comes back |
| --- | --- | --- | --- |
| J1 | **R1 blind rubric labels**, 70 pilot agent reviews complete, 142 batch 2 reviews pending | `r1-pilot-blind-labelling.xlsx`, `r1-batch2-blind-labelling.xlsx` | See "Next agent steps", step 1. This is the critical path. |
| J2 | **Merge PR 50** (R1 rubric drafts: `golden/v1/rubric/pilot-r1.yaml`, `batch2-r1.yaml`) | | The import in step 1 writes into these files, so do the import on PR 50's branch `claude/project-thread-wcvrbo` if it has not merged, or on a new branch from `main` if it has. |
| J3 | **Golden set batch 2 labels**, 120 cases (40 per task), all still `status: draft` | `golden-set-v1-batch2-labelling.xlsx` | Import with `tools/golden/workbook.py`, then re-score screens 6 to 9 and R1 on batch 2. Every batch 2 number in [slm-strategy.md](slm-strategy.md) is provisional until then, the T2 `undetermined` cases most of all. |
| J4 | **Screen 6 rubric labels**, 85 rows (30 T1 on 14B, 19 T1 on 8B, 36 T3 on 8B), all unlabelled in `golden/v1/rubric/batch2-screen6.yaml` | `rubric-v1-batch2-screen6-labelling.xlsx` | `tools/golden/rubric.py import`, then re-score screen 6. Gives the first labelled batch 2 T1 numbers. |
| J5 | **Run J2 screen 1** (JavaScript generation, six code models, 27 pilot cases). Set up in PR 41, never run. | Notebook `SCREEN = "screen-j2-1"` | Scored deterministically with `python -m determinagent.eval.screen score <zip>`; no labelling. Write it up under "J2 screen 1" in [slm-strategy.md](slm-strategy.md). |
| J6 | **0.6 intake user tests** (step 4 of the sprint, needs real users) | [intake-ux.md](intake-ux.md#4-test-plan-needs-joel) | Picks the intake pattern, which unblocks the 0.7 contract freeze. |

How Joel runs a model screen: Kaggle, **Save Version → Save & Run All (Commit)** on a GPU T4 x2 with Internet on, then download `determinagent-<screen>.zip` from the version's Output tab and upload it to the project. See [colab-runs.md](colab-runs.md#kaggle-unattended-through-save--run-all) and `notebooks/kaggle-run-handoff.md` in the shared folder. The notebook clones `main`, so anything a run depends on must be merged first, and Joel must re-import the notebook on Kaggle when its cells change. The cloud agent environment cannot download model weights or reach Kaggle, and Colab refused GPUs on Joel's account when driven through the Colab connector (2026-12-01), so screens are run by Joel.

## Next agent steps, in order

1. **When the remaining R1 reviews arrive (J1), keep each reviewer series separate. The commands below are for human labels only.**
   - Import each workbook, the same flow as screens 7 to 9:
     `python tools/golden/rubric.py import golden/v1/rubric/pilot-r1.yaml golden/v1/pilot.yaml <labelled-pilot.xlsx>` and
     `python tools/golden/rubric.py import golden/v1/rubric/batch2-r1.yaml golden/v1/batch2.yaml <labelled-batch2.xlsx>`.
   - `python -m determinagent.eval.screen score golden-set/screen-results/determinagent-r1.zip` (copy the zip from the shared folder) for rubric success per arm and the exact McNemar pairs.
   - Apply the decision rule fixed before the run, in [rules-first-pipeline.md](rules-first-pipeline.md#decision-rule-fixed-before-the-run): **Not supported** (C − B < 5 points), **Information, not structure** (C − D < 5), **Supported** (C ≥ B + 10, p < 0.05, C ≥ D + 5, held-out moves the same way, C ≥ 75%), otherwise **Unclear**. Report per tag (*restates*, *makes precise*, *adds information*) too.
   - Write the result into rules-first-pipeline.md and slm-strategy.md, update the README status table and this file, and report to Joel with the outcome and what follows (R2 and the confirmation batch only if Supported; the confirmation batch if Unclear; stop if Not supported).
   - One known blinding leak: an output on T3-B2-027 titles a scenario "(business rule 2)", which hints at arm C or D. Mention it in the write-up.
2. **If R1 is Supported:** set up R2 (arm E, T1 14B → T2 8B → T3 8B, no human review) as a screen preset, for Joel to run. Design in rules-first-pipeline.md, "R2".
3. **Contract work before the v1 freeze:**
   - Amendment 4 remains proposed. Optional question IDs, request history, prior request links and CLARIFICATION_LIMIT are implemented in the shared contracts. The two-round intake task is in intake-ux.md. Adoption, live user tests and the Phase 1 orchestrator remain open.
   - If R1 supports the pipeline: T3's optional `governing_rules` input (rules-first-pipeline.md, "Relation to other work").
4. **Screen 11 prepared.** Run `screen-11-t2` then `screen-11-t1` after the presets land on main. Each covers 47 dev cases only. Compare the new prompts with prior versions as described in [slm-strategy.md](slm-strategy.md#screen-11-prepared-development-only). No measured improvement yet. Keep the T1 subject conventions experimental.
5. **Phase 0 close-out.** The exit gate is in program-of-work.md. A task may close as "model picked, below target, flagged for fine-tuning" (that is how Gherkin would close at 60%). Finalise the 0.5 readiness verdict once the 0.4 choices are recorded.

## Open decisions for Joel

None of these blocks the next agent steps above. Ask once, with a recommendation, when the work reaches them.

| Decision | Context | Where |
| --- | --- | --- |
| Adopt Amendments 2, 3 and 4 (all marked *proposed*) | Amendment 3 waits on R1 by design | [program-of-work.md](program-of-work.md) |
| How to close the Gherkin gap: larger hosted model for T3 only, narrower scope or a lower bar with human review, or close Phase 0 with T3 flagged | 8B and 14B tie at 60% after screens 7 to 9; depends on R1 | [slm-strategy.md](slm-strategy.md), README status |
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
| T2 RuleSpeak validation | Qwen3 8B | 90% on the pilot; 72.5% on batch 2 (draft labels) | Misses every `undetermined` case (0 of 7 on batch 2) |
| T3 Gherkin | Qwen3 8B, prompt 1.5.0 with expectation rules (arm B) | 60% rubric (36 of 60), screens 7 to 9; 14B ties | Prompt work has plateaued; R1 tests the rules-first input |
| J2 JavaScript generation | none yet | not run | J5 above |

Screen 10 (the expectation rules, prompt 1.5.0) was never run on its own. R1's arm B is the same configuration in the same session, so R1 arm B's labels serve as screen 10's result.

## R1 archive verified

On 2026-12-17 the local Kaggle CLI retrieved `determinagent-r1.zip` from the December 2 notebook. SHA-256 is `2247a439d31cfd94fcb64648c6412e4a48c33f22b77dce735b42d9ecc9c49e16`. The manifest says complete. All four arms cover the same 60 distinct case IDs. Scoring reproduced A 97%, B 97%, C 95%, D 95% on deterministic checks. The pilot has been scored separately. The full decision awaits the second blind return. Keep the archive outside version control.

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
