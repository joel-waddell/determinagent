# Rules-first pipeline: validated rules as the input to Gherkin (0.9)

> Status: **proposed (Amendment 3, 2026-11-30).** Nothing here changes a program target, a contract or a golden case yet. The experiment below decides whether the pipeline is adopted.

## The hypothesis

Joel's hypothesis: if business-rule generation and validation (T1 and T2) become the lead service, and validated RuleSpeak statements become the input to Gherkin generation (T3), Gherkin quality improves significantly, because the T3 model gets more predictable input.

```mermaid
flowchart LR
  I[Business intent] --> T1[T1 RuleSpeak generation]
  T1 -->|ask| Q[Open question back to the user]
  T1 --> T2[T2 validation and checker]
  T2 -->|needs revision or undetermined| Q
  T2 --> H{Rules approved}
  H --> T3[T3 Gherkin from requirement and rules]
  T3 --> C[Gherkin checks, rule-to-scenario trace]
```

Today T3 is a standalone service: a user story with acceptance criteria goes in, a feature comes out. On Joel's labels it scores 60% on both Qwen3 8B and 14B (screen 9, 36 of 60), against an 85% target. T1 scores about 70 to 75% on the rubric and T2 about 72%, and both models miss every `undetermined` case ([slm-strategy.md](slm-strategy.md), screens 5 and 6).

## Why it could work, and what it might really be measuring

The screen 9 analysis in PR 36 found that T3 failures are not driven by size or complexity. They come from tests the acceptance criteria never state: the value just across a limit, the state a refusal leaves unchanged, each outcome of a decision. Where the golden acceptance checks ask for more than the criteria state (23 draft cases), 8B passed 35% and 14B 48%. Where they match (32 cases), both passed 78%.

RuleSpeak could close that gap in two different ways, and the experiment has to tell them apart:

1. **Structure.** A RuleSpeak statement has a fixed template, one keyword (*must*, *must not*, *may … only if*) and an explicit condition. "A refund must not be paid if the refund amount is more than $500, unless a manager has approved the refund" makes the limit, its side and the refused outcome explicit in a form the model has seen many times. This is the effect the hypothesis is about.
2. **Information.** Writing a rule forces decisions the user story leaves open: is $500 inside or outside the limit, and does a refused change leave the balance as it was? If the rules simply state the missing expectations, any input that states them would help, including better acceptance criteria or the expectation rules from PR 36. That is a real gain, but it isn't evidence for a rules-first pipeline.

The structure effect also has a deterministic dividend. Because a RuleSpeak statement matches one of eleven templates, the PR 36 expectation rules could read a limit's side from the template ("more than", "at most", "no later than") instead of from free text. That is a stronger version of the screen 10 step, not a duplicate of it.

## Experiment R1: does rules input improve T3?

### Fixed for every arm

- **Model:** Qwen3 8B, the T3 model. 14B ties it on the rubric and is slower, and holding the model constant is the point.
- **Cases:** the 60 T3 golden cases (pilot 20 and batch 2 40), including the 5 ask cases.
- **Runner, checks and retries:** as for screen 10, the same seed and settings, run in the same notebook session.
- **Scoring:** Joel's rubric, with the same checks as screens 7 to 9.

### Arms

| Arm | T3 input | Prompt | What it isolates |
| --- | --- | --- | --- |
| A | Requirement only | 1.4.0 | Re-run of screen 9, so all arms share one session |
| B | Requirement plus expectation rules | 1.5.0 | Screen 10 (PR 36), the current best deterministic step |
| C | Requirement plus validated RuleSpeak rules | 1.6.0-rules | The hypothesis |
| D | Requirement plus the same content as C, as plain sentences | 1.6.0-prose | Information without the RuleSpeak form |
| E | Requirement plus rules from T1 (14B), filtered by T2 (8B), with no human review | 1.6.0-rules | The real pipeline, compounding errors included |

Reading the results:

- **C − D** is the structure effect: same facts, different form.
- **D − A** is the information effect: the facts the rules add.
- **C − B** answers the practical question: does a rules layer beat the deterministic step we already have?
- **E against C** is the cost of imperfect rules: what is lost when the rules come from the models instead of a human.

