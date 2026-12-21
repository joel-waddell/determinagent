# Private evidence and J2 challenge custody

## Recovery record, 19 December 2026

**J2 reserve v1 is unavailable.** PR #62 reported that it verified 18 extra inputs and nine clarification controls. The original file is absent from this session. Its published SHA-256 remains `3996484ac474da34a974ab8ad1536f341e8a989c4147ca35e1d1599facf57963`. No input was reconstructed, no checksum was changed and no candidate was scored against the reserve.

The desktop transfer predates creation. The available Cloud workspace, project archives, shared files, Git objects including fetched PR heads, GitHub releases and Actions artifacts yielded no match. The PR #62 workflow cached npm dependencies only. The PR description records aggregate checks. This session cannot open the originating workspace or its transcript. No private Kaggle dataset was listed. The direct pilot receipts are also absent here. Preserve the [historical report](phase0-reference.md) as reported evidence. It cannot be independently replayed from this checkout.

If a copy surfaces, retain the original bytes, compare its raw digest and run the existing [verifier](phase0-reference.md#reserve) in a private scorer environment. The verifier normalizes CRLF. Record any difference from the raw hash and investigate it before use. Never accept a near match, retype examples from memory or change the pin. Without verified recovery or an approved new challenge, report pilot results only. The challenge gate stays unassessed and cannot support a continue decision.

## Proposed independent replacement, pending approval

A fresh agent without parent context independently reviewed the design using only the task counts, prior exposure and arm structure. It produced no test data. The proposed challenge author and reviewer must be new agents.

1. **Preregister a distinct v2.** Before authoring, freeze the 27 pilot IDs, eligibility rules below, route policy, prompts, candidate revisions, attempt budgets, metric thresholds and exclusion rules. Preserve the exposure history of the original pilots. Never designate a reconstruction as v1. If v1 later reappears, report it separately without selecting whichever suite favors a candidate.
2. **Isolate the author.** Use a fresh Codex agent with no parent history in a separate workspace containing only shuffled, opaque task IDs, public specifications, visible examples, the language contract and a fixed output schema. No checkout, network, hidden tests, reference code, candidate outputs, model names, error summaries or trial traces. Keep the mapping with a separate custodian. A context reset in a shared checkout alone is insufficient. Record who had access and the packet digest.
3. **Collect once.** For each spec ask for three ordered boundary inputs with expected outcomes and contract citations, or a precise explanation of an unresolved choice. No executable test snippets. The author never receives feedback about candidate behavior. Freeze the complete submission before unblinding task types. Neither the author nor the reviewer can relabel a task. Escalate material specification conflicts to Joel. These proposals create no new human labels.
4. **Validate blind to candidates.** A separate reviewer checks the proposals against the written contract before consulting the reference. The custodian then excludes duplicates of visible or hidden calls, ill-typed inputs and ambiguous expectations. Verify the first eligible proposal per implementation in the existing sandbox against the frozen reference on both CI Node versions. Preserve rejection reasons and stop on an unexplained conflict. If any of 18 tasks lacks a verified new input, leave the challenge incomplete. Retain all nine original clarification controls. Never drop a difficult case or hand-pick tests after scoring.
5. **Seal before scoring.** Lock a new immutable manifest and separate v2 digest with the pilot hash, reviewer disposition, version and date. Complete the backup drill below. Lock all paired submissions before revealing any score. Use isolated runs with equal visible information and counterbalance arm order where the execution schedule allows. Record any fixed order and resource contention. Score the same frozen final outputs of all three arms in isolation. No challenge input, outcome or feedback enters a prompt, retry, routing decision or model selection. Keep 27 paired units. Count timeouts, improper abstentions and unresolved outputs as failures. Withhold incomplete runs. Report implementations and clarifications separately, including unnecessary questions. Use hybrid versus direct as primary and small-only as descriptive. Report wins, ties, losses, discordant IDs and task-level uncertainty. Do not infer equivalence from low power or inflate the denominator with repeats. Require the same safety, structure, cost and quality gates on both suites, including at least 23/27 and a deficit of at most one case versus direct. This is a post-exposure robustness check on known tasks. It cannot establish independent task generalization.

## Required before ending a session

The custodian owns recovery. Before starting an irreplaceable run or authoring a challenge, verify write and read access to an owner-controlled, durable private store outside the task filesystem. Never use the public source repository, unlisted links, public CI artifacts, shared model inputs or an agent's memory. Isolate sealed material from model jobs and developers. If the destination is unavailable, defer creation of indispensable new evidence, continue independent work and record the storage blocker. Preserve any existing files.

- Back up each sealed challenge separately, including the complete author packet, mapping, approvals and validation record. Include original screen archives, checkpoints, selection and run manifests, request packets, worker answers, receipts, route decisions, scoring configuration, ledgers, summaries and exact commands for runs. Keep human and agent series separate. Use immutable versions per checkpoint. Preserve old versions.
- Stage only the intended files after checking for credentials, signed URLs and unintended personal data. Keep authentication and upload state outside the source. No links or hidden files. The packaging tool checks names and integrity, not the suitability of the contents. It does not encrypt or upload. Use a private store with encryption and access control.
- With Python activated, set `source` to one reviewed directory or file and `archive` to a fresh ZIP outside it. Run the following.

```sh
python -m determinagent.eval.evidence pack "$source" "$archive"
```

- Keep the printed archive SHA-256 independent of the uploaded object. Confirm the destination owner and private visibility, upload, then retrieve the exact version into a fresh location. Set `download` to the retrieved ZIP, `digest` to the original SHA-256 and `restore` to a nonexistent private directory. Run the following.

```sh
python -m determinagent.eval.evidence verify "$download" "$digest" --restore "$restore"
```

- Rerun the artifact-specific verifier or offline replay from the restored copy. Record the private locator, version, archive and source hashes, file count, revision, UTC time and restore outcome in the owner's private recovery index. Record only a sanitized run ID, digest and recovery status in the handoff. A local ZIP, successful upload or an ignored directory alone is insufficient. Do not mark a run recoverable until an independent download and restore pass.

## J2 screen recovery, December 21

The [J2 screen 1 report](j2-screen1-results.md) records verified owner-only Drive backups and independent restores for the raw archive and scored report. Run ID `j2-screen-1-recovery-20261221`. Both packages restored three files; the restored raw archive passed the six-model validator. The private recovery index retains file IDs, revisions and commands. This closes custody for this screen only; reserve v1 and the original direct-pilot receipts remain unavailable.
