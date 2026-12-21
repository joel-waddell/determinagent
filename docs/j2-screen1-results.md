# J2 screen 1: recovered development results

On December 21, the completed Kaggle archive was downloaded, validated, backed up to an owner-only Google Drive folder, independently downloaded and restored, and scored with revision `5046b7f`. The original job ran December 19 on two Tesla T4 GPUs at source revision `0951d08bbc3fc7e43fc06d6a4719784b9ad01496`. No new GPU run was launched.

**No candidate meets the trial's 23/27 useful-completion requirement.** Qwen3 8B is the best observed small-model result at 6/27 (22.2%). Keep it as an investigation candidate only, not a promoted model. The paired hybrid comparison and challenge remain open.

| Model | Passed / 27 | Implementations / 18 | Clarifications / 9 | Final well-formed / 27 | Attempts, including repairs | Recorded p95 / case |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5-Coder 1.5B | 0 | 0 | 0 | 0 | 81 | 103 s |
| Qwen2.5-Coder 3B | 0 | 0 | 0 | 0 | 81 | 173 s |
| Qwen2.5-Coder 7B | 0 | 0 | 0 | 0 | 75 | 370 s |
| Qwen2.5-Coder 14B | 5 | 5 | 0 | 14 | 53 | 744 s |
| Qwen3 4B | 4 | 3 | 1 | 6 | 71 | 223 s |
| Qwen3 8B | 6 | 6 | 0 | 21 | 53 | 389 s |

The local scorer reproduces the archived summary's success rates. All 27 cases are development cases. Each run uses the same 18 implementation tasks and nine clarification cases. No exclusions were made. The screen allows up to three attempts; it is not the frozen three-way trial's one-repair comparison. The generated report's “First pass” column means well-formed on the first attempt, not first-attempt task success.

Malformed JSON and runaway generated text are visible in the archived failures. For example, the Coder runs' J2-P001 final replies have an unterminated code string after exhausting three attempts. That warrants a development-only investigation of output formatting, token limits and adapter behavior before spending quota on a repeat. It does not establish that changing those settings will fix semantic failures. Clarification handling is also weak: 8B and 14B pass none of the nine ask cases.

The archive reports zero sandbox violations, but many outputs never become valid artifacts. This is not a safety-gate pass. The sandbox metadata reports Node v22.23.4 with the permission flag and no network namespace. Routing was supplied by the screen, so its apparent 100% routing and zero routing time are not independent router measurements. Recorded zero dollar costs are not measured production economics. Latencies are historical case totals, including repairs, rather than current serving estimates.

## Recovery evidence

Run ID: `j2-screen-1-recovery-20261221`. The private recovery index contains Drive file and revision IDs, source hashes, exact commands and restore results. No raw model output, log, credential or private locator is committed here. Both newly created Drive objects have only the owner's permission, and both were downloaded independently into fresh workspace locations before integrity and restoration checks.

| Object | SHA-256 | Verification |
| --- | --- | --- |
| Original screen ZIP | `23abbc2a74262ce9f086742700476dc2ead755270ce93b69bc32085b6f01071e` | Six models, 27 expected distinct case IDs per model |
| Raw-evidence checkpoint v1 | `e0b77131541c0e279c5db57df8dff66f2bcc148ec57c2cb137cbb05b1e5c07a8` | Three files restored; original ZIP validator passed |
| Scored-evidence checkpoint v1 | `b31dc3dd7c53ee86edd134b878f6b17bcc7274238b5f81de3f186e1461a3a971` | Three files restored; report JSON matches generated report |

These checkpoints cover this J2 archive, its log, recovery manifest and derived reports only. They do not recover the missing v1 reserve or direct-pilot receipts, or back up every older local artifact. Keep those gaps visible in the [custody record](private-evidence.md). Preserve these Drive files as separate versions; do not overwrite them.

The follow-up [failure investigation](j2-failure-investigation.md) separates generation, clarification and implementation failures and records local fixes before any repeat run. Historical scores above remain unchanged.