Arm A can be dropped if Joel's time is short, using screen 9's labelled outputs instead. 54 of screen 9's 60 features were word for word the same as screen 8, so run-to-run noise is small, but a same-session re-run removes the doubt.

### Building the rules layer without leaking the answers

The rules must come from the requirement, never from the golden case's reference feature or acceptance checks. Joel labelled those, so they are in his head as well as in the files.

1. **Blind drafting.** A script exports each T3 case's requirement only (role, capability, benefit and criteria; no `expected` block). Claude drafts the governing rules from that export, in a session that does not open the golden files. Each statement must pass the RuleSpeak checker.
2. **One rule of content.** A rule may state only what the requirement says or what its words entail. Where a rule needs a decision the requirement doesn't make, such as whether the limit is inclusive, the draft marks it as an open question instead of choosing. That is T1's ask behaviour.
3. **Joel validates** in a workbook that shows the requirement and the drafted rules, but not the reference feature or acceptance checks. He can Agree, Correct or Drop each statement, and answer each open question as the business owner would. Every answer is recorded as *added information* on that case. On the 5 ask cases, the open questions stay unanswered: the scorer still expects an ask there, so answering them would penalise arms C and D. A clarified copy of an ask case, if wanted, is scored separately with its own expected outcome.
4. **The prose control (arm D)** is written from the validated rules: one plain sentence per statement, with no RuleSpeak keyword or template. Joel spot-checks a sample for equal content.
5. **Freeze.** The rules and the prose for all 60 cases, held-out included, are frozen and committed before any arm runs.
6. **Prompts are tuned on dev cases only.** Prompts 1.6.0-rules and 1.6.0-prose differ from 1.5.0 only in how the extra input is introduced, and they are written before the run, not after.

Every case is tagged by what its rules add: *restates the criteria*, *makes a limit or condition precise*, or *adds information* (an answered open question). The results are reported for each tag and for the 23 and 32 case groups from the screen 9 analysis. If the gain sits only in *adds information* cases, it is an information effect.

### Rules layer status (validated and frozen 2026-12-01)

The rules were drafted on 2026-11-30 as below, validated by Joel on 2026-12-01 and frozen. The validation is summarised after this list.

- **Files.** [`golden/v1/rules-first/requirements.yaml`](../golden/v1/rules-first/requirements.yaml) is the blind export (id, split and requirement only). [`golden/v1/rules-first/rules.yaml`](../golden/v1/rules-first/rules.yaml) holds the drafted rules: per case a RuleSpeak statement (arm C) and a plain sentence (arm D) for each rule, the open questions, a proposed behaviour and a tag. [`tools/golden/rules_first.py`](../tools/golden/rules_first.py) exports, checks, builds the workbook and imports the labels.
- **Blindness.** The drafting session read only the export. It did not open the reference features, acceptance checks, rubric labels, screen results or labelling sheets. `build` and `import` read `expected.behavior` and nothing else from `expected`, to lock the ask cases' questions, and a test checks that no reference feature or acceptance check reaches the workbook.
- **Counts.** 96 statements in 56 cases, 48 open questions. Every statement passes the checker with no finding that needs review (54 obligations, 17 prohibitions, 13 restricted permissions, 1 restricted eligibility, 4 computations, 3 classifications and 4 advice statements). The plain sentences use none of *must*, *only*, *may*, *need not*, *shall* or *should* (checked by `check`).
- **Ask cases.** The blind draft proposed an ask (questions, no statements) on 4 cases, all 4 of them golden ask cases. The fifth golden ask case, T3-B2-037, was drafted as one statement plus an open question about the retention period. Its 2 questions, and the 7 on the other ask cases, are locked in the workbook.
- **Tags as drafted.** 42 cases *restate the criteria* and 14 *make a limit or condition precise*. A case becomes *adds information* when Joel answers one of its open questions.
- **Prose for corrected rules.** The plain sentences were drafted beside the rules so Joel can spot-check 15 of them now. After import, any corrected or added rule is marked `prose_status: to write`, and its sentence is rewritten from the validated rule before the freeze. `check` fails until that is done.

**Validation (2026-12-01, revised the same day).** In his revised workbook Joel agreed with 70 of the 96 drafted statements, corrected 24 and dropped 2 (T3-B2-006 R2 and T3-B2-008 R2, both "the criterion does not entail the converse"). The corrections fall into three groups:

