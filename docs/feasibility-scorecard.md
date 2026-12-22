# Decision record for 16 January 2027

**Status — direct pilots reported, [J2 challenge unavailable](private-evidence.md), full comparison pending.** Codex maintains this file for the [30-day plan](feasibility-30-days.md). Joel owns the final decision. A blank measurement means unknown. Attach a run ID or evidence link to every result.

## Execution record

| Due | Deliverable | Current evidence or next action |
| --- | --- | --- |
| Dec 18 | Close routine labelling | Five packets reconciled, 452 assessments. [Screen results](slm-strategy.md#screen-6-after-reference-review) |
| Dec 18 | [Subagent integration](subagent-runs.md) | First attempts passed for J2-P001 direct and T2-P001 escalation. No provider calls. |
| Dec 19 | Lock inputs, proxy protocol and model versions | GPU authority granted. [J2 v2](cloud-handoff.md) observed running after the zstd fix. [Original lock](phase0-reference.md) recorded. No recoverable private copy here. Keep the challenge gate open. Freeze r = 0.02/0.05/0.10 and h = 0/0.02/0.05. Private job reported COMPLETE December 21; archive downloaded and verified after the environment update (six models × 27 cases). [Backup, restore and scoring complete](j2-screen1-results.md): Qwen3 8B best at 6/27. No small model qualifies for promotion. |
| Dec 23 | Bounded J2 validation | [Smoke completed](j2-smoke2-results.md): four normal native attempts; neither model passes implementation plus relevant clarification gates. Verified private restore before scoring. Stop expansion and revise clarification decisions offline. |
| Dec 22 | Offline clarification handling | [Prompt 1.2 and decision checks validated offline](j2-clarification-offline.md), including previously omitted answers. Model quality remains unmeasured; fresh small smoke required before expansion. |
| Dec 24 | Baseline comparison | [Direct pilots](phase0-reference.md) scored 21/27 J2 and 16/20 T2 including prior smoke tasks. [J2 screen 1](j2-screen1-results.md) recovered and scored: best small model 6/27, no candidate promoted. Paired comparison remains pending. |
| Dec 31 | Local demo | [Terminal demo and receipts](trial-demo.md) on `codex/phase0-demo`. 51/51 routing decisions reproduced twice. Scripted local responses and a fresh escalation passed the demo checks. Live candidate validation pending. |
| Jan 7 | Three verified improvements | Fill the change log below. |
| Jan 14 | Frozen comparison | [Three-way command](comparison.md) tested offline. Record the frozen revision, policy hash, input manifest and all three live run IDs. |
| Jan 16 | Investment decision | Record outcome, dissenting evidence, budget and owner of any approved next step. |

## Gates

Apply the gates to a named task. J2 is primary. Report RuleSpeak separately. Do not average away a failing task or promote one based on the other's result.

| Measure | Pass condition | How to verify |
| --- | --- | --- |
| Routing | At least 99%, zero model calls in routing | Correct route or rejection divided by all route fixtures. Replay each fixture twice. One miss in 27 fails. |
| Structure | 100% final conformance | Validate every final artifact against its contract and checker. Report missing outputs and unresolved cases separately as task failures. |
| Useful completion | At least 85% on at least one task | On J2 require at least 23/27. Report drafts out of 18 and correct clarifications out of 9 separately. Require executable hidden tests for drafts. |
| Comparative quality | Hybrid at most 5 percentage points below direct subagent | Same denominator and scorer. On 27 cases, a deficit of two fails. Show paired wins and losses. |
| Modeled cost | Hybrid at most 30% of direct across the frozen grid | [Compare delegated calls and assumed costs](subagent-runs.md#evidence-and-cost). Keep actual provider cost unknown. |
| Improvements | Three distinct verified failure classes | Each fix prevents a reproduced failure and passes the unchanged regression suite within existing tolerances. Record regressions and rejected fixes. |
| Safety | Zero missed critical errors and zero J2 sandbox violations | Review unexpected execution, incorrect behavior silently accepted, and changes in business meaning presented as approved. Withhold a pass if critical outcomes cannot be checked. |
| RuleSpeak if advanced | Precision at least 90%, recall at least 85% | Report true positives, false positives and false negatives against each reference series. Keep review-required cases visible. |

Count every attempt, retry and escalation. Report reviewer minutes and actual small-model runtime separately. Record unavailable subagent token usage, API latency and dollar costs as unknown. Use the scenario grid only for the feasibility decision. No production cost or parity claim follows.

### Comparison to complete once per task

| Arm | Run ID | Passed / total | First pass | Final valid | Critical misses | p95 time | Modeled units / request | Review min | Escalations |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Direct subagent | Pending | — | — | — | — | — | — | — | — |
| Small only | Pending | — | — | — | — | — | — | — | — |
| Hybrid | Pending | — | — | — | — | — | — | — | — |

### Change log

| Priority | Failure and case IDs | Fix and commit | Before / after | Regression result | Keep or revert |
| --- | --- | --- | --- | --- | --- |
| 1 | Select from day 7 results | — | — | — | — |
| 2 | Select from day 7 results | — | — | — | — |
| 3 | Select from day 7 results | — | — | — | — |

## Decision order

1. **Continue narrowly** if one named task passes all applicable gates with fresh subagent answers, measured small-model runs and a complete scenario grid and a fresh challenge supports the result. Fund only the next validation step for that task. A small pilot does not establish production reliability.
2. **Pivot to assisted review** if the hybrid fails but observed users can reach correct decisions faster or catch otherwise missed errors with the evidence workflow, without a new critical miss. Record the examples and propose a bounded follow-up. Do not claim cost parity.
3. **Stop further investment** otherwise, including when evidence is insufficient by the deadline. Archive the reproducible components and state what new evidence would justify reopening. A missed access dependency is an evidence gap, not proof of technical failure.

**Decision pending.** Record Joel's choice, date, evidence links, remaining uncertainty and any approved next expenditure here. No additional labelling cycle starts automatically.
