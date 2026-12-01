# Running screens without the browser

A model screen used to be run by hand: open the notebook in Colab, pick a T4, edit the settings cell (or merge a PR that changes it), Run all, wait, download the zip and upload it. The steps now live in one module, and the Colab CLI runs it from a terminal, so a screen needs no clicks and no notebook-settings PR.

| Piece | What it does |
| --- | --- |
| [`determinagent.eval.screen`](../src/determinagent/eval/screen.py) | `run`: the notebook's steps as one command, with the presets (`r1`, `screen-10`, `screen-j2-1`). `score`: deterministic scoring of a zip. The notebook calls it too, so both paths give the same zip. |
| [`tools/colab/run_screen.py`](../tools/colab/run_screen.py) | Runs on a computer signed in to the Colab CLI. Starts a T4, sends the remote script, streams the output, fetches the zip, stops the VM and scores the zip. |
| [`tools/colab/colab_screen.py`](../tools/colab/colab_screen.py) | Runs on the Colab VM: clones the branch, installs it and calls `screen run --setup`. Adapted from Joel's parameterized wrapper. |

## One-time setup

The Colab CLI runs on Linux and macOS and needs Python 3.12 or later.

```sh
uv tool install google-colab-cli    # or: pip install google-colab-cli
colab usage                         # opens the Google sign-in the first time, then shows compute units
```

The sign-in is kept in the CLI's keyring on that computer. No token goes into the repo, the project or a chat. The hosted Colab MCP server with a bearer token is not used for this, because it needs a token in a config file.

## Running a screen

From the repository on that computer:

```sh
python tools/colab/run_screen.py --screen r1
python tools/colab/run_screen.py --screen screen-j2-1 --models qwen3:4b --limit 3      # smoke test
python tools/colab/run_screen.py --screen r1 --branch claude/some-branch               # a PR before it merges
python tools/colab/run_screen.py --screen r1 --models qwen3:14b --arms B,C             # override a preset
python tools/colab/run_screen.py --screen t1-14b --golden golden/v1/batch2.yaml \
    --tasks rulespeak_generation --models qwen3:14b                                    # a screen with no preset
```

Results go to `screen-results/<screen>/` (ignored by git): the zip, `runs/`, `colab.log`, `status.json` and `report.md`. The exit code is 0 when every model and arm finished.

**GPU.** T4 by default, as with the notebook: every model in the screening set fits its 16 GB. `--gpu L4` or `A100` is faster but uses compute units much faster. The driver prints `colab usage` before it starts. Whether a CLI T4 counts against the free tier or against compute units depends on the account, so check the balance after the first run.

**Resume.** Each case is appended to `runs/<stem>.jsonl.partial` as it finishes, each run file is written when its model or arm finishes, and the zip is rewritten after every case. If the VM stops, the driver fetches what finished (when the VM is still reachable). Running the same command again uploads those files to a new VM, which starts at the next case. The notebook resumes the same way on Run all.

**The zip** holds what it held before (one JSONL run file per model and arm, `summary.csv`, and `sandbox-info.json` for J2), plus `screen-manifest.json` with the settings, commit, GPU and times. Scoring tools read only the `.jsonl` files, so older tools still work.

## Scoring

```sh
python -m determinagent.eval.screen score screen-results/r1/determinagent-r1.zip
```

This is the part with deterministic checks, so it needs no one. Every run file is scored against the golden cases, the J2 sandbox and the rubric labels already in `golden/v1/rubric`. The report gives success, first-pass success, rubric success and unjudged outputs per run and split. For R1, each pair of arms gets an exact McNemar test, on deterministic success and, once every output is judged, on rubric success.

Labelling stays with Joel. An output that passes the checks but has no rubric label is reported as unjudged and counts as failing until it is labelled. Those outputs go through `tools/golden/rubric.py draft` and the labelling workbook as before. A model can't produce the labels, because the labels are the reference the models are judged against.
