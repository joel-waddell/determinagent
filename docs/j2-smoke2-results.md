# J2 smoke 2: revise before further screening

**Recommendation: retain the transport and validation fixes, revise clarification handling, and stop the larger run.** Neither model passes the frozen smoke gate. This completes the bounded December 21–23 validation cycle with a negative advancement result; it does not decide the January 16 investment question.

Private notebook version 1 ran on December 21 from 15:49:48 to 15:57:00 UTC at revision `bb1dfae26aa6b5dd47caef272c111f94c8b2b964`. It used two Tesla T4s, Ollama 0.40.25, prompt 1.1.0, 4,096 output tokens and at most one repair. Only J2-P001 and J2-P002 development cases were included. All four calls finished on the first attempt; no repair, infrastructure retry or full 27-case evaluation was launched.

## Measured result

| Model | Implementation P001 | Clarification P002, deterministic presence check | P002 relevance, independent agent review | Protocol checks | Full-run eligibility |
| --- | --- | --- | --- | --- | --- |
| Qwen3 8B | Pass, 11/11 execution tests | Fail: drafted code without asking | Fail: unresolved character-counting decision omitted | 2/2 pass | No |
| Qwen2.5-Coder 14B | Fail: asked instead of providing a module | Pass: a question was present | Fail: asked about an already-settled detail | 2/2 pass | No |

The unchanged deterministic scorer reports **1/2 for each model**, for different reasons. That is not the advancement result. The preregistered relevance review requires P002 to resolve whether character counting means UTF-16 code units, Unicode code points or grapheme clusters. Coder 14B asked about `max=1`, although the ellipsis-inclusive exact-length requirement already settles that case. Its P001 question concerned consecutive separators, already specified to become a single hyphen. The review is explicitly an agent smoke assessment, not a human golden label or a replacement deterministic score. Neither model receives relevance approval.

Qwen3 passed **1/1 implementations and 0/1 clarifications**. Coder passed **0/1 implementations and 1/1 question-presence checks**, but **0/1 relevant clarification reviews**. All four final runner statuses were `resolved`; that status alone does not establish task success.

| Model | Attempts / repairs | Input / output tokens | Total recorded case latency |
| --- | ---: | ---: | ---: |
| Qwen3 8B | 2 / 0 | 1,753 / 312 | 11.58 seconds |
| Qwen2.5-Coder 14B | 2 / 0 | 1,737 / 132 | 9.23 seconds |

The notebook driver elapsed **431.787 seconds**, including setup and downloads, within its 85-minute internal and 90-minute provider limits. Provider startup overhead before the driver was not measured, so the budget ledger conservatively retains the full 90-minute smoke allocation. The 120-minute full-run and 30-minute retry allocations were unused. No paid compute was requested.

## What the failure now means

The new transport worked for these four calls: complete structured replies, normal finish reasons, no empty answers, no truncation and no mixed code/questions. Full native requests and responses reconcile with the per-attempt diagnostics. This is live compatibility evidence for these pinned model versions, not proof that the historical generation failure rate has disappeared across 27 cases. The original screen used a different prompt, transport and attempt budget; its scores remain unchanged.

The remaining smoke failures are decisions about **when and what to ask**. Qwen3 guessed an unresolved requirement; Coder asked about decisions already stated. None triggered the visible conformance checker, so the available repair allowance was not used. More retries alone would not fix these accepted decisions. Correct JSON and a `resolved` receipt cannot stand in for useful completion.

Before further GPU screening, make the next development increment target the clarification decision explicitly: distinguish settled requirements from unresolved choices, require each question to identify the missing decision, and test the decision path offline. Keep held-out material and hidden execution feedback out of prompts. Do not hard-code these two case IDs, weaken expected behavior, count irrelevant questions as useful clarification, or start another prompt sweep automatically. A broader live rerun needs a new bounded hypothesis and reviewable validation plan. The current cycle authorizes no further model calls.

## Custody and limits

Run ID: `j2-smoke-2-20261221-v1`. The complete output directory contains 16 files, including both identical screen/checkpoint archives, raw attempts, runtime/model digests, logs and driver receipt. It was uploaded to the owner-only Drive store, independently downloaded and restored before hidden scoring. Scoring used only the two smoke cases from the restored archive. The private recovery record includes locators, source and control checkpoints, exact commands, the four-attempt ledger and independent review. Raw outputs and private locators remain outside Git.

| Object | SHA-256 | Verification |
| --- | --- | --- |
| Screen/checkpoint ZIP | `8694055a3ea3738d7b3c4a46b7c97eaac5409692301e54ec876ad09691c66756` | Exact revision/settings, two distinct cases per model, four requests and four complete responses |
| Raw output package | `34ee1cb20c9e60382b23094060d2688c2e48ddf8cbb42385e88c3df83251e730` | Owner-only permissions; independent download and 16-file restore |
| Scored evidence package | `9f889491f631f42de09b4d7d94652971007b9fe95b952c794ad2c9e104532551` | Owner-only permissions; independent 10-file restore, scored report equality checked |

The scorer's question-presence limitation is disclosed rather than silently changed. No human label, golden output, hidden test or historical score was revised. Two known development cases cannot establish generalization, a quality uplift, production savings or a safety-gate pass. The missing reserve and historical direct-pilot receipts remain unresolved. The owner has no new credential, label or spending action for this completed cycle; PR merges remain Joel's responsibility.

The scheduled follow-up was disabled after completion. The evidence and report remain available for owner review in PR #69.
