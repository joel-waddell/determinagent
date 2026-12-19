# Run the three-way development comparison

This command exercises a fixed fallback policy for J2 or T2. The task is supplied, so it cannot measure task routing. Run from the repository root on a clean, committed revision with Python and Node activated. The offline tests need neither Ollama nor live workers.

```sh
pytest -q tests/test_comparison.py
```

The fixtures script both sides of the exchange, including a hidden failure, an unsuccessful repair, a successful escalation, a failed escalation, a timeout and a changed receipt. They check counts and paired outcomes. They provide no model evidence.

## Live run

First follow the [cloud handoff](cloud-handoff.md) and select a small model from development screening. Use an installed local Ollama tag with a version. The command checks its digest on loopback port 11434. It does not install models, launch a service, call a strong-model API or submit a GPU job. The original screen uses a different repair limit and lacks the required raw receipts. Do not substitute its records for these arms.

Set `TAG` to the selected tag. Run once for each task, using a unique run ID. Keep the command, ID and revision unchanged for each resume.

```sh
python -m determinagent.eval.comparison js_generation j2-trial-01 --ollama "$TAG"
python -m determinagent.eval.comparison rulespeak_validation t2-trial-01 --ollama "$TAG"
```

The [original reserve is unavailable](private-evidence.md). Run pilot comparisons without it and leave the challenge result unknown. Only after verified recovery, for the frozen J2 comparison, include `--reserve screen-results/feasibility/reserve-v1.yaml` from the start. The [reserve](phase0-reference.md) runs against the same final outputs and adds no independent cases. Keep the smoke exposures J2-P001 and T2-P001 visible. T2 covers the 20 human pilot development cases only. Do not combine this series with draft or agent references.

1. The controller creates `screen-results/feasibility/<run_id>/`. The manifest binds the revision, ordered case and rendered prompt hashes, reply schema, local model and sampling settings, worker protocol, policy, reserve and price grid. A changed manifest requires a new ID.
2. Small-only and hybrid make separate local calls. Each gets at most one repair from visible feedback. The hybrid escalates only if the response remains unresolved, including a model error. The controller freezes these decisions in `routes.json` before scoring. A wrong but valid answer stays on its original route.
3. Read `pending.json`. Each entry is a relative stem. Follow the [fresh worker protocol](subagent-runs.md) for each stem, using its `.request.json` and `.reply.txt` files. Use opaque paths and separate workers even when two packets have the same hash. Rerun the same command. Direct workers get one visible repair. Escalation gets one attempt on the original input.
4. At a declared deadline only, record a missing worker as a failure by writing `{"request":"<hash>","status":"timeout"}` to its `.timeout.json` instead of a reply. Retain the deadline in the run notes. Do not manufacture replies or replace failed calls. If interrupted during a local call without a saved answer, preserve the directory and start a new trial.
5. Require an empty pending list, successful exit, a ledger and a summary. Replay a completed run on the original revision without inference by replacing `--ollama "$TAG"` with `--replay`. Replays are checks on recorded evidence. Never count them as fresh measurements.

## Read the results

The arm directories retain request packets, raw adapter answers, receipts and records. Hybrid retains its local stage in `hybrid/small.json`. Treat all of these as private. `ledger.json` holds one row per task input with the route, call counts, first and final success, final validity, checks, reasons, small-model runtime and modeled units. First success requires final success without a repair or escalation, since only visible failures trigger another call.

`summary.json` separates draft and clarification groups, reports hybrid wins and losses against direct and gives the nine [scenario ratios](subagent-runs.md#evidence-and-cost) in the same order as the ledger's unit arrays. The escalation ceiling is the largest whole count within 30%, capped at the task count. A null ceiling means no feasible count or no direct denominator. Report E/D separately. Small-model p95 covers successful timing collection across the local stage and stays unknown if any timing is missing.

Final sandbox violations are scorer results. Review blocked attempts and silent errors separately before a safety verdict. Hidden tests, the reserved inputs and reference outcomes never select a repair or escalation. Worker latency, tokens, actual provider spend and end-to-end routing accuracy remain unknown. No production gate or investment decision runs here.
