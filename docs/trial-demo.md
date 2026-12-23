# Local review demo

Run from the checkout root after activating Python 3.13 and Node 22 and installing the [development dependencies](cloud-handoff.md). Use non-sensitive examples. This terminal app stores private inputs and receipts under the ignored `screen-results/feasibility/demo/<run_id>/`. Keep that directory private. The credential filter recognizes common patterns only. It cannot reliably sanitize arbitrary text or raw worker files.

## Review a statement

```sh
python -m determinagent.demo first-review --review
```

Choose `t2`. Try “Purchase orders over 5000 dollars should be approved by finance.” The checker flags the modal with RS-KW-002. The reviewer must decide if approval is required. Try “A shipment must be insured and must be tracked.” under a second ID to see RS-KW-003. Check both obligations before accepting a rewrite.

Choose accept, correct or decline. A correction gets its own form check. Inspect `export.json` for the original request, evidence, open question if any, policy, trace and reviewer decision. A conforming rewrite can still lose an obligation. No decision changes a golden label or certifies meaning. The default uses only the deterministic checker. With a selected local candidate, add `--ollama "$TAG"` for a proposed form verdict and questions.

## Try function generation

For declared required choices, use the [offline intake-to-generation workflow](j2-explicit-intake.md). It pauses before inference, preserves exact selections in typed history and keeps the plan across follow-ups. The two scripted demonstration commands exercise the real runner and sandbox without a model server.

```sh
python -m determinagent.demo example --fixture draft
python -m determinagent.demo retry --fixture repair
python -m determinagent.demo fallback --fixture escalate --delegate
```

The local responses here are scripted. The third command queues a **real worker request** after two invalid replies. The Codex controller follows the [worker protocol](subagent-runs.md) with the printed packet, then repeats the command. Allow one fresh attempt. At a declared deadline use the [timeout marker](comparison.md) in `exchange/`. Without an active controller omit `--delegate` for an explicit unresolved result. To test failure, refusal and timeout offline run `pytest -q tests/test_demo.py`.

For a custom request use `python -m determinagent.demo custom`. Choose `j2`, enter the name, parameter array, return type, behavior and visible examples. Alternatively pass `--request path/to/request.json` with a v1 request. Only J2 and single-statement T2 without a separate intent are supported. J2 requires a visible example before execution in this demo. Leave examples blank to exercise a question. Continue with a new ID.

```sh
python -m determinagent.demo next --follow screen-results/feasibility/demo/custom/result.json
```

A follow-up keeps the prior ID and answered questions. For T2 supply the full revised statement. The [trial policy](../config/trial.json) stops for review if ambiguity remains after two answers. A complete J2 request needs an installed local candidate via `--ollama "$TAG"`. No download or server starts automatically. The first invocation records the local digest. Collaborators should use the selected screen candidate once measured. Missing backend, failed checks or unavailable escalation cannot return a successful draft.

The JS router validates the typed request and records the rule before inference. Replay the decision without loading a model by passing a JSON array of requests to `node js/bin/trial-route.js` on stdin. The Python runner uses the JS sandbox for visible checks. Only schema and visible evidence drive one repair. A worker receives the original request, never the local answer or hidden tests. The receipt records local elapsed time for the finishing invocation, excluding worker wait. Unknown provider costs, tokens and service latency stay unknown. Use a new ID for changed settings. Only the separate [comparison](comparison.md) runs independent scoring.

## December 19 checks

- `tests/test_demo.py::test_replay_routes` replayed each decision twice with zero model calls. J2 27/27, T2 human development pilot 20/20, malformed 3/3 and valid out-of-scope 1/1. These test the declared task and payload, not inference of intent from untyped prose.
- Under `demo/`, `draft-01` and `repair-01` passed both visible examples after one and two scripted attempts respectively. `escalation-01` used two scripted failures and one fresh isolated Codex answer. Both visible tests passed without a reported violation. `question-01` requested an example and `answer-01` retained the answer and reported the missing local candidate. `review-01` and `review-02` exercised correction and decline. These were operator checks, not user observations.
- Under `screen-results/feasibility/protocol-smoke-dec19/trial/` a separate synthetic doubling function exercised the three-way implementation from #63. Independent fresh direct and escalation workers passed both examples and an extra zero input. Scripted invalid local replies forced escalation. The pending list emptied and offline replay reproduced the ledger and all nine scenarios. No trial metric, small-model result or challenge score follows from this exercise.
- Only trusted demo inputs were used. The cloud machine reported Node permissions without an OS network namespace. Do not use this demo as a service for arbitrary submissions.

## Facilitator sheet for the two-person observation

Use the same five development statements from `golden/v1/pilot.yaml` for both participants. Show only the statement, never a reference, ID, other participant's decision or screen result. Each person sees each item once. Present in the order below. This pairs difficulty by statement and balances which person starts with assistance.

| Order | Facilitator ID | Participant A | Participant B |
| --- | --- | --- | --- |
| 1 | T2-P004 | Manual | Assisted |
| 2 | T2-P006 | Assisted | Manual |
| 3 | T2-P009 | Manual | Assisted |
| 4 | T2-P010 | Assisted | Manual |
| 5 | T2-P016 | Manual | Assisted |

Ask for the statement's form (conforms, needs revision or undetermined), any defect and the next review action. Give both people the same profile instructions and no answer feedback. In the assisted condition prefill the terminal checker with the statement and show its findings. Start timing when the statement is visible. Stop at the final form decision. Record a pseudonymous participant ID, item, condition, elapsed seconds, form, missed defect, override, review action and whether the trace helped. Keep the notes private.

After both sessions compare form with the tracked human pilot only. Report correct counts out of five by condition, misses on revision cases, disagreements and critical errors individually. Compare paired time only for items correct in both conditions, giving the denominator. Include wrong and unresolved decisions in the accuracy report. Describe the trace comments and any information lost in a correction. Two people and five statements are exploratory. No participant has been observed yet.
