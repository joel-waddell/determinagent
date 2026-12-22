# J2 clarification smoke 3: stop expansion

**Recommendation: stop the full evaluation and revise the clarification approach offline.** Neither model qualifies under the [frozen smoke plan](j2-smoke3-plan.md). Retain the independently tested caller-answer-history fix, but do not treat the new decision record as a demonstrated quality improvement. This completes the bounded validation cycle; the January 16 investment decision remains separate.

Private Kaggle notebook version 1 tested revision `bb817babeaf367f7b60d27d09ff21adbd162c753`, prompt/schema 1.2.0, Qwen3 8B and Qwen2.5-Coder 14B on development cases J2-P001 and J2-P002. Temperature was zero, output limit 4,096 tokens and repair limit one. No full run, infrastructure retry, model-quality retry or paid compute followed.

## Observed behavior

| Model | P001 implementation | P002 clarification | Expansion |
| --- | --- | --- | --- |
| Qwen3 8B | Failed visible examples; repair repeated the exact same response | Implemented without asking about character counting | Stop |
| Qwen2.5-Coder 14B | Asked about already-specified separator handling instead of implementing | Asked about non-integer `max`, although behavior explicitly requires RangeError | Stop |

The unchanged deterministic scorer reports **Qwen3 0/2 and Coder 1/2**. Separately, Qwen3 passed **0/1 implementations and 0/1 clarification-presence checks**; Coder passed **0/1 implementations and 1/1 presence checks**, but **0/1 relevant clarification reviews**. Neither model receives relevance approval.

All five native attempts completed with a normal `stop` reason. None was empty, clipped or mixed code/questions. Full native requests, replies, decisions and visible-only repair feedback were retained. Qwen3's final P001 response was `violated`; the other three responses were `resolved`. A resolved response is not proof of task success. The verifier's aggregate `protocol_pass=false` for Qwen3 includes its unresolved final P001 response; it must not be reported as a native transport failure.

The new decision records exposed the unsupported choices but did not prevent them. Qwen3 cited truncation behavior while treating character counting as settled. Coder cited the parameter summary while overlooking the explicit non-integer rule in the behavior. Its P001 alternatives and proposed outcomes also failed to describe a coherent unresolved choice. Citation presence and structurally distinct outcomes do not establish semantic validity. Independent agent relevance review is separate from the unchanged deterministic scorer and creates no human labels.

| Model | Attempts / repairs | Input / output tokens | Recorded case latency |
| --- | ---: | ---: | ---: |
| Qwen3 8B | 3 / 1 | 4,658 / 1,176 | 48.981 seconds |
| Qwen2.5-Coder 14B | 2 / 0 | 2,755 / 414 | 26.505 seconds |

The notebook driver ran from December 21, 22:40:08 to 22:48:43 UTC, **515.172 seconds**, with Ollama 0.40.25 and Node 22.23.4. Exact model digests and GPU/runtime details are in the private evidence. Provider startup overhead was not measured, so the ledger retains the conservative 90-minute smoke allocation. The 120-minute full-run and 30-minute infrastructure-retry allocations remain unused.

## Verification correction

The frozen verifier initially rejected a resolved code response because it compared the entire locally replayed execution object with the Kaggle object. Their only difference was `execution.environment.node_version`: local Node 24.22.3 versus captured Node 22.23.4. The captured version agrees with the archived sandbox receipt.

The original verifier and failure output remain preserved. A separately named corrected verifier distinguishes the replay host version from the captured host version, checks captured runtime metadata against its receipt and retains exact comparisons of model-derived output, execution results and other environment fields. This corrects evidence tooling; it changes no model output, benchmark expectation or advancement criterion. The private checkpoint includes the correction, regression checks and independently reviewed results.

## Decision and next useful work

The caller-history omission was a real software bug and its offline fix remains useful. This smoke does not exercise a second user-answer round, so it does not establish live history-following quality. The decision protocol is a structurally validated experimental candidate whose intended behavioral benefit was not demonstrated here. Qwen3's earlier P001 success was not reproduced; Coder still asked unnecessary questions. Two exposed development cases cannot establish a general regression rate or improvement estimate.

Do not spend the remaining allocation on another prompt sweep. Before a new GPU hypothesis, use the captured failures as offline regression examples, keep human labels unchanged, and assess whether a simpler clarification decision interface can distinguish explicit requirements from actual missing choices. Adding more mandatory decision text or more retries is not supported by this result. Do not hard-code the two case IDs or relax the question-relevance gate.

## Custody and limits

Run ID: `j2-smoke-3-20261221-v1`. All 16 provider output files plus source/provider metadata were uploaded to owner-only Drive, independently downloaded and restored before scoring or relevance review. The raw package restored 21 files. The final retrieval receipt and completed hash inventory are preserved with the scored checkpoint. The owner-only scored package restored 16 files; replay using its restored verifier reproduced the scored report exactly. Raw outputs and private locators remain outside Git.

| Object | SHA-256 |
| --- | --- |
| Canonical screen ZIP | `883f5218f6022804ce48864b95c5c427fa26065bf7161608a8012159687c7eae` |
| Raw custody package | `25954b09909dedd5d5ad34ebe381f7753908a9de98b942030b0bdab251405d7f` |
| Scored custody package | `aae14d9324d02a4c1d7908a4088e44411c5cfc8afb8a9a0941f2613f1b8c0854` |

No golden label, hidden test, historical score or program target changed. No promotion, generalization, safety-gate pass or cost savings are claimed. The unavailable reserve and historical direct-pilot receipts remain separate limitations. No new owner credential, label or spending action is needed; Joel retains PR merge ownership.

The scheduled follow-up was disabled after completion. The goal-tracker completion call was rejected because this scheduled context lacks its trusted source-turn context; the evidence-backed task is complete and no run remains authorized in this cycle.
