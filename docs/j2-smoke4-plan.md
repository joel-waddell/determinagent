# J2 smoke 4: implement fully specified requests

**Completed December 23:** [results and diagnosis](j2-smoke4-results.md). Neither model qualifies; expansion and retries are stopped. The frozen plan and historical dispatch checkpoints below remain the preregistration record.

Joel authorized a small private GPU smoke after the [explicit-intake offline increment](j2-explicit-intake.md). Deliver an evidence-backed proceed, revise or stop recommendation by **December 24, 2026 at 10:30 UTC**. A negative result or a documented external blocker is a valid completion. This cycle tests implementation after declared choices have been answered; it does not test discovery of arbitrary ambiguity.

## Frozen experiment

Source pin: `45a5cfa25cee158d346d0baa57c863cfc8a8b727`, the tested PR #71 revision. Later documentation commits do not change the run pin. Full validation passed 1,056 Python and 454 JavaScript tests, parity, lint and J2 verification; all four CI jobs passed. Keep prompt and reply schema `v1/1.2.0` unchanged.

Use Qwen3 8B and Qwen2.5-Coder 14B, temperature zero, 4,096 output tokens and at most one repair per case. Capture actual model digests, Ollama and sandbox/runtime versions. Tags alone do not prove identical weights across experiments.

| ID | Request and evidence scope |
| --- | --- |
| J2-E001 | Existing synthetic `pickValue` engineering example, caller selects **First element** through the actual intake/follow-up path |
| J2-E002 | The same engineering example, caller selects **Last element** |
| J2-P001 | Unchanged development implementation control, including its existing scorer expectations |

The two engineering requests keep the same neutral visible example, a one-element array returning its element. The exact selected answer is their only semantic difference. Their already-authored multi-element check is retained only in the owner-side scorer. Preserve before/after intake receipts showing zero calls before selection and readiness after it. Do not send scorer data or reference implementations to the model or repair loop. Freeze separate generation and scorer manifests and their hashes before dispatch.

These engineering probes are not new human labels, golden cases or an independent challenge. Report their two outcomes separately from the single unchanged development control. Passing this small, known task does not estimate production accuracy or prove that typed intake caused an improvement.

## Runtime and dispatch limits

Private free-quota Kaggle T4 notebook: `joelwaddell/determinagent-j2-smoke-4`. Resolve the authenticated owner and inspect current versions/status before dispatch. Smoke 3 and older jobs remain historical evidence. Never duplicate a queued, running or unknown submission, overwrite evidence, resume automatically or overlap another executor.

The total notebook runtime cap is **four hours**: smoke 90 minutes, one expansion 120 minutes and at most one infrastructure retry 30 minutes. The smoke wrapper stops within 85 minutes and the provider limit is 90 minutes. Include setup and downloads. Reserve/debit the full allocation if actual provider runtime is unknown. Do not spend spare time on a model-quality retry, and do not start a job that cannot fit the remaining allocation and calendar deadline. No paid or public fallback.

## Advancement, separately for each model

1. Verify exact source, prompt/schema, inputs, case/model identities, sampling settings, attempt limits and runtime/model provenance. Reconcile each full native request and terminal response/error with its record, including decisions and token counts. Reconstruct repair feedback from visible checks only.
2. Any empty answer, truncation, mixed code/questions, malformed/nonfinite JSON, schema-invalid reply or missing completion evidence on **any attempt** disqualifies expansion. Ordinary visible-checker repair may qualify within the one-repair budget; retain and report both attempts.
3. Require all three final replies to implement, return no questions, pass the current decision checker and pass every frozen execution check. Report engineering probes **out of two** and unchanged development control **out of one**, with failure/repair counts. Do not pool them into a benchmark score.
4. Before scoring, upload all raw outputs, partials, logs, requests, decisions and provenance to owner-only Drive; independently download, verify and restore them. Score only restored bytes. Preserve the original verifier and an explicitly reviewed correction if a tooling defect appears. Distinguish captured host provenance from local replay host versions while retaining substantive output comparisons.
5. If neither model qualifies, stop expansion and diagnose. If any qualifies, run only qualifying models once on the **existing 18 implementation development cases**, with identical frozen settings and one repair. The selection is `split: dev` and `expected.behavior: draft`; exclude the nine clarification cases. Preserve/restore all expansion evidence before scoring. No third stage or quality retry is authorized.

The expansion is an implementation-only development measurement, not the original 27-case gate. The missing reserve and historical direct-pilot receipts remain separate limitations. No promotion, generalization, safety-gate pass or cost-savings claim follows from this cycle. No labels, domains, prompts, tests or program targets change.

## Recovery and follow-ups

Private state lives under the ignored `screen-results/feasibility/j2-smoke4-20261223/` and immutable owner-only Drive checkpoints. Generation/scorer manifests, notebook source, full capture wrapper, verifier, actual dispatch versions and receipts stay in those checkpoints. Raw outputs and private locators do not belong in Git. A private backup and independent restore are required before dispatch and before scoring.

Subagents prepare the cases/job and independently review the gate; the parent coordinates custody and the sole dispatch. Existing merge order remains Joel's responsibility and is not a run blocker. This documentation increment follows PR #71.

Follow-ups are saved every two hours from December 23 at 10:30 UTC through the December 24 deadline, 13 checks total. Check current provider state rather than inferring it from a previous receipt. Report only material blockers, decisions or measured final findings. At completion or deadline, disable the schedule and stop any still-active cycle job with a supported cancellation operation, preserving owner assets and partial outputs.

## Current checkpoint

Independent case, notebook and verifier review passed before dispatch. The source checkpoint was uploaded to owner-only Drive, independently downloaded and restored (42 files), then its capture check and verifier positive/17-negative suite passed again. Source archive SHA-256: `1e960bcb80619dad9ca9a8632e511cac603f300e4eebf5eff439a984e65c3818`. The private recovery index contains its locator.

Reviewed notebook SHA-256: `777cb4d35b2bbc7f6486d275124daa99bc7aa4e411d8baa5a7702ed4931b3997`. The capture wrapper preserves original native bytes, including HTTP error bodies. A predispatch error-body replay bug was corrected and regression-tested; the pinned application source and model settings are unchanged. No live quality result is available yet.

Smoke 4 version 1 was submitted exactly once at **2026-12-23 08:29:10 UTC**. Provider readback at **08:29:37 UTC** showed **QUEUED**, private, T4, and exact reviewed notebook cell source. The full 5,400-second smoke allocation is reserved. This is a dispatch snapshot, not a current status assertion; check the provider before acting. No output has been scored and no expansion has been submitted. No new owner credential, label or spending action is needed.

The immutable dispatch control package was also independently downloaded/restored (12 files), with exact receipt, state, verifier and provider source checked. Control archive SHA-256: `ea88e2a0033f84f1946b6f15c5b6b3d01869c68ca5b77616d30fa365baf49de1`. The owner-only recovery index and follow-up instructions contain both locators. Restore source first, then overlay control; the latter supersedes the predispatch snapshot.
