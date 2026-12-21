# Resume DeterminAgent in Codex Cloud

**Start on `codex/cloud-handoff` in `joel-waddell/determinagent`.** On 18 December 2026, main was still at 0951d08. The handoff branch includes the unmerged feasibility work through 92ca699 and the Kaggle setup fix. No merge is required to start. This document records the transfer point. Always check remote state before acting.

## First ten minutes

**Read the [evidence custody record](private-evidence.md) first.** The v1 reserve cannot be recovered from the current files. Do not generate another v1. Never rely on an ignored workspace directory as the sole copy of evaluation evidence.

1. Read `AGENTS.md`, `CLAUDE.md`, [HANDOFF](HANDOFF.md), the [30-day plan](feasibility-30-days.md), [scorecard](feasibility-scorecard.md) and [delegation protocol](subagent-runs.md). Inspect the selected environment, Git remotes, current branch, working tree and open PRs. Confirm `src/determinagent/eval/delegate.py` exists. Avoid overwriting any edits.
2. If the session started on main, fetch `git fetch origin codex/cloud-handoff` and use `git switch -c codex/cloud-execution FETCH_HEAD` in a clean checkout. If already on the handoff branch, create a new feature branch from that tip. If the stack has merged, verify the files on current main and branch there instead. With no remote, use the GitHub connector to locate the branch or the transfer bundle described below.
3. **Check the existing J2 experiment before submitting anything.** Do not duplicate a queued or running version. If access is missing, continue offline work immediately and report the precise missing connection once.
4. Verify the development environment and check the recorded reserve status before studying model failures. See the [reserved challenge and pilots](phase0-reference.md) and [three-way comparison](comparison.md) on the follow-up branches before starting a new trial. See the plan for acceptance criteria. Use the cloud workspace for development, not Joel's PC.

## Existing GPU job

Joel authorized autonomous private notebook submissions, monitoring, free GPU usage, retries, checkpoint management and retrieval during the feasibility program. Prefer Kaggle exclusively while it has capacity. Use Colab only if Kaggle capacity is insufficient and Colab is reasonably available. No paid compute, public notebooks, disclosed credentials or deletion of existing user assets. This is permission to operate, not a credential.

The Kaggle notebook slug is `determinagent-screen-j2-1`. Resolve the owner from the authenticated account. Version 1 failed before model execution because zstd was absent. Version 2 added an explicit apt index refresh, zstd install and version check before setup. It was observed running on transfer day. Both targeted public Git commit `0951d08bbc3fc7e43fc06d6a4719784b9ad01496`. Do not infer completion or scores from this snapshot.

Use Kaggle CLI 2.2.5 with `six`, which worked locally. Make the private Kaggle credential available to the **running agent** through an approved credential mechanism such as a protected runtime `KAGGLE_API_TOKEN`. A setup-only credential may disappear before the task. Never echo the token, copy it into setup files, or send it to workers. Verify access with the client. Preserve TLS verification and the environment's network controls. The CLI contacts `api.kaggle.com`. Downloads may need additional storage hosts. Allow only required destinations.

```bash
set -euo pipefail
jobs="$(kaggle kernels list --mine --csv --page-size 100)"
job="$(printf '%s\n' "$jobs" | awk -F, '$1 ~ /\/determinagent-screen-j2-1$/ {print $1}')"
[[ -n "$job" && "$job" != *$'\n'* ]] || { echo 'Resolve the existing notebook before proceeding'; exit 1; }
kaggle kernels status "$job"
```

- **Running or queued** — continue the comparison tooling. Recheck at milestones during an active session. Do not assume a cloud session stays alive indefinitely.
- **Complete** — run the commands below after activating the environment. Validate the archive before using results. Check the manifest's commit, status and requested models, six complete JSONL files with the same 27 distinct IDs each, and no missing models or partial runs. A successful notebook can still contain a stopped screen. Preserve the original version before retrying.
- **Error or stopped** — retrieve the log and any partial output in a new ignored folder. Pull that private version using `kaggle kernels pull "$job" -p "$dir/source" -m`. Inspect the cause and verify private settings before a bounded retry. For time limits, attach the previous output as input and use the notebook's built-in resume. Never start over on an unknown status. Keep logs and raw results out of Git.

