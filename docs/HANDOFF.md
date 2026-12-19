# Handoff: where the program stands and what to do next

Last updated 2026-12-19: first LoRA fine-tune (T2) added on branch `claude/project-thread-wmoprv`. Before that, 2026-12-17, at `main` b888f4b (PR 49 merged), with PR 50 open.

Read this first if you are picking up the work. It says what is done, what is waiting and on whom, which decisions are open, and where everything lives. Update it at the end of any session that changes the state below, in the same PR as the change.

The plan itself is [program-of-work.md](program-of-work.md). Effort actuals are in [loe-actuals.md](loe-actuals.md). Working rules for agents are in [CLAUDE.md](../CLAUDE.md).

## The current trajectory in one paragraph

The program is in **Phase 0 (Foundations)**. Phases 1 to 4 have not started. The infrastructure for Phase 0 is built: both conformance cores, the golden set format and tooling, the v1.0 contract release candidate, the eval harness and gate, the screen runner, the J2 sandbox, and the economics calculator. Model screening has picked candidates (T1 on Qwen3 14B, T2 and T3 on Qwen3 8B), but measured with Joel's rubric labels no task reaches the 85% target, and Gherkin (T3) has stalled at about 60% after prompt work. The live thread of work is **experiment R1** (Amendment 3, the rules-first pipeline): does feeding validated RuleSpeak rules into T3 lift Gherkin quality? The R1 run is done and the four arms tie on the deterministic checks (A 97%, B 97%, C 95%, D 95%), so the answer rests on Joel's blind rubric labels, which are the next thing to arrive. Alongside R1, the **first fine-tune** (2026-12-19, [finetune-t2.md](finetune-t2.md)) took T2 from 70% to 93% over the 60 T2 cases with a LoRA on Qwen3 4B or 1.7B. Held-out went from 9 to 11 of 13, on draft labels. It returns `undetermined` correctly for the first time.

## Waiting on Joel (nothing an agent can do to unblock these)

Joel is the only domain expert. Labels are the reference the models are judged against, so a model must never produce them. Claude drafts a proposal per row, Joel marks Agree, Correct or Drop.

