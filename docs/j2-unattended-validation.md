# Bounded J2 validation, December 21–23

Joel authorized an attainable unattended goal and subagent delegation on December 21. Deliver an evidence-backed **proceed, revise or stop** recommendation by December 23, 2026 at 15:30 UTC. A negative result or a documented external blocker is a valid outcome. This does not change the January 16 investment deadline or promise an 85% score.

## Frozen scope and budget

- Test revision `bb1dfae26aa6b5dd47caef272c111f94c8b2b964` from PR #69. Later documentation commits do not change the model-run pin.
- Smoke: `screen-j2-2`, J2-P001 implementation and J2-P002 clarification, Qwen3 8B and Qwen2.5-Coder 14B, prompt `v1/1.1.0`, 4,096 output tokens and at most one repair per case. Use a fresh directory.
- Only models passing **both** expected behaviors and the protocol checks below may enter one full 27-case development evaluation with the same settings and repair budget. Never rerun a model-quality failure in this cycle.
- Total notebook runtime allocation: four hours maximum. Smoke 90 minutes (wrapper stops after 85); full evaluation 120 minutes; at most one infrastructure retry 30 minutes. Include setup and model downloads. If elapsed runtime is unknown, debit the full allocation. Provider queue time does not consume runtime, but the calendar deadline still applies.
- Private, free-quota Kaggle only. No paid compute, public notebooks, new labels, domain expansion, hidden-test feedback, weakened tests, reserve reconstruction, duplicate jobs or merges. Keep partial and failed outputs.

The independent reviewer passed 98 focused adapter, runner and screen tests, and confirmed the dry run selects two dev cases and prompt 1.1.0. No live compatibility or quality gain is established by these checks. The implementation's earlier full checks passed 1,002 Python and 425 JavaScript tests, lint, formatting, parity and the J2 verifier.

## Evidence and advance gate

The private wrapper must retain every native request and response, including failed attempts, with model identity, timestamps and errors. Capture Ollama version and model digests. Do not log credentials or environment dumps. Defer the screen runner's automatic hidden scoring until after backup; visible example checks remain enabled during generation.

1. Verify the notebook version, code pin, preset, prompt, model identities, case IDs, retries, token limit and completion state. Confirm records are unique and raw attempt counts reconcile with attempt diagnostics.
2. Inspect every attempt for nonempty finish reasons, empty answers, truncation and mixed code/questions. Any such failure prevents that model advancing in this cycle, even if a later repair succeeds. Preserve diagnostics and the final behavior separately.
3. Stage only intended files, upload an immutable package to the already verified owner-only Drive folder, independently download it and verify/restore it using `determinagent.eval.evidence`. Keep locators and recovery receipts private. Repeat for scored reports. Do not call a local ZIP or upload alone recoverable.
4. Score restored smoke records against **only** J2-P001 and J2-P002. The normal whole-pilot score command would count the other 25 as missing. The old `j2_archive` verifier is pinned to historical screen 1 and cannot validate this smoke unchanged.
5. Require P001 implementation success and P002 clarification success for each advancing model, with complete protocol evidence. Report implementation and clarification counts separately. A smoke pass permits a larger dev evaluation; it is not promotion or independent generalization evidence.

The unavailable reserve and historical direct-pilot receipts remain separate limitations. No outcome here closes those gates or proves measured cost savings.

## Resume and accountability

The parent coordinates dispatch and state changes; subagents prepare execution and independently review evidence. Before every submission, resolve the authenticated Kaggle owner and check all active DeterminAgent versions. Unknown, queued or running status prevents another submission. Do not overwrite or resubmit the historical completed `determinagent-screen-j2-1`.

The new private notebook is `determinagent-j2-smoke-2`. Staging and recovery files belong in the ignored `screen-results/feasibility/unattended-j2-20261221/`; the private Drive checkpoint also holds the exact wrapper, notebook and recovery manifest. Never copy private traces to this repository.

The current-thread goal is active. A separate follow-up was confirmed saved for six-hour checks from December 21 at 21:00 UTC through December 23 at 15:00 UTC (eight scheduled checks). A readback confirmed the follow-up inherits the selected DeterminAgent Cloud environment; a saved schedule is not proof of a successful future execution. Recover from GitHub and the private checkpoint if the workspace is replaced. Do not overlap a running goal executor. On completion or deadline, disable the follow-up and mark the goal complete. Report only a new material blocker, owner decision or final measured result.

Every dispatch receipt must record the notebook/version, tested revision, UTC submission time, allocated and measured runtime, checkpoint digest and next action. Summarize sanitized changes in this document and the handoff. Joel retains merge ownership; the existing merge stack is not a prerequisite for the pinned private experiment. No new credential, label batch or spending decision is currently needed.

## Current checkpoint

Private smoke version 1 was submitted once on December 21 at 15:36 UTC and read back as QUEUED. Provider metadata confirms private T4 settings; downloaded notebook sources match the reviewed notebook. The 90-minute smoke allocation is reserved; elapsed runtime is not yet known.

The exact dispatch source package was independently downloaded from owner-only Drive and restored (nine files), SHA-256 `c7a988fefd4e7d5eddc79cd02b90bdd224185e7cf743e31e6b8cf09fa0b786c8`. The independently reviewed wrapper retains raw attempts and defers hidden scoring. The private dispatch receipt and filtered scoring checklist identify the exact version and next steps. Model results remain pending. The historical completed screen is unchanged. Check status before any further submission.