- Removing an "only" the requirement does not state, which turns a restricted permission into a plain permission (T3-P008, T3-B2-014, T3-B2-015, T3-B2-018).
- Narrowing a rule's scope (T3-P004, T3-P018, T3-P019, T3-B2-030).
- Writing his own answers into the rule (expiry at exactly the limit in T3-P001 and T3-B2-024, one fee rounded to the cent in T3-P006, half-day rounding in T3-B2-034, "await approval" rather than "approved before payment" in T3-P003 and T3-B2-028).

He added 20 statements, mostly the positive side the draft left implicit (T3-B2-026 "an owner may delete the team"). He answered all 39 open questions outside the ask cases with policy assumptions. He marked 3 of the 15 sampled plain sentences as stronger than their rule (T3-P005 R1, T3-P012 R2, T3-B2-027 R1), and those were rewritten.

**After import.** For 8 answers, one of Joel's rules already states the answer, recorded as `stated_by` on the question. Each of the other 31 answers was written as a statement and plain sentence (`from: owner answer Qn`), 33 in all. An answer recorded only on the question would never reach arms C or D. One statement failed the checker and got the smallest form fix, recorded as `form_fix`: T3-P019 R2 lacked a determiner. Plain sentences for restricted permissions state the same necessary condition ("is not sold unless …"), not a guarantee. The frozen file has 147 statements in 56 cases, all passing the checker with no review finding, and 33 cases are tagged *adds information*. `FROZEN.sha256` holds its digest, and `eval.arms.load_rules` refuses the file if it changes.

**Running R1.** `determinagent.eval.arms` defines the arms. A uses prompt 1.4.0 with the requirement's own criteria. B is the current default (1.5.0 plus the expected tests). C and D use 1.6.0-rules and 1.6.0-prose, which differ from 1.5.0 only in the sentence that introduces the extra criteria, and append each statement (RuleSpeak or plain sentence) as a numbered criterion marked "(business rule)". The coverage check therefore asks for a scenario per rule, which is mitigation 3's rule-to-scenario trace. The notebook's `r1` preset runs the four arms on Qwen3 8B in one session and writes one run file per arm.

### Blind scoring

Joel labels the outputs without knowing the arm. The workbook shuffles the arms' features for each case and hides the arm column. A feature that is word for word the same in two arms is labelled once. Claude proposes a verdict on each, as in screens 7 to 9. Joel kept most of those proposals (41 of 50 on screen 8, 43 of 52 on the 14B half of screen 9).

The outputs are drafted into `golden/v1/rubric/pilot-r1.yaml` and `batch2-r1.yaml` with `tools/golden/rubric.py draft`, and the workbook is built with `rubric.py build ... --blind`. That drops the model column and puts each case's outputs in a fixed shuffled order seeded by the case id, so neither a column nor a row's position gives away the arm. Drafting already keeps one entry per case and output digest, so a word-for-word duplicate across arms is one row, and an output Joel labelled on an earlier screen keeps its label.

### Decision rule, fixed before the run

With 60 paired cases, the test can detect a gain of about 15 points, not 5. "Significantly" is therefore read as follows:

The rows are checked in order, and the first that applies decides.

| Outcome | Condition | What happens next |
| --- | --- | --- |
| **Not supported** | C − B is under 5 points | Stop: no R2, no confirmation batch. Record the result |
| **Information, not structure** | C − D is under 5 points | Put the effort into intake and expectation rules; drop the pipeline for T3 quality and keep it only if the product case stands alone |
| **Supported** | C beats B by 10 points or more, the exact McNemar test gives p < 0.05, C beats D by 5 points or more, the held-out cases move the same way, and C reaches 75% | Run R2 (arm E) and the confirmation batch |
| **Unclear** | Anything else | Confirmation batch before any decision |

The held-out split here is only 13 batch 2 cases, and the dev cases have been mined for four rounds of checks. The 11 dev cases that the expectation rules were built from favour arm B. So R1 is exploratory, and a positive result is confirmed on fresh cases (step 0.9.4) before the program changes.

### R2: the real pipeline (arm E)