| # | Item | File (project shared folder, `golden-set/`) | What happens when it comes back |
| --- | --- | --- | --- |
| J1 | **R1 blind rubric labels**, 70 pilot rows and 142 batch 2 rows | `r1-pilot-blind-labelling.xlsx`, `r1-batch2-blind-labelling.xlsx` | See "Next agent steps", step 1. This is the critical path. |
| J2 | **Merge PR 50** (R1 rubric drafts: `golden/v1/rubric/pilot-r1.yaml`, `batch2-r1.yaml`) | | The import in step 1 writes into these files, so do the import on PR 50's branch `claude/project-thread-wcvrbo` if it has not merged, or on a new branch from `main` if it has. |
| J3 | **Golden set batch 2 labels**, 120 cases (40 per task), all still `status: draft` | `golden-set-v1-batch2-labelling.xlsx` | Import with `tools/golden/workbook.py`, then re-score screens 6 to 9 and R1 on batch 2. Every batch 2 number in [slm-strategy.md](slm-strategy.md) is provisional until then, the T2 `undetermined` cases most of all. |
| J4 | **Screen 6 rubric labels**, 85 rows (30 T1 on 14B, 19 T1 on 8B, 36 T3 on 8B), all unlabelled in `golden/v1/rubric/batch2-screen6.yaml` | `rubric-v1-batch2-screen6-labelling.xlsx` | `tools/golden/rubric.py import`, then re-score screen 6. Gives the first labelled batch 2 T1 numbers. |
| J5 | **Run J2 screen 1** (JavaScript generation, six code models, 27 pilot cases). Set up in PR 41, never run. | Notebook `SCREEN = "screen-j2-1"` | Scored deterministically with `python -m determinagent.eval.screen score <zip>`; no labelling. Write it up under "J2 screen 1" in [slm-strategy.md](slm-strategy.md). |
| J7 | **Spot-check the T2 synthetic training data**: about 50 lines of `data/finetune/t2-synth-v1.jsonl` (Claude-written statements and verdicts following his pilot conventions) | repo | Confirms the conventions the tuned T2 model learned; any template he rejects gets fixed before the data is reused |
| J6 | **0.6 intake user tests** (step 4 of the sprint, needs real users) | [intake-ux.md](intake-ux.md#4-test-plan-needs-joel) | Picks the intake pattern, which unblocks the 0.7 contract freeze. |

How Joel runs a model screen: Kaggle, **Save Version → Save & Run All (Commit)** on a GPU T4 x2 with Internet on, then download `determinagent-<screen>.zip` from the version's Output tab and upload it to the project. See [colab-runs.md](colab-runs.md#kaggle-unattended-through-save--run-all) and `notebooks/kaggle-run-handoff.md` in the shared folder. The notebook clones `main`, so anything a run depends on must be merged first, and Joel must re-import the notebook on Kaggle when its cells change. The cloud agent environment cannot download model weights or reach Kaggle, and Colab refused GPUs on Joel's account when driven through the Colab connector (2026-12-01), so screens are run by Joel. Since then the account is on Colab Pro, and on 2026-12-19 the connector gave an L4: the T2 fine-tune ran entirely from an agent session (about 3 L4 hours). The connector allows only a few code calls a minute, so long jobs run in the background and are checked every few minutes.

## Next agent steps, in order

1. **When the R1 workbooks come back (J1):**
   - Import each workbook, the same flow as screens 7 to 9:
     `python tools/golden/rubric.py import golden/v1/rubric/pilot-r1.yaml golden/v1/pilot.yaml <labelled-pilot.xlsx>` and
     `python tools/golden/rubric.py import golden/v1/rubric/batch2-r1.yaml golden/v1/batch2.yaml <labelled-batch2.xlsx>`.
   - `python -m determinagent.eval.screen score golden-set/screen-results/determinagent-r1.zip` (copy the zip from the shared folder) for rubric success per arm and the exact McNemar pairs.
   - Apply the decision rule fixed before the run, in [rules-first-pipeline.md](rules-first-pipeline.md#decision-rule-fixed-before-the-run): **Not supported** (C − B < 5 points), **Information, not structure** (C − D < 5), **Supported** (C ≥ B + 10, p < 0.05, C ≥ D + 5, held-out moves the same way, C ≥ 75%), otherwise **Unclear**. Report per tag (*restates*, *makes precise*, *adds information*) too.
   - Write the result into rules-first-pipeline.md and slm-strategy.md, update the README status table and this file, and report to Joel with the outcome and what follows (R2 and the confirmation batch only if Supported; the confirmation batch if Unclear; stop if Not supported).
   - One known blinding leak: an output on T3-B2-027 titles a scenario "(business rule 2)", which hints at arm C or D. Mention it in the write-up.
2. **If R1 is Supported:** set up R2 (arm E, T1 14B → T2 8B → T3 8B, no human review) as a screen preset, for Joel to run. Design in rules-first-pipeline.md, "R2".
3. **Agent work that needs nobody, and should land before the v1 contract freeze:**
   - Amendment 4's contract fields: optional `id` on each returned question, optional `clarifications` and `prior_request_id` on the request, and reason code `CLARIFICATION_LIMIT`. Additive and optional, in both cores, with examples and parity tests. See 0.10 in [program-of-work.md](program-of-work.md#phase-0-foundations). Amendment 4 is still *proposed*; Joel asked for it to be written up and said yes to it, but has not formally adopted it, so say so in the PR.
   - If R1 supports the pipeline: T3's optional `governing_rules` input (rules-first-pipeline.md, "Relation to other work").
4. **Prompt work on dev cases only** (never tune on held-out): T2 worked examples of `undetermined` (both models miss all of them), T1 period and `except` ambiguity items, and the T1 subject conventions from the spaCy thread (a restricted permission governs the thing, not the actor; a limit is placed on the measured quantity; name the act when the intent has no noun for it). The subject-convention change was offered to Joel on 2026-12-02 and not yet answered; it is low risk to draft as a PR and test on the next T1 screen.
5. **Fine-tuning follow-ups** ([finetune-t2.md](finetune-t2.md)): when batch 2 labels arrive (J3), re-score the five T2 runs in `docs/finetune/t2-lora-v1-records.jsonl` against them. The tuned models miss held-out B2-036 and B2-039 (`undetermined` patterns that no template covers), and dev B2-016 and B2-040. Extending the templates must use dev cases only. Next candidates are T1 (generation, with checker-filtered synthetic data as in [finetune-readiness.md](finetune-readiness.md)), and T3 after R1, both scored with Joel's rubric.
6. **Phase 0 close-out.** The exit gate is in program-of-work.md. A task may close as "model picked, below target, flagged for fine-tuning" (that is how Gherkin would close at 60%). Finalise the 0.5 readiness verdict once the 0.4 choices are recorded.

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
| Kaggle CLI automation (agent pushes kernels and fetches output) | Needs a Kaggle API token as an environment secret and kaggle.com allowed in the environment's network settings | [colab-runs.md](colab-runs.md) |

## Model screening results so far

Full write-ups are in [slm-strategy.md](slm-strategy.md). The short version, on Joel's labels unless marked:

| Task | Current choice | Best measured | Notes |
| --- | --- | --- | --- |
| T1 RuleSpeak generation | Qwen3 14B, prompt 1.4.0 (ambiguity checklist) | 85% deterministic on the pilot (screen 5); 70% with the rubric | Misses are scope, timing and completeness; subject errors about 9% |
| T2 RuleSpeak validation | Qwen3 8B prompted; LoRA-tuned Qwen3 1.7B is the candidate ([finetune-t2.md](finetune-t2.md)) | Prompted 8B: 90% pilot, 72.5% batch 2. Tuned 1.7B or 4B: 20/20 pilot, 25/27 batch 2 dev, 11/13 held-out (draft labels) | Prompted models get 0 of 9 `undetermined`; tuned models get 6 of 9 |
| T3 Gherkin | Qwen3 8B, prompt 1.5.0 with expectation rules (arm B) | 60% rubric (36 of 60), screens 7 to 9; 14B ties | Prompt work has plateaued; R1 tests the rules-first input |
| J2 JavaScript generation | none yet | not run | J5 above |

Screen 10 (the expectation rules, prompt 1.5.0) was never run on its own. R1's arm B is the same configuration in the same session, so R1 arm B's labels serve as screen 10's result.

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

PRs 1 to 49 are merged. Milestones: 1 scaffold and both cores; 2 RuleSpeak profile v0.2.0 after Joel's review; 3 to 6 golden set, contracts, eval harness, model runner; 7 and 11 JavaScript contracts, profile and sandbox; 12 and 13 pilot labels and batch 2; 16 to 21 screens 2 to 5; 22 to 24 J2 pilot labels; 25 to 36 rubric checks and screens 6 to 9, expectation rules; 37, 39, 40, 43 Workstream E economics; 38, 42, 44, 45 rules-first pipeline and Amendment 4; 41 J2 screen set-up; 46 to 49 screen automation (Colab CLI, blind workbooks, 600 s timeout, Kaggle unattended). PR 50 (R1 rubric drafts) is open.
