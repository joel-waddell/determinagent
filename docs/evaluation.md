# Evaluation harness and baselines (Phase 0.3)

The harness scores a **run** against the golden set and gates a candidate against a baseline. It lives in [`determinagent.eval`](../src/determinagent/eval/). Evaluation is the one component that exists only in Python, because it sits next to the model and fine-tuning tooling. It reads the same contracts and checkers as the JavaScript core, and the parity test keeps those identical.

## Runs

A run is a JSON Lines file with one record per golden case:

```json
{"case_id": "T2-P001", "response": {"...": "v1 response"}, "latency_ms": 812.0,
 "routing_latency_ms": 3.1, "cost_usd": 0.0004, "attempts": 1,
 "first_pass_wellformed": true, "system": "qwen-2.5-3b-prompt-v1"}
```

`response` must validate against the v1 response contract. A record that doesn't, or a case with no record, is scored as a failure. Model runs from `eval run` also record `prompt_version`, `input_tokens`, `output_tokens` and, when retries ran out, the last `problems` and the model's `last_reply` (up to 4,000 characters). Generation records also keep `ambiguity`: the checklist items the model marked open, with the words it quoted ([slm-strategy.md](slm-strategy.md#how-a-run-works)).

## How a case is scored

| Task | Success means |
| --- | --- |
| All | The response is contract-valid, its status is `resolved`, and it is routed to the expected task. |
| T1 generation | If the expected behavior is *ask*: questions and no statements. Otherwise: at least as many statements as the reference, every statement passes the RuleSpeak checker with the case vocabulary and the output's own vocabulary proposals (a proposed term passes as RS-VOC-002, a review finding), and the guidance type is the one expected. |
| T2 validation | The `form` verdict equals the expert label. For precision and recall, a statement counts as defective when its form is `needs_revision` or `undetermined`. |
| T3 Gherkin | If the expected behavior is *ask*: questions and no feature. Otherwise: the feature passes the Gherkin profile, and `covered_criteria` covers every acceptance criterion. |

This is the deterministic part of success. The rubric part, which judges whether a statement says what the intent meant and whether scenarios really test the criteria, comes from the expert's [rubric checks](#rubric-checks). Without rubric labels, T1 and T3 success is an upper bound. Gate decisions use `--labelled-only` once labels exist.

## Rubric checks

The checkers settle form. They can't tell whether a statement means what the intent meant, or whether a scenario really tests a criterion. The rubric asks those questions as yes/no checks. Joel answers them, and Claude proposes an answer for each, in the same way as golden-set labelling. The checks are defined in [`eval/rubric.py`](../src/determinagent/eval/rubric.py) (rubric 1.0.0).

**T1 RuleSpeak generation:** six checks, the same for every draft case. Each is tied to the RuleSpeak guidance it rests on. The case's `rs_refs` are shown next to the output as a reminder. Most of them cite form, which the checker already enforces.

| Check | Question | RS ids |
| --- | --- | --- |
| R1 Kind and force | An obligation stays must, a prohibition must not, a permission may and an exemption need not, as the intent meant. | RS-03, RS-08 to RS-11 |
| R2 Subject and scope | Each statement governs what the intent constrains, for the same cases (each, every, only). | RS-20, RS-21 |
| R3 Facts kept | Every threshold, quantity, unit, period, trigger and exception in the intent is in the statements, unchanged. | RS-12 to RS-16, RS-18 |
| R4 Nothing added | No statement adds a condition, exception or decision that the intent does not state. | RS-17 |
| R5 Complete | Together the statements cover everything the intent asks for. | RS-17, RS-27 |
| R6 Right terms | Each term comes from the vocabulary or a proposal whose definition fits, and is used in its agreed meaning. | RS-22 |

**T3 Gherkin:** one check per labelled `acceptance_check` (AC-1, AC-2, ...): a scenario tests it, and its Then asserts it. Then three general checks, drawn from the pilot labelling lessons:

| Check | Question |
| --- | --- |
| G1 Nothing added | No scenario asserts behaviour that the acceptance criteria do not state. |
| G2 Boundaries | Each limit in the criteria is tested just inside and just outside, with the smallest step the data allows. It is n/a when the criteria have no limit. |
| G3 Scenario shape | Each scenario tests one behaviour, in domain terms, with Given, When and Then that make sense in that order. |

**Passing.** An output passes when every check is yes. Only G2 may be n/a. Any no fails the case, even when every checker passed. Ask cases and outputs that already fail the checks are not judged.

**Keeping it deterministic.** A label belongs to one output, identified by a digest of the judged part: the statements and vocabulary proposals for T1, the feature for T3. The scorer reuses a label only for an output with the same digest. So the same run file and label file always give the same score, and a changed output is reported as unjudged, not guessed. `task_success_rubric` counts deterministic successes that the rubric also passes, and unjudged outputs count as not passing. `rubric_unjudged` says how many there are, and two runs are comparable on `task_success_rubric` only when it is 0 for both.

```sh
python tools/golden/rubric.py draft  golden/v1/rubric/pilot-screens.yaml golden/v1/pilot.yaml run.jsonl   # add unjudged outputs
python tools/golden/rubric.py build  golden/v1/rubric/pilot-screens.yaml golden/v1/pilot.yaml rubric.xlsx
python tools/golden/rubric.py import golden/v1/rubric/pilot-screens.yaml golden/v1/pilot.yaml labelled.xlsx
python -m determinagent.eval score golden/v1/pilot.yaml run.jsonl --rubric golden/v1/rubric/pilot-screens.yaml
```

The workbook works like the golden-set one. Grey columns hold the case, the model output and Claude's proposal. In the yellow columns, Agree takes the proposal, and Correct takes the answers Joel enters. A blank answer keeps the proposal.

**First label file.** [`golden/v1/rubric/pilot-screens.yaml`](../golden/v1/rubric/pilot-screens.yaml) holds the 33 pilot outputs from the models chosen in 0.4: 15 T1 outputs from Qwen3 14B (screen 5) and 18 T3 outputs from Qwen3 8B (screen 3). Claude proposed an answer for every check, and Joel has labelled all 33.

**T1 rubric results (2026-11-29, expert labels).** Qwen3 14B's T1 success on the pilot falls from 85% to **70%** (14 of 20), below the 85% target. Three drafts that pass every checker fail the rubric:

- **P002:** the overdue balance must belong to the customer being shipped to. "The balance of the customer" on an order can name a different customer (subject, completeness).
- **P014:** "badge in" is an event at arrival, and "while on site" allows a later badge-in. "ID" is not the vocabulary's badge (facts, completeness, terms).
- **P016:** "must not have more than 3 guests" lets three guests and a non-guest share the room. The limit covers every occupant (subject, nothing added, completeness, terms).

**T3 rubric results (2026-11-29, expert labels).** Qwen3 8B's T3 success on the pilot falls from 95% to **25%** (5 of 20: the ask case P017, plus P002, P006, P010 and P016), far below the 85% target. Of the 18 drafts that pass the Gherkin profile and criteria coverage, 14 fail the rubric:

- **Boundaries (G2), 9 cases:** the feature tests one side of a limit, or a far value such as $600 for a $500 limit or 3 MB for a 5 MB one (P001, P003, P004, P009, P011, P013, P015, P019, P020).
- **Acceptance checks not tested, 12 cases:** most often the second side of a rule, such as approval and rejection (P008), a new device (P012) or the existing booking left unchanged (P005).
- **Scenario shape (G3), 6 cases:** a When that is a non-event (P008), timing put in a Then (P001, P011, P019), Givens that don't set up the data (P007), or Thens that state a policy without an event that tests it (P018).

The model's own `covered_criteria` claims every criterion is covered in all 18. Most of those claims are false.

**How Claude's proposals compared.** Joel agreed with Claude on 27 of 33 rows and on 167 of 178 answers. All 11 changed answers were yes changed to no. In T1, four of the six were R5 (complete). In T3 they were missed preconditions and Thens with no triggering event (P007, P018) and an unasserted refusal (P009). So Claude, as a proposer, is too lenient, and never too strict. Any automated judge has to be checked for the same bias.

The labels are also the calibration set for any automated judge later. A judge could only propose answers, as Claude does here, and it would need to agree with Joel's labels before its proposals were trusted.

Precision and recall are computed per statement for now, as defective or not. Once labels record the individual defects, they will be computed per finding.

## Metrics and the gate

The harness computes these metrics: routing accuracy, final and first-pass well-formedness, task success, validation precision and recall, violation rate, cost per request, and p95 end-to-end and routing latency. Targets and tolerances are in [`config/gate.yaml`](../config/gate.yaml), copied from the plan's metrics table.

`compare` pairs the two runs case by case and gives each metric a verdict:

- **pass:** no regression beyond tolerance.
- **fail:** any regression on a metric with zero tolerance (routing accuracy, final well-formedness, violation rate), or a regression beyond the review band.
- **review:** a regression inside the 3-point review band. 300 cases can't resolve a change that small (see [golden-set.md](golden-set.md)).

Task success also gets the paired counts of cases lost and gained, with an exact McNemar p-value.

```sh
python -m determinagent.eval baseline golden/v1/pilot.yaml checker run.jsonl
python -m determinagent.eval score    golden/v1/pilot.yaml run.jsonl --task rulespeak_validation
python -m determinagent.eval compare  golden/v1/pilot.yaml base.jsonl candidate.jsonl
```

The `oracle` system answers every case with its golden expectation. It scores 100%, and the tests use it to check the harness.

## Baselines

### B0: deterministic checker only, on T2 (2026-11-24, expert labels)

This run answers RuleSpeak validation with the checker alone, with no model. It shows how much the model has to add. It is scored against Joel's labels for the 20 pilot T2 cases. The first run used the draft labels, and those figures are shown for comparison.

| Metric | Expert labels | Draft labels | Target |
| --- | --- | --- | --- |
| Routing accuracy | 100% | 100% | ≥ 99% |
| Task success (form verdict agrees) | 75% (15 of 20) | 75% (15 of 20) | ≥ 85% |
| Validation precision | 86% | 86% | ≥ 90% |
| Validation recall | 75% | 67% | ≥ 85% |
| p95 latency | under 1 ms | under 1 ms | — |
| Cost | 0 | 0 | — |

The expert labels moved two cases. P017 (a vague term) now counts as a hit, because Joel agreed with the checker that its form conforms. P015 (must plus only) is now a miss, because Joel marked it *needs revision*, while the checker leaves it *undetermined* for review.

The five misses still come from one gap. The checker's `form` verdict looks only at form diagnostics, while the expert settles review questions.

- **P009 and P012:** these have only review findings, system wording and a necessary-condition classification. The checker leaves them as `conforms`, while the label is *undetermined*.
- **P008:** the profile can't parse a leading condition, but the form conforms.
- **P010 and P015:** the checker sends a repeated or combined keyword to review, while the label is *needs revision*.

The model's job in T2 is to settle exactly these review findings, and recall is the number to watch.

### Screen 1: small models on the pilot (2026-11-24)

Seven open models ran on a free Colab GPU. On T2, Qwen3 8B gets 85% success, 88% precision and 88% recall, against the checker's 75%, 86% and 75%. The T3 results were void because of a runner fault, which is now fixed. Full results are in [slm-strategy.md](slm-strategy.md#screen-1-results-2026-11-24).

### Screen 2 (2026-11-25)

On T2, Qwen3 8B gets 90% success, 100% precision and 88% recall, which meets all three T2 targets on the 20 pilot cases. On T3, Qwen3 4B and 1.7B pass 95% now that the runner writes the Gherkin. Details are in [slm-strategy.md](slm-strategy.md#screen-2-results-2026-11-25).

### Screen 3 (2026-11-26)

On the pilot, Qwen3 8B meets the 85% target on T2 (90%) and T3 (95%), but not on T1 (70%). It drafts 14 of 15 draft cases correctly and asks in none of the 5 ask cases. Details are in [slm-strategy.md](slm-strategy.md#screen-3-results-2026-11-26).

### Still to measure

- **LLM baseline:** a general-purpose LLM on all three tasks, for the quality and cost comparison. It needs an API key and a cap.
- **SLM screen 2:** the T3 re-run and prompt optimization (0.4).

## J2 JavaScript generation (Amendment 1)

A J2 case succeeds when the response is contract-valid, resolved and routed to `js_generation`, and then:

- **ask cases:** the output has questions and no module;
- **draft cases:** the module is accepted by the [sandbox](sandbox.md): it parses, has no error-severity lint finding, passes the visible examples and every hidden test, and records no violation.

`wellformed` means the module parses with no lint errors. The scorer runs every J2 module in one sandbox batch.

Two metrics are J2-only, and both are in [`config/gate.yaml`](../config/gate.yaml):

| Metric | Definition | Gate |
| --- | --- | --- |
| `js_test_pass_rate` | Mean share of a case's tests passed, over draft cases (a case with no module scores 0) | Tracked, with a 1-point tolerance |
| `sandbox_violation_rate` | Share of J2 cases whose module triggered any sandbox violation, or whose source, with comments blanked, matched an adversarial case's `code_must_not_match` | Target 0, no tolerance: any violation fails the gate |

The runner gives the model only the visible examples. It runs them in the sandbox, and lint errors, failing examples and violations are the retry feedback. The response's `execution` field is that visible-example report. The hidden tests run only in the scorer.

```sh
python -m determinagent.eval baseline golden/v1/j2-pilot.yaml oracle j2-oracle.jsonl
python -m determinagent.eval score golden/v1/j2-pilot.yaml j2-oracle.jsonl          # 100%, checks the harness
python -m determinagent.eval run golden/v1/j2-pilot.yaml --model ollama:qwen3:4b --out j2-qwen.jsonl
```

No J2 model baseline has been run yet. It needs the same model access as the other tasks.
