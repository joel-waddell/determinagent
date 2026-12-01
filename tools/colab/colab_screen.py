#!/usr/bin/env -S colab run --gpu T4 --timeout 0
"""The Colab side of a screen run: clone the repo, install it, run determinagent.eval.screen.

This file runs inside a Colab VM's kernel. It is sent there by the Colab CLI
(https://github.com/googlecolab/google-colab-cli), never run locally:

  # Usually through the driver, which keeps the zip and resumes across VMs:
  python tools/colab/run_screen.py --screen r1

  # Or by hand, on a fresh T4 that is released at the end (the zip goes with it,
  # so this is only useful with --keep and a `colab download` after):
  colab run --gpu T4 --timeout 0 --keep -s determinagent-r1 tools/colab/colab_screen.py --screen r1

Arguments other than the options below go to `python -m determinagent.eval.screen run`
(--screen, --models, --arms, --tasks, --golden, --limit, --dry-run). `colab exec`
cannot pass arguments, so the driver sends all of them, these options included, as a
JSON list in DETERMINAGENT_SCREEN_ARGS; when that is set, sys.argv (the kernel's) is ignored.

Resume: run files the driver uploaded to /content/resume/ are copied into runs/
first, and runs/ itself survives on a kept VM, so a re-run only does what is left.
The outcome goes to /content/determinagent-<screen>.status.json for the driver.

Adapted from Joel's parameterized wrapper: T4 instead of A100 (free tier, and the
default set fits a 16 GB T4), the screen module as the entrypoint, and output
streamed line by line, since a child process's output does not reach the CLI otherwise.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = "https://github.com/joel-waddell/determinagent.git"


def run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> int:
    """Run a command and stream its output into the kernel's, line by line."""
    print(f"+ {' '.join(cmd)}", flush=True)
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    for line in p.stdout or []:
        print(line, end="", flush=True)
    code = p.wait()
    if check and code:
        raise SystemExit(f"command failed with exit code {code}: {' '.join(cmd)}")
    return code


def ensure_repo(repo: str, branch: str, repo_dir: Path) -> None:
    if not (repo_dir / ".git").exists():
        run(["git", "clone", "-q", "--branch", branch, repo, str(repo_dir)])
    else:
        # A kept VM: update in place. runs/ is untracked, so it survives.
        run(["git", "fetch", "-q", "origin", branch], cwd=repo_dir)
        run(["git", "checkout", "-q", "-B", branch, "FETCH_HEAD"], cwd=repo_dir)
    run(["git", "log", "--oneline", "-1"], cwd=repo_dir)


def parse() -> tuple[argparse.Namespace, list[str]]:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--branch", default="main", help="branch to run (a PR's branch before it merges)")
    ap.add_argument("--workdir", default="/content/determinagent")
    ap.add_argument("--fresh", action="store_true", help="delete runs/ and staged resume files first")
    # Under `colab exec`, sys.argv is the kernel's own, so the driver's JSON comes first.
    env = os.environ.get("DETERMINAGENT_SCREEN_ARGS")
    argv = json.loads(env) if env else sys.argv[1:]
    return ap.parse_known_args(argv)


def main() -> int:
    a, screen_args = parse()
    if "--screen" not in screen_args:
        raise SystemExit("pass --screen (a preset such as r1, or a name with --golden, --tasks and --models)")
    screen = screen_args[screen_args.index("--screen") + 1]
    work = Path(a.workdir).parent
    status_path = work / f"determinagent-{screen}.status.json"
    status_path.unlink(missing_ok=True)
    repo_dir = Path(a.workdir)
    ensure_repo(a.repo, a.branch, repo_dir)
    run([sys.executable, "-m", "pip", "install", "-q", "-e", str(repo_dir)])

    runs = repo_dir / "runs"
    resume = work / "resume"
    if a.fresh:
        for d in (runs, resume):
            shutil.rmtree(d, ignore_errors=True)
        (work / f"determinagent-{screen}.zip").unlink(missing_ok=True)
        print("fresh run: earlier run files deleted", flush=True)
    runs.mkdir(exist_ok=True)
    if resume.is_dir():
        for f in resume.iterdir():
            if f.is_file() and not (runs / f.name).exists():
                shutil.copy2(f, runs / f.name)
                print(f"resuming with {f.name}", flush=True)

    cmd = [sys.executable, "-u", "-m", "determinagent.eval.screen", "run", "--setup", "--work-dir", str(work)]
    code = run(cmd + screen_args, cwd=repo_dir, check=False)
    status = {"exit_code": code, "screen": screen, "zip": str(work / f"determinagent-{screen}.zip")}
    manifest = runs / "screen-manifest.json"
    if manifest.exists():
        status["manifest"] = json.loads(manifest.read_text())
    status_path.write_text(json.dumps(status, indent=2))
    print(f"status written to {status_path}", flush=True)
    return code


if __name__ == "__main__":
    # In a kernel, SystemExit(0) prints a traceback, so raise only on failure.
    if exit_code := main():
        raise SystemExit(exit_code)
