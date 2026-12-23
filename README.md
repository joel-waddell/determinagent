# DeterminAgent

DeterminAgent routes structured requests to narrow, specialized small language models (SLMs) using deterministic logic, and improves itself offline from its own execution traces.

The full plan is in [docs/program-of-work.md](docs/program-of-work.md): five phases, each closed by a measurable exit gate. Effort is tracked in agent sessions in [docs/loe-actuals.md](docs/loe-actuals.md).

**Moving to Codex Cloud?** Start with the [cloud handoff](docs/cloud-handoff.md).

**Picking up the work?** Read [docs/HANDOFF.md](docs/HANDOFF.md) for the current state, what is waiting on whom and the next steps, and [CLAUDE.md](CLAUDE.md) for the working rules.

## Current priority

Follow the [30-day feasibility plan](docs/feasibility-30-days.md) and [decision scorecard](docs/feasibility-scorecard.md). Codex uses [subagent simulation](docs/subagent-runs.md) for the strong reference and escalation. No strong-model API key is required. Routine labelling is closed. The [local J2 and RuleSpeak demo](docs/trial-demo.md) supports offline review and scripted trials. Live candidate validation is due December 31, 2026. Decide whether to continue, pivot or stop on January 16, 2027.

## Status

| Phase | Workstream | State |
| --- | --- | --- |
| 0 Foundations | 0.1 Domain specification | RuleSpeak profile v0.2.0 after expert review |
| 0 Foundations | 0.2 Golden evaluation set | Design set; pilot of 60 labelled; 120 batch 2 agent assessments kept separately from the human benchmark ([docs](docs/golden-set.md)) |
| 0 Foundations | 0.3 Baselines and targets | Harness and gate built; model-free checker baseline measured ([docs](docs/evaluation.md)); [direct pilots](docs/phase0-reference.md) scored 21/27 J2 and 16/20 T2. [Three-way comparison](docs/comparison.md) tested offline. Live trial pending. [J2 reserve unavailable](docs/private-evidence.md) |
| 0 Foundations | 0.4 SLM strategy | Screens 1 to 9 and R1 on free Colab and Kaggle. Screen 11 dev presets ready for T1 and T2. [Agent review](docs/slm-strategy.md#agent-review-of-screens-6-through-10) complete for the five packets. Candidates: T1 Qwen3 14B, T2 and T3 Qwen3 8B. With Joel's rubric labels no task reaches 85% yet; T3 Gherkin has stalled at 60% (8B and 14B tie). J2 screen 1 submitted privately to Kaggle, [archive check](docs/cloud-handoff.md) ready, [backed up and scored](docs/j2-screen1-results.md): best Qwen3 8B 6/27; no candidate meets the trial target; [local failure fixes](docs/j2-failure-investigation.md) passed transport smoke checks but [failed behavioral advancement](docs/j2-smoke2-results.md); no full rerun; [offline clarification fix](docs/j2-clarification-offline.md) validated; [private smoke 3](docs/j2-smoke3-results.md) complete: neither model qualifies, expansion stopped; [explicit intake workflow](docs/j2-explicit-intake.md) validated offline; [fully specified smoke 4](docs/j2-smoke4-results.md) complete: answered probes partially pass, neither model qualifies; expansion stopped; [offline generation policy and repair](docs/j2-offline-generation.md) validated ([owner review](docs/owner-review-2026-12-21.md)) |
| 0 Foundations | 0.5 Fine-tuning readiness | Draft verdict per resource; final once the 0.4 screen is in ([docs](docs/finetune-readiness.md)) |
| 0 Foundations | 0.6 Intake UX design sprint | Users mapped, three concepts, two clickable mock-ups; user testing needs Joel ([docs](docs/intake-ux.md)) |
| 0 Foundations | 0.7 Contracts | v1.0 release candidate, including JavaScript J1–J3 and optional clarification history (proposed Amendment 4); freezes after 0.6 ([docs](docs/contracts.md)) |
| 0 Foundations | 0.1 Domain specification (JavaScript, tranche 1) | JS profile v0.1.0: ESLint rule set, defect taxonomy and checker ([docs](docs/domain/javascript.md)) |
| 0 Foundations | 0.2 to 0.4 JavaScript J2 (tranche 1) | J2 pilot of 27 cases, all labelled; scorer, runner and prompt hooks built ([docs](docs/golden-set.md#j2-javascript-generation-amendment-1)) |
| 0 Foundations | 0.8 Execution sandbox (JavaScript, tranche 1) | Built: isolated runner, limits, fixed clock and seed, escape suite ([docs](docs/sandbox.md)) |
| 0 Foundations | 0.9 Rules-first pipeline (Amendment 3, proposed) | [Combined R1](docs/rules-first-pipeline.md#combined-r1-results-from-the-labelling-agent) with agent judgments did not support the pipeline. C passed 25/60 against B at 32/60. No R2. |
| Alongside | E Service economics (Amendment 2, proposed) | Gherkin analysed: bundle only, free beta until the quality bar; template and ranked domain list ([docs](docs/economics/README.md)) |
| 1 to 4 | | Not started |

## The POC domains

Four tasks across three output formats. Each format has a deterministic conformance checker, so the SLM only does the semantic work. JavaScript J1 and J3 follow in tranche 2.

| Task | Input | Output | Deterministic check |
| --- | --- | --- | --- |
| RuleSpeak generation | Business intent | Rule statements | Template match, traced diagnostics, separate outcomes |
| RuleSpeak validation | Rule statements | Verdict and defects | Same checker, plus SLM for review and meaning findings |
| Gherkin requirements | User requirement | Feature with scenarios | Official Cucumber parser plus profile rules |
| JavaScript generation (J2) | Typed function spec | ES module exporting the function | Parser, ESLint profile and hidden tests in the sandbox |

Specs: [docs/domain/](docs/domain/README.md). Machine-readable profiles: [src/determinagent/spec/](src/determinagent/spec/).

## Two cores, one spec

The core is JavaScript (Node 20+), in [js/](js/). The original Python implementation in [src/determinagent/](src/determinagent/) is kept alongside it. Both read the same YAML profiles and run the same test fixtures in [tests/fixtures/](tests/fixtures/), and a parity test checks that they return identical JSON verdicts for every fixture. A change to either core that breaks agreement fails CI.

## Quick start

JavaScript:

```sh
npm install
npm test          # runs the parity test too if the Python core is installed
echo "Each order must have at least one line item." | npx determinagent check rulespeak
npx determinagent check gherkin path/to/requirement.feature
```

Python:

```sh
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
echo "Each order must have at least one line item." | determinagent check rulespeak
```

Both CLIs print the verdict as the same JSON and exit 0 when the input is conformant, 1 when it is not.

## Layout

```
docs/                     plan, domain specs, golden-set design, effort actuals
golden/v1/                golden evaluation set batches (YAML), J2 in j2-*.yaml, rubric labels in rubric/
tools/golden/             labelling workbook builder and importer, rubric labelling, J2 verifier
tools/colab/              run a screen on a Colab GPU from a terminal (docs/colab-runs.md)
config/gate.yaml          evaluation gate targets and tolerances
js/                       JavaScript core
  src/conformance/        deterministic checkers (the JavaScript checker lives only here)
  src/sandbox/            execution sandbox for model-written JavaScript (0.8)
  bin/                    CLIs: determinagent, js-sandbox
  test/                   tests, including the Python parity test
src/determinagent/        Python core
  spec/                   versioned conformance profiles (YAML), shared by both cores
  contracts/v1/           JSON Schema contracts, shared by both cores
  conformance/            deterministic checkers
  sandbox.py              calls the JS checker and sandbox through Node
  prompts/v1/             versioned task prompts, rendered from the profiles
  models.py               model adapters (Ollama/OpenAI-style, Claude)
  eval/                   scoring, gate, baselines and the model runner
tests/                    Python tests
  fixtures/               test cases shared by both cores
```
