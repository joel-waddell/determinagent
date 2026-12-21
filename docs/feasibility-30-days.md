# DeterminAgent | 30-day feasibility plan

**Decision date: 16 January 2027.** Day 1 is 18 December 2026, Central time. Joel owns the investment decision. Codex owns delivery and verification. This is the accepted near-term priority over the [longer program](program-of-work.md). It does not certify Phase 0 exit or authorize production use.

**Decision to make.** Can a deterministic router, a small model and executable checks deliver useful work within five percentage points of a direct Codex subagent baseline at 30% or less of its modeled cost? If they cannot, is the review and evidence workflow valuable on its own?

## Stop collecting routine labels

The five returns cover 452 assessments, including reference reviews and repeated evaluations of the same cases. They are not 452 independent examples. [Packet 05](slm-strategy.md#screen-6-after-reference-review) closes the outstanding comparison. Keep agent assessments separate from the human benchmark. Joel reviews only material policy conflicts and critical errors.

- Freeze the current suites. Add a regression only for a reproduced failure. No new bulk packets, domains, fine-tuning, Gherkin prompt rounds, R2 or confirmation batch this month.
- **J2 JavaScript generation** is the primary test. All 27 pilot cases are development cases. The 18 implementation tasks have executable tests and nine cases require clarification. Report both groups. Hidden tests stay in the scorer and never reach a model, router or retry.
- **RuleSpeak validation (T2)** is the business demonstration. Screen 6 scored 30/40 on both candidate models with agent references. Use the existing checker and one candidate. Show the original statement, findings, unresolved question, reviewer decision and export. T1 drafting can be shown only as optional assistance. Do not depend on another T1 labelling round.
- Keep [R1 closed](rules-first-pipeline.md#combined-r1-results-from-the-labelling-agent). C passed 25/60 versus B at 32/60. Screen 6's 14B Gherkin result of 20/40 gives no reason to reopen it.

## Start here

1. **Codex, day 1.** Record the starting commit and PR dependencies. Use the tested branch while merges are pending. Check Node 22, Python 3.13, the J2 sandbox and verifier, both cores and parity. Keep runs in separate ignored directories below `screen-results/feasibility/`. Record commit, case hashes, prompts, model IDs, sampling settings, pricing basis and run IDs. Fail a resume if any of these differ.
2. **Codex, day 1.** Use [fresh subagents](subagent-runs.md) for every direct reference and escalation call. No strong-model API account, key, paid calls or spending approval are needed. Track Codex usage constraints and simulated cost separately. The controller owns dispatch and replay. Joel has no prompt or file handling step.
3. **Codex, day 2.** Freeze the proxy protocol and cost scenarios. Verify free GPU access for the small models separately. Use local Ollama where feasible. Private free-quota Kaggle runs are authorized. Check the [cloud handoff](cloud-handoff.md) first.
4. **If access slips**, keep building with recorded responses clearly identified as replays. Queue new subagent calls when the host is available. Missing real small-model evidence by day 7 triggers a blocker report. No automatic paid fallback. The decision date stays fixed.

### First engineering increment

Codex runs the following from the repository root in the activated environment. The dry runs check configuration without consuming GPU quota.

```powershell
$env:PYTHONUTF8 = "1"
$env:DETERMINAGENT_PYTHON = "python"
$env:DETERMINAGENT_REQUIRE_SANDBOX = "1"
python -m determinagent.eval.screen run --screen screen-j2-1 --dry-run
python -m determinagent.eval.screen run --screen screen-11-t2 --dry-run
python -m determinagent.eval.screen run --screen screen-11-t1 --dry-run
python tools/golden/j2_verify.py golden/v1/j2-pilot.yaml
```

Require 27, 47 and 47 cases respectively and zero verifier problems. The original lock is [unavailable](private-evidence.md). Do not regenerate it. The original prospective requirement follows. Before viewing model failures, lock a second executable J2 challenge. Use at least one new edge input for each implementation task, checked against the existing reference and contract. Keep it outside the prompts and development tests. Include clarification controls. A challenge passes only if the hybrid meets the same quality and safety thresholds on the strengthened suite. Do not count extra inputs as extra independent tasks.

The [subagent adapter](subagent-runs.md) handles direct and escalation calls. The next increment should add a repeatable comparison command using the existing adapter interface. Its offline test should run all three paths on fixtures, reject mismatched case manifests and produce a case ledger plus a summary. Store the manifest, raw receipts, per-case verdicts, costs and summary together under a unique run ID. Link sanitized evidence in the scorecard. Never commit private inputs or credentials.

## Delivery calendar

| Deadline | Codex delivers | Evidence required to close the milestone |
| --- | --- | --- |
| Dec 24 · Day 7 | Establish the reference scores. Run `screen-j2-1` on the existing six candidates. Run `screen-11-t2`, then `screen-11-t1` if capacity permits. Compare the Codex subagent reference on J2 and T2. | A scored archive per run, a failure breakdown and a pinned small model per task. Select on development data only. Break ties by fewer violations, then lower cost and latency. If time is tight, protect J2 and its subagent baseline first. |
| Dec 31 · Day 14 | Deliver a local application with a typed request form, router, sandbox, RuleSpeak review, one retry, escalation and export. | Run the demonstration below from a clean checkout. Capture receipts and repeatable integration tests. A reviewer can see why a request took each path. |
| Jan 7 · Day 21 | Fix the three most frequent distinct, actionable development failures. Prefer deterministic fixes where possible. | Three separate before/after records with case IDs, cause, regression test, measured change and rollback commit. Keep only improvements that pass the regression gate. If fewer than three qualify, record the shortfall. |
| Jan 14 · Day 28 | Freeze the candidate and run the three-way comparison. Collect a small usability observation for RuleSpeak. | Identical case manifests across arms, raw receipts, paired outcomes, observed call counts, cost scenarios, measured local latency, fallback counts, safety checks and an exception list. |
| Jan 16 · Day 30 | Submit a decision memo and demonstrate the working application. | Complete the [scorecard](feasibility-scorecard.md), link the evidence and recommend exactly one outcome. Joel records continue, pivot or stop. No automatic extension. |

Work in reviewable PRs with green CI. Joel owns merges. At each milestone update the scorecard, handoff and effort log. Report only decision-changing blockers, access gaps and milestone results. A new session resumes from the first incomplete milestone and verifies its inputs before running anything.

## What the demo must do

Use the existing JavaScript core for validation and sandbox execution. Reuse the Python evaluation runner, model adapters and scorer. A localhost interface and a versioned local policy file are sufficient. Do not build a hosted platform during this trial.

1. Validate the request. Reject malformed input. A deterministic rule selects a supported task or returns an explicit out-of-scope decision. Unknown requests may use the subagent route only if policy permits. Never execute unvalidated code.
2. If the input lacks a business decision, ask one focused question. Retain the answer and prior request ID. Stop for review if ambiguity remains after two rounds. Freeze this limit as a trial setting only.
3. Use deterministic processing where it fully resolves the task. Otherwise invoke the pinned small model. Validate the output. Permit one repair with visible evidence only, then one fresh subagent attempt. Apply the same checks again. Block unsafe output. On exhaustion, timeout, unavailable delegation or exhausted quota, return an explicit unresolved outcome. No recursive delegation.
4. Record the route rule, policy and model versions, checks, attempts, elapsed time, token use, cost and final status. Redact secrets. Reviewers must be able to reproduce routing from the same input and policy without calling a model.
5. Demonstrate a valid function, a missing requirement, a repair, a safe refusal, a subagent escalation and a failed escalation. For RuleSpeak, show a concrete defect and an ambiguous statement. A reviewer can accept, correct or decline. Export the original, findings, decision and trace together. No automatic approval of business meaning.

For a possible governance pivot, ask two target users to review five existing development statements each, alternating manual and assisted order. Record time to a correct decision, overrides, missed defects and whether the trace helped. Use matched difficulty, avoid showing the same statement twice to one user and disclose the small sample. Codex prepares and scores the exercise. Joel provides introductions if needed. A simulated user cannot establish buyer value.

## Fair comparison and limits

- Compare direct subagent, small model alone and hybrid on the same ordered inputs, with the same task instructions, output contract, visible evidence, per-call limits and final independent scorer. Give both single-model controls the same one-repair allowance. Count every hybrid attempt. Report first-pass and final outcomes separately.
- Use only development cases for model selection. If the reserved J2 challenge is unavailable, report a pilot demonstration only. Repeated inputs and variants of one task do not establish independent generalization.
- Keep the 13 held-out T2 cases out of tuning. Show human pilot and agent batch 2 results separately. Historical evaluation exposure limits claims. No LLM judges in the gate. Evaluate the route selector independently using known task labels, invalid inputs and out-of-scope fixtures. Report per-task results and denominators.
- Run paired comparisons with fixed settings and record discordant cases. Repeat the frozen run if quota permits, retaining all attempts. Score timeouts and improper abstentions as failures. A clarification counts only when expected. No post hoc exclusions. Any critical failure bypassing checks blocks promotion.
- Use the [scorecard](feasibility-scorecard.md) for the investment decision. The original 20% cost goal remains the optimization target. Apply the 30% trial ceiling to modeled scenarios only. API cost and service parity remain unmeasured and cannot be claimed from this trial. The [Amendment 5 draft](https://github.com/joel-waddell/determinagent/pull/57) can use these measurements later. Keep a trial allowlist with explicit exclusions. Production parity, a second delegation layer and domain onboarding require separate evidence and approval.
