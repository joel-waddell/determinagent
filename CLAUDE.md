# Working on DeterminAgent

Start with [docs/HANDOFF.md](docs/HANDOFF.md). It has the current state, what is waiting on whom, the ordered next steps and the open decisions. Then read the part of [docs/program-of-work.md](docs/program-of-work.md) your task belongs to.

## How Joel wants the work run

- **Work autonomously through the plan.** Joel asked (2026-11-24) for agents to keep moving without check-ins. Contact him only for labelling batches, real decisions, model runs he has to start, and milestone results. When a choice is his, ask once with a recommendation and keep working on the recommended option.
- **Joel merges PRs.** Agent sessions have not had merge permission. Open a PR per increment, say the merge order when PRs depend on each other, and keep each one green.
- **Joel is the only domain expert and labeller.** Never fill in a label, a rubric verdict or a golden expected output as if it were his. Claude drafts *proposals* (the `proposed` and `proposal_note` fields, the draft columns of a workbook); only an import from his workbook sets `status: labelled`.
- **GPU runs.** Joel authorized private, free-quota screening for this feasibility program. Use Kaggle first, Colab only by exception. Check the [cloud handoff](docs/cloud-handoff.md) for limits and the current job before submitting. No paid compute or public notebooks.
- **Program targets change only by Joel's decision.** Amendments are written as *proposed* until he adopts them.

## Evaluation honesty

- Tune prompts and checks on **dev** cases only. Held-out cases (`split: heldout`) are never used to write a prompt, an expectation rule or an example.
- The R1 rules layer in `golden/v1/rules-first/` is frozen; `FROZEN.sha256` guards it and `eval.arms.load_rules` refuses a changed file.
- Blind workbooks (`rubric.py build --blind`) must not reveal which arm or model produced an output.
- Prompts are versioned under `src/determinagent/prompts/v1/`: the plain `<task>.md` file is the current version (its front matter says which), and a version a screen still needs is kept as `<task>@<version>.md`. Before changing a prompt that a screen or arm used, copy it to its `@version` file, then bump the version in the plain file.

## Code rules

- **Two cores, one spec.** JavaScript (`js/`) is the main core; the Python core (`src/determinagent/`) is kept alongside it, at Joel's request. Both read the same YAML profiles in `src/determinagent/spec/` and JSON Schemas in `src/determinagent/contracts/v1/`, and a parity test requires identical verdicts on every fixture in `tests/fixtures/`. A change to a checker goes into both cores in the same PR. The JavaScript checker (for J2) exists only in `js/`; Python calls it through Node.
- **Contracts are a v1.0 release candidate.** Until the 0.6 intake choice freezes them, only additive optional fields are allowed.
- **Scoring is deterministic.** No LLM judge in the gate.

## Before you push

```sh
pip install -e ".[dev]" && npm ci
ruff check . && ruff format --check .
pytest -q
npm run lint && npm test
```

CI runs the same on Python 3.11 and 3.13 and Node 20 and 22, plus the J2 verifier.

## Housekeeping per session

- Follow [private evidence custody](docs/private-evidence.md) before creating indispensable evaluation artifacts and before ending a session. Require a durable private backup and an independent restore check. Never commit the underlying evidence. Reserve v1 is unavailable. Do not regenerate it or alter its checksum.

- Add or update a row in [docs/loe-actuals.md](docs/loe-actuals.md). One agent session is one reviewed, committed increment.
- Update the README status table and [docs/HANDOFF.md](docs/HANDOFF.md) when the state changes.
- Workbooks and screen zips go in the project shared folder (`golden-set/`, `golden-set/screen-results/`), not in the repo. Joel's `RuleSpeak-Agent.md` ruleset stays out of the repo.
- Docs are written in plain, direct sentences, with numbers and the case ids behind each claim.