```bash
set -euo pipefail
dir="screen-results/feasibility/j2-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$dir"
kaggle kernels output "$job" -p "$dir"
archive="$dir/determinagent-screen-j2-1.zip"
python -m zipfile -t "$archive"
python -m determinagent.eval.j2_archive "$archive" | tee "$dir/verified.json"
# Complete the private archive backup and independent restore check before scoring.
python -m determinagent.eval.screen score "$archive" | tee "$dir/score.md"
```

The archive check on `codex/phase0-validation` expects the original commit, exact preset, six model identities and the 27 pilot IDs in each run. Keep the SHA-256 receipt with the ZIP. Rejected answers count as records. A stopped run or mismatched archive needs investigation before scoring. This validates internal consistency, not the identity of the uploader.

## Fallback if GitHub is unavailable

If Joel attached the optional source ZIP, locate its extracted `determinagent.bundle`. From a clean workspace, set `bundle` to that absolute file path, then run the following. Verify the checksum against the transfer note first. This clone has a file remote. Do not push to it. Restore the GitHub remote only after verifying the repository and access. When no write connection exists, save a patch and test summary for Joel.

```bash
git clone -b codex/cloud-handoff "$bundle" determinagent-cloud
cd determinagent-cloud
git switch -c codex/cloud-execution
git status --short --branch
```

## Rebuild from a clean Linux workspace

Target Python 3.13 and Node 22. Use the managed setup phase for dependencies if runtime network access is restricted. Never run setup scripts from an unreviewed branch with credentials in scope.

```bash
set -euo pipefail
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
npm ci
python -m pip install 'kaggle==2.2.5' six
export DETERMINAGENT_PYTHON="$PWD/.venv/bin/python" DETERMINAGENT_REQUIRE_SANDBOX=1
python -m determinagent.eval.screen run --screen screen-j2-1 --dry-run
python -m determinagent.eval.screen run --screen screen-11-t2 --dry-run
python -m determinagent.eval.screen run --screen screen-11-t1 --dry-run
ruff check .
ruff format --check .
pytest -q
npm run lint
npm test
python tools/golden/j2_verify.py golden/v1/j2-pilot.yaml
```

The dry runs should select 27, 47 and 47 cases. Keep Kaggle tooling in a separate environment if package versions conflict. If Kaggle is unreachable, omit its installation and continue the offline suite. Use the tracked notebook on the tested branch for screen 11. Main at transfer time did not include those presets. Pin the tested revision and record it before dispatch.

## State boundaries

- Joel owns merges. The stack is #52 → #53 → #54 → #55 → #56 → #58 → #59 → this handoff. Check GitHub for rebases or merged changes. PR #50 is a separate draft-label branch. Review #57 (strategy) and #60 (T2 fine-tuning) for overlap before integration. Do not let either silently expand the accepted trial or replace its schedule.
- No strong-model API or paid budget. Use fresh context-free Codex workers if supported. Check availability before promising delegation. If unavailable, test with fixtures, label simulations clearly and leave the actual comparison pending. No synthetic stand-ins for missing measurements.
- All 452 delegated assessments are complete. No further routine labelling, R2, prompt rounds for Gherkin or fine-tuning. Human and agent series stay separate. The 20/40 screen 6 T3 14B result completes the optional comparison.
- Local ignored workbooks, agent label YAML, archived runs, smoke receipts, tokens and virtual environments are absent from Git. Aggregate results are in [SLM strategy](slm-strategy.md). New J2 work can proceed from tracked cases. For T2, use the tracked human pilot and report draft references separately. Do not claim that local agent labels were loaded without the private files. The optional source bundle contains Git history only. Never publish private evidence.
- Record sanitized progress in the scorecard and handoff, link the branch or PR and record where any private run can be recovered before the session ends. Keep the Dec 31 demo and Jan 16 decision date. Continue independent work when blocked.
