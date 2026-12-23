# J2 smoke 4: stop expansion, revise offline

Neither model passes the preregistered [fully specified implementation smoke](j2-smoke4-plan.md). **Stop this cycle without expansion or a quality retry.** Keep the explicit intake gate as a tested workflow capability; revise generation and repair offline before proposing another GPU experiment.

The private Kaggle version 1 completed. Its exact source, prompt/schema 1.2.0, three requests, model identities, settings and all eight native attempts were verified. The unchanged frozen verifier and an independent reviewer agreed. No scoring or gate correction was needed.

## Measured result

| Model | Answered engineering probes | Unchanged dev implementation control | Attempts / repairs | Advances |
| --- | --- | --- | --- | --- |
| Qwen3 8B | 2/2 | 0/1 | 4 / 1 | No |
| Qwen2.5-Coder 14B | 1/2 | 0/1 | 4 / 1 | No |

The two engineering probes are synthetic workflow evidence, not human golden labels. The control is J2-P001. Do not pool these denominators into a benchmark accuracy score.

All eight attempts ended normally with complete, finite, schema-valid JSON and preserved native bytes. There were no empty, clipped or mixed replies, missing completions, or transport failures. Both allowed repairs were consumed and neither corrected its failure. Qwen3 made four implementation attempts and no clarification attempts; Coder made three implementation attempts and one clarification attempt. Final cases comprise Qwen3's two accepted implementations and one rejected implementation, and Coder's one accepted implementation, one rejected implementation and one unnecessary clarification.

| Model / case | Final outcome and failure evidence |
| --- | --- |
| Qwen3 / J2-E001 | Correct first-element implementation, grounded in the supplied selection; both frozen engineering checks pass. |
| Qwen3 / J2-E002 | Correct last-element implementation, grounded in the supplied selection; both frozen engineering checks pass. |
| Qwen3 / J2-P001 | Both attempts return a leading hyphen for the existing visible example: expected `rock-roll`, got `-rock-roll`. Repair changes the code but leaves this bug. The runner rejects the final draft. |
| Coder / J2-E001 | Correct first-element implementation and decision evidence; both frozen engineering checks pass. |
| Coder / J2-E002 | Both attempts cite `/clarifications/0/answer`, which is absent; the supplied selection is at `/clarifications/0/chosen_alternative`. The model reply content is identical. The grounding checker rejects the final draft. |
| Coder / J2-P001 | Returns a question about consecutive separators instead of code, although the behavior and examples specify the result. Its witness includes a trailing-hyphen outcome explicitly forbidden by the specification. The structural decision checker accepts the question, but the unchanged implementation scorer correctly fails the case. |

Coder's question relevance assessment is attributed agent analysis, not a new label or an LLM benchmark score. P001 has no accepted final implementation from either model. The scorer's zero execution credit must not be described as eleven independently observed failing hidden tests.

## What this establishes

The intake workflow successfully carried the selected answer into generation, and Qwen3 implemented both contrasting choices. That is narrow evidence that the full intake-to-generation path works on these examples. It does not establish that the intake change caused a general quality improvement.

The remaining failures are distinct: ineffective code repair, ineffective correction of decision evidence, and unnecessary clarification despite explicit requirements. More tokens or a transport retry is not supported by these eight normal completions. The evidence checker catches an absent citation but does not certify that a question is semantically necessary or that quoted requirements were correctly implemented.

The next useful increment is offline: replay these captured failures as clearly attributed engineering regressions, test how repair feedback is used, and design a narrower implementation path for requests whose required choices the caller has explicitly settled. Consider deriving source references from application-owned intake records to reduce fragile model-generated pointers while preserving equivalent validation. Keep arbitrary-ambiguity detection and semantic correctness as separate unresolved capabilities. This is advice for a subsequent increment; this cycle changes no prompts, checks, labels or application code and starts no further GPU job.

## Provenance, custody and budget

Run source remains `45a5cfa25cee158d346d0baa57c863cfc8a8b727`, with temperature 0, 4,096 output tokens, one visible-checker repair and deferred hidden scoring. Provider readback confirmed private T4, version 1 and exact reviewed notebook source. Only J2-E001, J2-E002 and J2-P001 were scored. No 18-case expansion or infrastructure retry was submitted.

Ollama was `0.40.25`. Recorded model digests are Qwen3 `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41` and Coder `9ec8897f747e246e970bc5cfdda85d22f1123dc2e3d34978a010a75968716849`. Captured Node was `v22.23.4`; replay Node was `v24.22.3`. The frozen verifier handles that host version as provenance and requires every substantive replay field to match.

All 19 provider outputs/logs, provider source and retrieval receipts were uploaded to owner-only Drive and independently downloaded/restored before scoring: 24 files, outer SHA-256 `c63a18c2e182ad1d81034b67434a5d6beac1228b0340aad3b09980fd0162fd0e`. The original and restored inner smoke archives both hash to `2dae795f6fb6336d039f49906849f8f1bfb6f52212c88828d44fbfe6080785a2`. Parent and independent scoring outputs match exactly. The private recovery index retains locators, full native attempts, decisions, ledgers and analysis.

The driver reports 505.538 seconds including its setup, from December 23 08:49:57 to 08:58:22 UTC. Total provider runtime is not independently available, so the conservative 5,400-second smoke allocation remains debited. No further compute is authorized by this result. The bounded recommendation is complete before the December 24 deadline; scheduled follow-ups are disabled.

Missing reserve v1 and historical direct-pilot receipts remain separate limitations. This development smoke supports no promotion, generalization, safety-gate or cost-savings claim. No new owner action is required; the existing PR merge stack remains a later owner task.

The final analysis, native attempt ledger, report and disabled-schedule receipt were also independently downloaded/restored: 25 files, SHA-256 `f8349ae2e4d7090596ba4d8e22a51005e4aedeead352c694e5605d3864dea35b`. Running the restored verifier against restored raw evidence reproduced the same score JSON exactly.
