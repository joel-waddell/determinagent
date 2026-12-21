# J2 failure investigation, December 21

The low scores combine generation failures, missed ambiguity and real implementation errors. They are not evidence that every model is intrinsically unable to solve these tasks. The archived screen's score remains unchanged: best 6/27, no candidate promoted. All investigated J2 cases are development cases. No held-out labels or hidden test results were inserted into a prompt or retry.

## Saved evidence

The source is the privately backed-up archive with SHA-256 `23abbc2a74262ce9f086742700476dc2ead755270ce93b69bc32085b6f01071e`. Reproduce the failure inventory without model calls:

```sh
python tools/golden/j2_diagnose.py PATH_TO_ORIGINAL_SCREEN_ZIP
```

| Model | Invalid JSON/schema | Empty final answer (subset) | Unterminated JSON string (subset) | Model/server errors | Resolved by runner |
| --- | ---: | ---: | ---: | ---: | ---: |
| Coder 1.5B | 27 | 0 | 27 | 0 | 0 |
| Coder 3B | 27 | 0 | 27 | 0 | 0 |
| Coder 7B | 24 | 0 | 24 | 3 | 0 |
| Coder 14B | 13 | 0 | 13 | 0 | 14 |
| Qwen3 4B | 21 | 21 | 0 | 0 | 6 |
| Qwen3 8B | 4 | 3 | 1 | 0 | 21 |

Qwen3 8B additionally has two visible-example failures (P005, P011), so its row totals 27 only after including those two. “Resolved” means the runner accepted a final artifact, not that hidden tests or the expected behavior passed.

**Output exhaustion dominates the Coder failures.** All 91 unterminated Coder cases consumed exactly 12,288 output tokens over three attempts, consistent with the configured 4,096-token ceiling on every attempt. Their saved excerpts expand the code string with explanations, test harnesses or repeated text. The prompt mentions a schema but only names `code` in its response instruction; it does not spell out the required `assumptions` and `questions` fields. The repair path replays the complete failed answer and all previous repairs, reinforcing repeated output and growing context. This is strong evidence for truncation, but the historical records discarded finish reasons, so they cannot attribute every generation decision to a backend cause.

**Empty Qwen3 answers need transport visibility.** The 4B run saved empty final answer text on 21 cases; 15 cases used the full aggregate token allowance. The 8B run has three empty final answers. Reasoning consuming the budget or being placed in a separate server field is plausible. The old OpenAI-compatible adapter requested no explicit non-thinking mode, and the records retained neither finish reasons nor per-attempt answer sizes. Do not describe the reasoning hypothesis as proven or reinterpret missing answers as successful code.

**Clarification is a separate failure.** 8B passes none of nine ask cases; 14B also passes none. 8B's P010, P019 and P022 contain both a module and questions. The runner previously accepted these even though the prompt requires an empty module when asking. P019 is an ask case; P010 and P022 already state relevant decisions, illustrating unnecessary questions too. Replaying the stored modules and questions through the new check rejects all three before execution. This is a verified guard improvement, not a task-success gain or an automatic repair of the model's business interpretation.

**Well-formed code still fails semantics.** Re-executing 8B's accepted development modules reproduced failures on P006 (safe-integer monetary rounding), P010 (leap-day and month/day age calculations), P012 (invalid punctuation), P022 (prototype-name and missing grouping keys), P023 (empty paths, null values and inherited properties), and P027 (code-unit versus locale string ordering). These six cases account for all six accepted implementation outputs that fail hidden tests. The existing test suite catches them. Do not weaken tests, patch outputs from golden references, or feed hidden-test messages back to the model.

Coder 7B's P019, P022 and P026 are HTTP 500 failures. The archive does not establish their server-side cause; increasing the time limit or retrying all six models would not be a justified fix.

## Changes verified locally

1. J2 Ollama calls now use `/api/chat`, with the reply schema in `format`, `stream: false`, `think: false`, the existing temperature and the existing 4,096-token allowance. Other tasks keep their previous OpenAI-compatible path; explicitly selected OpenAI-compatible adapters remain available. Tests inspect the request and token/stop-reason mapping, reject malformed or unfinished server responses, and ensure reasoning text is not substituted for the answer. Native J2 calls reject ambiguous `DETERMINAGENT_EXTRA_BODY` overrides instead of silently ignoring them. Actual Ollama/model compatibility still needs a live smoke check.
2. The runner records each completed attempt's stop reason, token counts, answer length, truncation flag and problem count. A length-limited completion is not accepted even if its prefix happens to be parseable JSON. Its repair starts from the original visible request plus concise feedback, without replaying the truncated answer. Attempts and token costs still accumulate. Tests cover repair and exhaustion without expanding the retry budget.
3. J2 rejects code plus questions, and blank question text, before executing a module. Scripted repair tests and replay of the three archived mixed replies verify this behavior.
4. Prompt 1.1.0 names the full response shape, requires mutually exclusive draft/ask behavior, says not to ask about settled decisions, and excludes test harnesses and explanatory repetition from code. The original 1.0.0 prompt is preserved byte-for-byte in its versioned file. These instructions are hypotheses for improving future generation, not measured gains.
5. J2 resume refuses files from an earlier prompt version before writing a manifest, pulling models or making calls. Completed and partial-file tests cover this boundary. A separate dev-only `screen-j2-2` preset narrows the next investigation to 8B and Coder 14B. The original archive and scorer references remain intact.

## Before another full run

No GPU job or live model call was launched for this investigation. The next step is a small private smoke check on the tested revision, in a new run directory, keeping the existing free-quota limits. It uses P001 (implementation) and P002 (clarification), one repair maximum and both proposed models:

```sh
python -m determinagent.eval.screen run --screen screen-j2-2 --limit 2 --retries 1 --dry-run
```

The dry run selects two dev cases and prompt `v1/1.1.0`; it consumes no GPU quota. Only remove `--dry-run` when the local fixes and private runtime are ready. Verify the native request is supported, finish reasons are present, neither case produces clipped JSON or a mixed code/question output, and both expected behaviors pass. Stop and inspect any failure before committing to the full 27-case screen. Preserve every attempt, back up and restore the new archive, and compare using identical attempt budgets. A smoke pass is not model promotion.

The fixes do not establish the three required useful-quality improvements. The guard and retry behavior are verified engineering changes; model quality and cost effects remain unmeasured. The missing reserve remains a separate gate.

## Owner status

Kaggle access and verified private Drive custody are complete. PR #68 is merged into `codex/private-evidence`; `main` is still `0951d08`, and earlier dependent PRs remain open. No new credential, label batch or spending decision is needed for these local fixes. Completing the existing merge stack remains an owner action. Real-user introductions and a decision about a replacement challenge are later program dependencies, not blockers for this investigation.

Validation: 1,002 Python tests and 425 JavaScript tests passed, with Ruff, formatting, ESLint and parity. The J2 verifier reported zero cases with problems. The archived three-case replay and two-case dry run passed their stated assertions. Live server compatibility, quality uplift and modeled cost improvement remain unmeasured.
