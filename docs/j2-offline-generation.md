# J2 generation policy and repair: offline increment

The [smoke 4 failures](j2-smoke4-results.md) exposed three separate problems: a repair that left the visible code error unchanged, a repeated citation to an absent field, and an unnecessary clarification on a fully specified implementation request. This increment makes the generation policy explicit, constrains citations to actual request fields, and supplies concrete visible repair evidence. It does not establish that a live model will produce better code.

## Caller policy through the full workflow

The existing separate intake plan now accepts optional `generation_mode`, either `auto` or `implement`. Omission means `auto`. Example for a caller who has explicitly decided the request should proceed to implementation:

```json
{
  "version": "1.0",
  "generation_mode": "implement",
  "questions": [
    {
      "id": "array-end",
      "text": "Which end of the array supplies the returned value?",
      "alternatives": ["First element", "Last element"]
    }
  ]
}
```

Use the existing `--intake-plan` and `--follow` CLI workflow from [explicit intake](j2-explicit-intake.md). A follow-up inherits the entire plan, including generation mode. Direct Python callers must continue to pass the retained plan to `demo.run`.

The declared-choice gate still runs before any model or delegation call. Required unanswered choices and missing visible examples still pause the workflow. An empty questions list does not imply implementation mode or semantic completeness. In `auto`, a valid new clarification remains available. In `implement`, the caller requests a module: a reply containing questions, open decisions or clarification mode fails validation and uses the same existing one-repair budget. If it still fails, the demo returns unresolved rather than exporting code or presenting the model's question as a successful result. An explicitly requested delegation retains the same policy and existing escalation limit.

This is caller policy, not an ambiguity detector or a proof that arbitrary prose is consistent. A caller can incorrectly declare an incomplete request ready for implementation. The model and available tests still have limits. Persistent inability to provide a valid implementation remains a failed result; the system does not manufacture code, strip questions or silently reinterpret an answer.

## Request-bound citations and visible repair evidence

Current J2 prompt/reply protocol is **1.3.0**. An application-built catalog lists only the allowed, actually present, nonblank visible text fields and their values. Each request's native reply schema restricts source paths to that catalog. For typed selections, `chosen_alternative` appears while an absent `answer` field does not. The existing exact-quote and decision-consistency checker still applies. Neither a source path nor a quote is silently corrected, and a valid citation does not prove semantic correctness.

Repair feedback retains the checker problems and adds structured evidence from visible examples that already ran: the failing example's arguments, expected return or exception, and the observed report. It also supplies the valid source paths and requested generation mode. Hidden tests, reference solutions, expected labels and scores do not enter a prompt or repair. No new execution is performed merely to produce feedback for a schema-invalid reply.

Attempt diagnostics record the actual problems, whether the reply repeats the prior reply, and repeated problems. The request and reply receipts retain full contents. These diagnostics make ineffective repairs auditable; they do not turn an unchanged failure into a pass or increase the repair allowance.

## Replay and compatibility

The exact 1.2.0 prompt is archived alongside 1.0.0 and 1.1.0. Selecting an archived prompt retains its corresponding reply schema and historical feedback behavior. Implementation mode is supported only by current 1.3.0. Public request/response contracts, golden labels, benchmarks and the JavaScript grounding checker are unchanged.

Comparison attempt receipts now bind the case, generation mode, repair budget, adapter, rendered prompt and actual request-bound reply schema. Reusing a run with changed settings fails before inference. Old nonempty directories without this attempt identity must be retained as historical evidence; use a fresh directory for the new workflow. Do not use the current branch to reinterpret a historical GPU archive: retain its pinned source and original verifier.

## Validation goal and limits

Completion requires positive and negative scripted tests through intake, selected-answer history, generation, repair, the real JavaScript sandbox, escalation packets and final handoff; exact private smoke 4 response replay; independent review; full Python/JavaScript/parity/lint/J2 checks; and an owner-only checkpoint independently downloaded and restored. Scripted fixes demonstrate the workflow, not small-model improvement. Exact historical response replay is identified as replay under new controls, never a new inference or revised benchmark score.

No GPU job, model API call, new label/domain, hidden-test change, reserve reconstruction or merge is part of this increment. A later GPU experiment needs a fresh frozen plan and a verifier that understands 1.3.0's request-bound schema, generation policy and repair evidence. Preserve the same protocol/quality distinction and separate engineering from development-control outcomes. The missing reserve and original direct-pilot receipts remain limitations.

Validation passed: **1,093 Python tests and 455 JavaScript tests**, including parity with zero skips; Ruff, formatting and ESLint; and the J2 verifier with zero case problems. Independent review ran 55 focused Python and 13 JavaScript intake tests and found no application-code blocker.

Private replay retains all eight original native attempts. Six recorded-content case replays produce three drafts and three unresolved results; the failures are not reclassified as model successes. Three separate workflows, each using a captured first reply and an explicitly scripted corrective reply, produce checked drafts. Across these nine workflows there are 15 scripted calls: 11 uses of captured contents, three scripted corrections, and one explicitly synthetic repetition of Coder’s single P001 reply. There are zero live model calls.

The portable replay verifies source hashes and binds its imported package to the selected checkout. It consumes copied private source evidence and writes new receipts to a fresh directory. Private checkpoint custody is completed before this increment is handed off.

## Private checkpoint

The tested source snapshot, full replay receipts, preserved native inputs, validation logs and independent review were uploaded to owner-only Drive and independently downloaded/restored: **150 files**, SHA-256 `66d9c4028561152a3c03d304940b769275a3beb5cd9807d28b19ac4edfae08b4`. The restored harness and native inputs reproduced the same six recorded-content outcomes and three scripted corrective drafts, with matching source/import bindings and zero live calls. The private recovery index retains the locator and receipt.
