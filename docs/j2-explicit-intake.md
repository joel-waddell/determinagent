# J2 explicit intake: offline workflow

The goal of this increment is a reproducible intake-to-generation interaction: a caller declares required choices, the demo asks before generation, selected answers reach the existing runner, and visible checks determine whether a draft can be returned. This is an offline engineering increment after the [failed clarification smoke](j2-smoke3-results.md). No GPU run or live model-quality improvement is part of it.

## What changed

The local demo accepts a separate `--intake-plan` JSON file. It leaves the v1 request contract, benchmark, prompt 1.2 and historical prompts unchanged. The plan contains at most two required questions, each with a stable ID and two to five distinct alternatives:

```json
{
  "version": "1.0",
  "questions": [
    {
      "id": "array-end",
      "text": "Which end of the array supplies the returned value?",
      "alternatives": ["First element", "Last element"]
    }
  ]
}
```

The caller or application author supplies this declaration. The gate does not discover choices from prose, golden IDs or expected outputs. With no plan, the existing demo behavior remains available. An empty plan declares no required choices; it does not certify completeness.

The shared JavaScript intake gate is called through a thin Python bridge. It binds each declared question's ID, exact text and ordered alternatives to standard request clarification history. An unanswered choice returns `clarify` before any model or delegation call, even when visible examples already exist. The CLI also defers connecting to a local model while a declared choice remains open.

A valid selection becomes `chosen_alternative` in the existing `clarifications` field. The behavior text is preserved. The next request gets a new ID and retains the prior request ID. A second required choice is asked on the next round. All prior answers count toward the existing two-round limit; any still-missing choice at that limit returns review. Duplicate answers, changed declarations and out-of-list selections are rejected. Different selections for the same declared choice return review instead of silently choosing one.

Once every declared choice is answered, the existing generation runner, decision checker, one-repair limit and JavaScript execution sandbox apply. Declared intake question IDs and offered alternatives are retained in demo results and follow-ups; model-provided alternatives are also preserved. Repeated answered questions cannot become a successful draft; failed or ineffective repairs remain unresolved. A model can still raise a different question within the remaining round budget.

The intake plan and request snapshots are frozen in each private receipt. CLI `--follow` inherits the previous plan and refuses a replacement plan argument. Reusing a run directory with changed input or settings fails. Direct Python callers must pass the same `intake_plan` to each `demo.run`; `follow_up` returns the standard request, not a new public envelope. These are local workflow consistency checks, not authentication of edited files.

## Run the offline demonstration

From the repository root, with development dependencies installed:

```sh
python tools/demo/j2_intake.py intake-first --choice first
python tools/demo/j2_intake.py intake-last --choice last
```

Use fresh run names. Each command exercises a synthetic array-selection request through missing choice, selected answer, prompt rendering, scripted generation and real visible execution tests. It reports zero calls before the answer, one scripted call after it and two passing execution tests. Choosing the other end changes both the selected answer and the checked example. All model replies are scripted engineering fixtures; these commands do not download a model, start a server or report benchmark performance.

Receipts are written under the ignored `screen-results/feasibility/demo/<run_id>/`, with separate `waiting` and `answered` directories. Inspect `intake.json`, `result.json` and the local request/reply packets to follow the choice into generation. Keep real user inputs private and follow the [custody policy](private-evidence.md).

For a real local request, the terminal sequence is:

```sh
python -m determinagent.demo my-intake --request request.json --intake-plan choices.json
python -m determinagent.demo my-answer --follow screen-results/feasibility/demo/my-intake/result.json
```

The follow-up shows the alternatives and requires an exact offered selection for declared choices. Revised visible examples are optional. Without a configured backend, a completed request remains explicitly unresolved. A later authorized local-model experiment can add `--ollama` to the answered invocation; this increment makes no such call.

## Validation and limits

Validation passed: **1,056 Python tests and 454 JavaScript tests**, with Python parity enabled and zero skips; Ruff, formatting and ESLint; and the J2 verifier with zero case problems. Independent review reran 42 focused Python and 12 JavaScript tests and found no blocker. Both manual scripted demonstrations passed their two visible execution tests.

Synthetic integration tests cover missing choices with existing examples, zero pre-answer calls, selected history in the actual prompt, visible sandbox checks, two sequential choices, the round cap, invalid and contradictory selections, stale declarations, immutable replay, repeated questions and ineffective repairs. CLI tests cover inherited plans, rejected plan replacement and delayed backend setup. The fixtures are separate from all golden labels and hidden tests.

Only explicitly conflicting selections are detected. The gate cannot determine whether a declaration is exhaustive, whether an answer contradicts arbitrary behavior prose, or whether generated code honors every requirement beyond the available checks. A negative-control test deliberately retains that boundary. A ready intake is permission to attempt generation, not a semantic correctness certificate. The decision protocol remains experimental after smoke 3; no prompt or candidate was promoted.

The two-round limit is frozen for this trial in both the declared-choice gate and `config/trial.json`; revise them together if that policy changes.

The next possible GPU experiment would isolate implementation of fully specified requests under a new bounded plan. This offline result alone does not authorize or require another model-quality run. The December 31 demo and January 16 investment decision remain separate milestones; real-user intake observations still remain to be done.

## Private receipt checkpoint

On December 23, the scripted demo receipts and exact source snapshot were uploaded to owner-only Drive and independently downloaded/restored: 29 files, SHA-256 `c6cd62700f75daa69b509ca0d0c1619d404b3899effea742a5362cea2d0e3bcf`. Both restored modules reproduced their passing visible execution tests. The private manifest records source hashes, provenance, the initial dependency-install interruption and successful rerun; no live model evidence is claimed. The run-directory labels contain `20261222`, but their manifests and actual execution timestamps are December 23. Private locators remain outside Git.