R2 runs only if R1 supports the hypothesis. T1 (Qwen3 14B, prompt 1.4.0) drafts rules from each case's requirement. T2 (Qwen3 8B) validates them. Statements that T2 doesn't pass go back to T1 once. A case whose rules end in an ask, `needs_revision` or `undetermined` stops, and the T3 result for that case is an ask. Joel's labels then give, per case, whether T1's rules were right (compared with the validated rules) and whether the feature passed.

## Compounding errors

A chain is only as good as its weakest link, and the rules link is not reliable yet. Let *p* be the share of cases whose rules are right, *q₁* T3's pass rate on right rules and *q₀* its pass rate on wrong rules. End-to-end success is *p·q₁ + (1 − p)·q₀*.

| Rules right (*p*) | T3 on right rules (*q₁*) | T3 on wrong rules (*q₀*) | End to end |
| --- | --- | --- | --- |
| 72% (T1 and T2 today, unreviewed) | 85% | 30% | 70% |
| 72% | 90% | 30% | 73% |
| 92% | 90% | 30% | 85% |
| 97% (a human approves the rules) | 90% | 30% | 88% |

The assumed *q₀* of 30% is a guess; R2 measures it. Three conclusions hold for any plausible value:

- **Unreviewed, the pipeline cannot reach 85% while T1 is near 72%.** Even a T3 that is perfect on right rules would reach only about 80% if wrong rules still pass 30% of the time. With T3 at 90% on right rules, T1 would need about 92% first.
- **T2 does not catch T1's main failure.** T1's rubric misses are rules that pass the checker but change the rule's scope (P002, P014 and P016). T2 judges form, and its `fidelity` is always `unverified`. A scope error therefore passes validation and becomes a confident, wrong feature. That is worse than today, where T3 at least reads the user's own words.
- **Missed `undetermined` cases are the dangerous ones.** Both models miss every `undetermined` T2 case. In a chain, an ambiguous rule that should have stopped the request flows into Gherkin as if it were settled.

Mitigations, in the order I would build them:

1. **A human approves the rules.** "Validated" means approved by the business owner, not only by T2. A rule statement is a sentence, so it should be much quicker to review than a feature (to be timed in the 0.6 user tests). This is what makes the 97% row realistic.
2. **An ask stops the chain.** An open question at T1, or `undetermined` at T2, ends the request with a reason code and the question. It never reaches T3.
3. **Trace every scenario to a rule.** A deterministic check that each rule has at least one scenario and each scenario cites a rule. This catches T3 dropping or inventing behaviour, though not a wrong rule.
4. **Expectation rules read the templates.** The PR 36 rules, fed RuleSpeak instead of free text, get a limit's side from the keyword.
5. **A fidelity check in T2.** The T2 contract already reserves an `intent` input for fidelity. Checking a statement against its intent is the only automatic guard against scope errors, and it is the largest piece of new work here.

## What it means for the product

This section is for Workstream E (PR 37). It doesn't change those documents; it lists what the economics would need to model if the pipeline is adopted.

- **The lead service is the one E.3 already ranks higher.** E.3 ranks RuleSpeak validation second and generation third, and Gherkin seventh, "bundle only". A rules-first pipeline sells rules as the product and treats Gherkin as an output derived from them, which matches that ranking and E.1's bundle-only verdict.
- **Traceability becomes the thing to sell.** "Every test traces to an approved business rule" is a governance property that banks, insurers and government teams buy, the same buyers E.3 names for T1 and T2. It fits the receipts (2.3) and the governance register, so it reuses work the program already plans.
- **Review moves earlier and gets cheaper.** E.1's human-review model assumes 7 minutes to review a good feature and 15 more to fix a bad one. If the human approves short rule statements instead, and features derived from approved rules need less fixing, the value per feature rises. The review times for rules should be added to the 0.6 timings E.1 already asks for.
- **Serving cost barely moves; latency does.** The chain makes two or three model calls instead of one. E.1 finds serving cost is a rounding error ($0.00027 to $0.009 a feature), so that doesn't change the answer. Latency does add up: at screen 6's p95 figures (T1 43 s on 14B, T2 6 s and T3 14 to 47 s on 8B) a chain takes about a minute or more. That suits asynchronous or batch use better than an interactive editor, and matters for the 0.6 intake choice.
- **Intake changes shape.** The user starts from intent and approves rules before any Gherkin exists. The 0.6 template-guided editor concept (pick a RuleSpeak template) becomes the front door, and the Gherkin editor becomes a review view.
- **Suggested for E.5:** put the "rules plus Gherkin" bundle through the E.2 template once R1 has a result, instead of Gherkin alone.

