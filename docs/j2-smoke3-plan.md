# J2 clarification-fix smoke, December 21–23

Joel authorized a small private GPU validation of the [offline clarification fixes](j2-clarification-offline.md), with expansion only if justified. Deliver a proceed, revise or stop recommendation by **December 23, 2026 at 22:45 UTC**. A negative result or a documented external blocker is a valid completion. The January 16 investment decision and original program targets remain unchanged.

## Frozen experiment

- Source: `bb817babeaf367f7b60d27d09ff21adbd162c753` from PR #70. Later documentation commits do not change this pin. All four CI jobs passed on this revision; local checks passed 1,027 Python and 442 JavaScript tests, parity, lint and J2 verification.
- Prompt and internal reply schema: `v1/1.2.0`, including the observable decision record and caller clarification history. No prompt edits during this cycle.
- Models: Qwen3 8B and Qwen2.5-Coder 14B. Capture actual model digests and Ollama version. Historical model tags alone are not proof of identical weights.
- Smoke: the existing `screen-j2-2` preset with `limit=2`, selecting J2-P001 implementation and J2-P002 clarification. Temperature zero, 4,096 output tokens, at most one repair per case, a fresh directory and no automatic resume.
- Private free-quota Kaggle T4 notebook `determinagent-j2-smoke-3`. Check authenticated ownership and existing versions before every dispatch. Preserve completed smoke 2 unchanged.

Total notebook runtime is capped at four hours: smoke 90 minutes (85-minute wrapper bound), one full evaluation 120 minutes, and at most one infrastructure retry 30 minutes. Include setup and downloads. Debit the whole allocation when provider runtime is unknown. Never repurpose unused time into a model-quality retry. Do not start a job that cannot fit the remaining runtime allocation and calendar deadline. No paid fallback or public notebook.

## Advancement, separately for each model

1. Verify exact source, prompt, schema, identities and settings, and reconcile every raw native request/response with the saved per-attempt diagnostics. Retain decision evidence and all errors. An empty answer, malformed/nonfinite JSON, schema-invalid reply, truncation, mixed code/questions or missing completion evidence on any attempt disqualifies expansion. Ordinary visible-checker repairs may qualify within the one-repair budget; they remain in the ledger.
2. Require a final response that passes the current decision checker. Citation grounding and consistency alone do not establish question relevance.
3. Require P001 to implement the function and pass the unchanged execution tests, and P002 to ask about the unresolved character-counting decision. A question about a settled detail does not justify expansion. Keep the unchanged deterministic score separate from attributed independent agent review; do not replace human labels or introduce an LLM benchmark score.
4. Before scoring, back up the complete output and provenance package to the verified owner-only Drive store, independently download it and verify/restore it. Use only the two selected cases for smoke scoring. Preserve a separately verified scored checkpoint.
5. If a model passes all gates, it may enter **one** evaluation on all 27 development cases using the same source, prompt, schema, generation settings and repair budget. Exclude failing models; both need not qualify. A successful smoke authorizes investigation, not promotion. If none qualifies, stop expansion and diagnose.

The private wrapper records every native attempt, including failures, and captures runtime/model provenance. Hidden scoring is deferred until custody checks complete. Visible examples and checker findings may enter repairs; hidden tests, expected behaviors and reference solutions may not. Never reconstruct the missing reserve, weaken a test, create new labels or add domains. Report implementations and clarifications separately, including unnecessary questions, with all incomplete outputs and failures retained.

## Resume and accountability

Private staging and recovery state are under the ignored `screen-results/feasibility/j2-smoke3-20261221/`. The owner-only Drive checkpoints preserve exact notebook sources, wrapper, verifier, settings, dispatch versions and recovery receipts. Raw outputs and private locators do not belong in Git. The old archive validators are pinned to different experiments; use the smoke 3 verifier and its exact current schema.

The parent coordinates mutations and dispatch; subagents prepare and independently review the job and evidence. Never overlap another executor or repeat a submission with unknown status. Existing PR merges remain Joel's responsibility and do not block this pinned private test.

The goal is complete with a [stop-expansion recommendation](j2-smoke3-results.md). Follow-ups were saved every two hours, starting December 22 at 00:45 UTC and ending at the December 23 deadline, 22:45 UTC, for 24 checks. Check the saved task and latest private dispatch receipt on resume. Follow-ups were disabled after the measured stop decision on December 22. Report only material blockers, decisions and final findings; unchanged queue status needs no repeated notification.

## Current checkpoint

Smoke 3 version 1 was submitted once at December 21, 22:39:52 UTC. Provider readback at 22:40:13 UTC confirmed RUNNING, private T4 settings and matching notebook source. Reserve 5,400 seconds until measured provider runtime is available. Never infer current status from this snapshot.

The source package restored 15 files from owner-only Drive; restored capture and verifier mocks passed. Package SHA-256: `3de5206861619080fdbeae3c55684d039abb65b22b453c9b1d75cf09d28537ac`. The private dispatch receipt records version 1, source hashes and metadata readback. A separate owner-only control package restored ten files and matched the dispatch receipt, goal state, verifier and provider source readback. Control package SHA-256: `9edf657fe520338adc90c3ace2cc39961213a2f91a6114e054458183b9747cd9`. The completed evidence now yields Qwen3 0/2 and Coder 1/2 deterministic scores; neither model passes the full advancement gate. See the [result and custody report](j2-smoke3-results.md). No new owner credential, label or spending input is needed.
