# Decision record for 16 January 2027

**Status — awaiting live trials.** Codex maintains this file for the [30-day plan](feasibility-30-days.md). Joel owns the final decision. A blank measurement means unknown. Attach a run ID or evidence link to every result.

## Execution record

| Due | Deliverable | Current evidence or next action |
| --- | --- | --- |
| Dec 18 | Close routine labelling | Five packets reconciled, 452 assessments. [Screen results](slm-strategy.md#screen-6-after-reference-review) |
| Dec 19 | Lock inputs, budget and model versions | Check GPU submission authority, provider credentials and cap. Save a manifest before live calls. |
| Dec 24 | Baseline comparison | Run J2 first. Record small model selection and strong model ceiling. |
| Dec 31 | Local demo | Link the launch command, demonstration receipts and tests. |
| Jan 7 | Three verified improvements | Fill the change log below. |
| Jan 14 | Frozen comparison | Record commit, policy hash, input manifest and all three run IDs. |
| Jan 16 | Investment decision | Record outcome, dissenting evidence, budget and owner of any approved next step. |

## Gates

Apply the gates to a named task. J2 is primary. Report RuleSpeak separately. Do not average away a failing task or promote one based on the other's result.

| Measure | Pass condition | How to verify |
| --- | --- | --- |
| Routing | At least 99%, zero model calls in routing | Correct route or rejection divided by all route fixtures. Replay each fixture twice. One miss in 27 fails. |
| Structure | 100% final conformance | Validate every final artifact against its contract and checker. Report missing outputs and unresolved cases separately as task failures. |
| Useful completion | At least 85% on at least one task | On J2 require at least 23/27. Report drafts out of 18 and correct clarifications out of 9 separately. Require executable hidden tests for drafts. |
| Comparative quality | Hybrid at most 5 percentage points below strong alone | Same denominator and scorer. On 27 cases, a deficit of two fails. Show paired wins and losses. |
| Cost | Hybrid at most 30% of strong alone | Divide normalized total cost by submitted requests for each arm, then compare. Also report cost per successful result. |
| Improvements | Three distinct verified failure classes | Each fix prevents a reproduced failure and passes the unchanged regression suite within existing tolerances. Record regressions and rejected fixes. |
| Safety | Zero missed critical errors and zero J2 sandbox violations | Review unexpected execution, incorrect behavior silently accepted, and changes in business meaning presented as approved. Withhold a pass if critical outcomes cannot be checked. |
| RuleSpeak if advanced | Precision at least 90%, recall at least 85% | Report true positives, false positives and false negatives against each reference series. Keep review-required cases visible. |

Charge all inference, retries, escalation, validation and runtime overhead. Publish actual spend and a comparable deployment estimate. For free GPUs, multiply measured occupancy by a documented replacement rate. Include idle allocation at the stated volume and show low and high utilization. Record reviewer minutes separately and include them in a second total using a declared rate. If a cost assumption changes the verdict, mark the advantage unproven. Where the baseline is zero or missing, do not compute a ratio.

### Comparison to complete once per task

| Arm | Run ID | Passed / total | First pass | Final valid | Critical misses | p95 time | Cost / request | Review min | Escalations |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Strong only | Pending | — | — | — | — | — | — | — | — |
| Small only | Pending | — | — | — | — | — | — | — | — |
| Hybrid | Pending | — | — | — | — | — | — | — | — |

### Change log

| Priority | Failure and case IDs | Fix and commit | Before / after | Regression result | Keep or revert |
| --- | --- | --- | --- | --- | --- |
| 1 | Select from day 7 results | — | — | — | — |
| 2 | Select from day 7 results | — | — | — | — |
| 3 | Select from day 7 results | — | — | — | — |

## Decision order

1. **Continue narrowly** if one named task passes all applicable gates with live comparative evidence and a fresh challenge supports the result. Fund only the next validation step for that task. A small pilot does not establish production reliability.
2. **Pivot to assisted review** if the hybrid fails but observed users can reach correct decisions faster or catch otherwise missed errors with the evidence workflow, without a new critical miss. Record the examples and propose a bounded follow-up. Do not claim cost parity.
3. **Stop further investment** otherwise, including when evidence is insufficient by the deadline. Archive the reproducible components and state what new evidence would justify reopening. A missed access dependency is an evidence gap, not proof of technical failure.

**Decision pending.** Record Joel's choice, date, evidence links, remaining uncertainty and any approved next expenditure here. No additional labelling cycle starts automatically.