## What it needs from Joel

| When | What | Time |
| --- | --- | --- |
| Before R1 | Validate the drafted rules for 60 cases and answer open questions as the business owner | 1 to 2 hours |
| R1 | Run the notebook: arms A to D, T3 only, Qwen3 8B | One Colab run |
| After R1 | Label the arms blind, with Claude's proposals (up to 240 features, fewer after duplicates) | 3 to 5 hours |
| R2, if R1 supports it | Run the chain (T1 14B, T2 8B, T3 8B); label arm E and T1's rules | One run, 1 to 2 hours |
| 0.9.4, if R2 supports it | Label about 40 chain cases (intent, rules, requirement, feature) | 2 to 3 hours |

R1 should follow screen 10, not replace it. Screen 10 is arm B, so its labels are reused.

## Relation to other work

- **Screen 10 (PR 36).** The expectation rules are arm B, the baseline the rules layer must beat, and a later step can feed them RuleSpeak (mitigation 4). Nothing here changes `expectations.py` or the screen 10 run.
- **Workstream E (PR 37).** The product notes above are inputs for E, not edits to it.
- **Contracts (0.7).** If adopted, T3's input gains an optional `governing_rules` list (each statement with its checker result and approval). That is an additive optional field, which is allowed until the 0.6 intake choice freezes v1, so the decision should land before then.
- **Orchestrator (1.4).** Chaining T1, T2 and T3 with ask propagation and a receipt per link is Phase 1 work, needed only if the pipeline is adopted.

## Combined R1 results from the Labelling Agent

**Not supported under the predeclared rule.** C passed 25/60 against B's 32/60. A gain of at least five percentage points was needed to clear the first condition. The observed difference was −11.7 points. Stop this experiment without R2 or a confirmation batch. Keep the human benchmark unchanged. This finding applies to the tested prompts, model and agent judgments.

| Cases | A original | B expectations | C rules | D prose |
| --- | ---: | ---: | ---: | ---: |
| Deterministic only, 60 | 58 | 58 | 57 | 57 |
| Including rubric, 60 | 34 (56.7%) | 32 (53.3%) | 25 (41.7%) | 27 (45.0%) |
| Pilot, 20 | 10 | 11 | 5 | 9 |
| Batch 2, 40 | 24 | 21 | 20 | 18 |
| Development, 47 | 25 | 26 | 20 | 21 |
| Held out, 13 | 9 | 6 | 5 | 6 |
| Drafts, 55 | 29 | 28 | 20 | 23 |
| Clarifications, 5 | 5 | 4 | 5 | 4 |

The following groups use only draft cases and the frozen tags. Four clarification cases have no tag and T3-B2-037 is tagged as a restatement. The earlier screen 9 analysis reports 23 and 32 cases but gives no membership list in the repository or PR 36. Those groups cannot be reconstructed reliably from their totals.

| Draft cases by tag | A | B | C | D |
| --- | ---: | ---: | ---: | ---: |
| Adds information, 33 | 15 | 16 | 5 | 8 |
| Makes a limit or condition precise, 3 | 2 | 1 | 2 | 2 |
| Restates the criteria, 19 | 12 | 11 | 13 | 13 |

**Paired results.** B alone passed 14 cases and C alone passed seven (two-sided exact McNemar p = 0.1892). C alone passed six against D and D alone passed eight (p = 0.7905). The experiment did not demonstrate the required improvement. The comparisons do not establish that rules generally harm performance.

**Why C lost cases.** G1 rejects unsupported additions. It failed on 27/52 judged outputs for C, 23/53 for D, 12/54 for B and 11/53 for A. The rubric compares against the original criteria even when the extra input adds information. As a diagnostic, ignoring G1 entirely would give C 37/60 and B 38/60. That still misses the threshold. This diagnostic does not change the rubric.

**Robustness.** Excluding T3-B2-027, where a title mentioning “business rule 2” could reveal C or D, gives C 24/59 versus B 32/59. Reverting all corrections to the proposals gives 26 versus 32. Accepting all nine disputed G1 converses gives 26 versus 34. Even assigning all 31 individually flagged pilot and batch 2 outputs in the direction most favorable to C against B gives 29 versus 31. These are separate sensitivity checks.

