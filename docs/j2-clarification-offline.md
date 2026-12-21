# J2 clarification: offline increment, December 21

The offline goal is complete: repair the lost-answer path, add a bounded clarification decision check, preserve historical protocols, and validate the change before another GPU run. Prompt 1.2.0 and its internal reply schema are a new candidate. **No live model-quality improvement is claimed and no GPU job was submitted.** The [smoke 2 failures](j2-smoke2-results.md) remain the measured baseline.

## Concrete fixes

J2 previously rendered only `payload.spec`. Caller-supplied `clarifications` reached the typed request but disappeared from the prompt. The new prompt includes both free-text answers and chosen alternatives, in their original order, as user data. The demo now preserves this typed history instead of appending it to the behavior prose. Exact normalized repetitions of nonblank answered questions are rejected; blank answers do not falsely close a question. This is an independently reproducible engineering fix.

The current internal model reply requires `decision` alongside `code`, `assumptions` and `questions`. A decision states `implement` or `clarify`, with short settled/open topics and exact source quotations. Each open topic maps to one question and contains a JSON call plus different proposed outcomes for its alternatives. These are observable claims for checking and review, not private reasoning. Neither the witness nor generated code runs during decision validation.

The JavaScript checker, also called by Python, rejects:

- invented or disallowed source references, missing quotations, and a topic declared both settled and open;
- code returned with an open decision, incomplete question mappings, duplicate alternatives, and identical proposed outcomes;
- questions already answered in the visible history, and witness inputs uniquely settled by a visible example;
- invalid witness arity, nonfinite JSON, malformed collections and oversized records.

Conflicting visible examples retain their conflicting outcomes instead of being treated as settled. JSON comparison treats `1` and `1.0` alike while keeping `true` distinct from `1`. Witness object keys are not rewritten by RuleSpeak cleanup. The same bounded repair budget applies; failures enter ordinary checker feedback before code execution. Valid decision records remain in per-attempt diagnostics and the evaluation record. Public request/response contracts stay unchanged.

Prompt 1.2 asks the model to read settled requirements and answers before proposing questions, distinguish implementation choices from missing behavior, and identify concrete alternative outcomes. The record is limited to five decision items in total and 8,000 characters. More output structure can affect small-model reliability and token use; that remains a live-smoke question.

## Compatibility and validation

The exact prompt 1.1.0 bytes are preserved beside 1.0.0. `reply_schema(task, prompt_version)` binds the reply schema to the rendered version; explicit `prompt_variant="1.0.0"` or `"1.1.0"` in the Python runner retains the three-field historical protocol. Unknown versions fail before model calls. Existing screen resume checks reject records from a different prompt version. Old scored response records remain readable. Private smoke tooling pinned to the old revision must continue using that revision or explicitly select its historical schema.

Historical golden reply fixtures are explicitly exercised under 1.1.0. New 1.2 checks use synthetic engineering fixtures, including settled and unresolved decisions, grounded repairs, contradictory replies, fabricated citations, repeated answers, numeric/boolean distinctions and conflicting examples. These fixtures create no human labels. Sentinel tests verify that expected behaviors, reference outputs and hidden tests never enter prompts or repair feedback.

Validation passed: 1,027 Python tests; 442 JavaScript tests with Python parity enabled and no skips; Ruff, formatting and ESLint; and the J2 verifier with zero cases reporting problems. The 17 focused JavaScript decision tests and 24 Python runner/history tests passed independent review. Packaging checks confirmed the wheel contains the exact shared schema and prompt files, and an actual packed/extracted npm package imports its root and checker exports and runs the CLI. Review caught and corrected the npm schema omission, unsupported constraint citations and whitespace-only answers incorrectly closing questions.

Golden files, public contracts and hidden tests are unchanged. The increment uses one JavaScript J2 checker with a Python bridge, avoiding separate decision implementations that could drift.

## What remains unproven

Quotation grounding and consistency do **not** prove that a model found every ambiguity, that a quoted sentence settles a choice, or that proposed outcomes are plausible. Witness values are checked for JSON form and argument count, not complete JSDoc type semantics. Exact normalized question matching does not detect all paraphrases. Negative-control tests deliberately demonstrate that a semantically unsupported but structurally consistent claim can still pass. The unchanged task scorer still checks question presence; relevance review remains a separate disclosed gate.

Consequently, rejecting an old three-field reply under 1.2 is protocol migration, not evidence that the earlier Qwen3 or Coder mistakes are fixed. No golden case ID, hidden expectation or reference output is a runtime decision rule.

**Next gate:** a fresh, small private smoke of the new prompt/schema with the existing token and one-repair bounds, complete attempt capture, verified private custody, and separate implementation/clarification relevance results. Freeze its revision and settings first. Expand only after that gate passes. This completed offline goal did not launch or schedule that experiment and does not justify a full 27-case run yet. Joel retains merge ownership; no new label, credential or spending action is needed.
