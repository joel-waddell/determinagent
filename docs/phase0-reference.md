# Development reference, 19 December 2026

Start from `codex/cloud-handoff` at `d75c06ec6c7aafbe34ec233ca15dae2519241d3d` (#61 after #52–56, #58 and #59). The strategy and training drafts (#57 and #60) are outside this trial. Python 3.13.5 and Node 22.22.0 passed both suites, parity and the verifier. The dry runs selected 27, 47 and 47 cases.

## Reserve

**Unavailable in the current workspace.** This section describes the original verification only. See the [recovery record and proposed blinded replacement](private-evidence.md). The pinned digest is unchanged.

Before opening results, Codex checked one additional edge input per implementation against the existing contract, examples, hidden inputs and reference solution. The nine original clarification controls retain their labels. These are stronger checks on the same 27 tasks. Keep the inputs private and out of development, routing and repair. The [verifier](../src/determinagent/eval/challenge.py) pins both SHA-256 digests with LF endings. Run from the repository root.

```sh
python -m determinagent.eval.challenge screen-results/feasibility/reserve-v1.yaml
```

The expected count is 18 edges and 9 controls. Keep a verified private backup outside the workspace. If absent, recover that exact file before claiming a challenge result. Do not regenerate it after seeing errors. No candidate has been scored on the reserve.

## Direct simulation

The [worker protocol](subagent-runs.md) and its nine cost assumptions are frozen for this trial. Each request went to a new Codex worker without parent history. No quota interruption occurred. Dispatch and collection ran roughly 07:17–07:22 UTC including coordination. Host sampling, reasoning, exact model version, tokens, provider latency and dollar cost are unknown. No provider API calls. Both pending lists were empty at scoring. All outputs passed visible checks on their first attempt. Neither run exercised routing.

| Run ID under ignored `screen-results/feasibility/` | Prompt | Calls | Pilot result | Excluding previous smoke task |
| --- | --- | --- | --- | --- |
| `ref-js_generation-1219` | v1/1.0.0 | 27 | 21/27 | 20/26 without J2-P001 |
| `ref-rulespeak_validation-1219` | v1/1.1.0 | 20 | 16/20 | 15/19 without T2-P001 |

J2 passed 18/18 implementations with no scored sandbox violations and 3/9 clarification controls. J2-P007, P008, P009, P014, P015 and P017 supplied code when a question was expected. The scorer checks that a question exists and no module is returned. It does not judge the question's substance.

T2 used only the labelled human development pilot. T2-P007 and P015 returned undetermined instead of needs_revision. T2-P008 and P017 flagged conforming statements. Defect counts were 8 true positives, 2 false positives and 0 false negatives (80% precision and 100% recall). No batch 2 agent files were used.

Each directory holds the command and revision in `origin.txt`, ordered hashes in `manifest.json`, requests, replies, receipts, records and summary. Replay the recorded command on the original revision. Keep these pilot results separate from any fresh paired trial.

At the original pilot handoff, the private Kaggle job status was unknown. See [current status](HANDOFF.md) before acting. Follow the [runbook](cloud-handoff.md) before submitting anything. No retry or Colab switch was made.