**Provenance.** The Labelling Agent identified itself as Claude Opus 5.5. It reviewed 70 pilot and 142 batch 2 outputs against PR 50 drafts at 19723e2. Proposals were visible. Of 212 judgments, 194 agreed with the proposal and 18 corrected it. Exactly 100 passed the rubric. The other 28 of 240 records comprise 18 successful clarifications and ten deterministic failures. The four missing batch 2 IDs 035–038 are clarification cases. The scorer matched all case IDs and output digests against the December 2 archive from b888f4b299 with zero unjudged outputs. The subsequent golden corrections left all acceptance checks and behavior labels unchanged. No scores were copied into the human series.

## R1 pilot with Labelling Agent judgments

Historical interim analysis. The combined decision above supersedes the pilot forecast.

**Provisional result.** The rules input (C) passed 5 of 20 pilot cases. The expectation baseline (B) passed 11. All 20 cases are development cases. The pilot alone cannot decide R1. The remaining 40 cases include all 13 held-out cases. Keep these scores separate from the human benchmark.

| Cases | A original | B expectations | C rules | D prose |
| --- | ---: | ---: | ---: | ---: |
| Deterministic successes out of 20 | 19 | 19 | 17 | 19 |
| Success including rubric out of 20 | 10 | 11 | 5 | 9 |
| Adds information (15) | 7 | 8 | 2 | 5 |
| Makes a condition precise (1) | 1 | 0 | 1 | 1 |
| Restates the criteria (3) | 1 | 2 | 1 | 2 |
| Untagged clarification case (1) | 1 | 1 | 1 | 1 |

T3-P017 passes as a clarification in every arm. T3-P019 fails the deterministic checks in all arms. C also fails those checks on T3-P009 and T3-P010. That leaves 70 outputs to review across 18 case IDs. The Labelling Agent (self-reported Claude Opus 5.5) agreed with 67 proposals and corrected three. Of 70 outputs, 31 pass the rubric and 39 fail. Proposals were visible, so agreement is not an independent validation of the labels.

**Paired comparisons.** B alone passed eight cases and C alone passed two (C minus B is −30 percentage points, two-sided exact McNemar p = 0.109375). C alone passed one case against D and D alone passed five (C minus D is −20 points, p = 0.21875). Neither comparison establishes a difference at the 0.05 threshold. The baseline here also supplies the pilot portion of screen 10.

**Added behavior.** G1 failed on 10 of 16 judged outputs for C, 8 of 18 for D, 5 of 18 for A and 3 of 18 for B. For example, C on T3-P002 assumed that adding an existing cart item increments the quantity. This suggests checking whether additions in the supplied rules exceed the original criteria. The pilot does not isolate the cause.

**Reconciliation.** The corrections turn T3-P002 C into a fail and T3-P015 A into a pass. T3-P006 B still fails after AC-1 changed to yes. Ten decisions were flagged as low confidence. Allowing each of those ten outputs to pass or fail independently gives 1,024 combinations. C trails B by 4 to 11 cases in every combination. This is a sensitivity check, not a confidence interval.

One wording issue remains. T3-P012 C treats a trusted device as known. T3-P020 A and C reject last modification as a substitute for activity. For future review, accept a substitution only when both terms select the same cases under the stated requirement. A known device could be untrusted, and activity can include reads. Keep the returned decisions intact pending adjudication. Reversing only the P012 decision would put C at 4 of 20.

**What batch 2 would need to show.** With the current pilot decisions, C needs 40 of 40 to reach 45 of 60 (75%). It must also gain at least 12 cases over B and seven over D in batch 2 to meet the overall margins. The paired test and held-out direction still apply.

**Next evidence.** Score the 142 blind batch 2 rows against the original check IDs before reconciling changes to the golden references. Report the known T3-B2-027 blinding risk (a scenario title mentions business rule 2). Apply the full decision rule only after both cohorts are available. No R2 run is triggered by this pilot.

The source run is the December 2 R1 archive at b888f4b299. The draft identifiers come from PR 50 at 19723e2. The returned workbook, imported agent labels and per-case scores stay outside the default rubric directory. They do not enter the human gate.
