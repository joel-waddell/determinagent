"""Run a screen on a Colab GPU from this computer, fetch the zip and score it. No browser steps.

    python tools/colab/run_screen.py --screen r1
    python tools/colab/run_screen.py --screen screen-j2-1 --models qwen3:4b --limit 3   # smoke test
    python tools/colab/run_screen.py --screen r1 --branch claude/some-pr                # a PR before it merges

It needs the Colab CLI, signed in once with your Google account in a browser:

    uv tool install google-colab-cli     # or: pip install google-colab-cli (Python 3.12+)
    colab usage                          # opens the Google sign-in the first time

The sign-in stays in the CLI's keyring on this computer. Nothing here reads, prints or
stores a token.

What it does:
  1. Creates a T4 session named determinagent-<screen>, or reuses it if it is still up.
  2. Uploads any run files from an earlier attempt (screen-results/<screen>/runs/), so a
     run that stopped on another VM resumes at the next case.
  3. Sends tools/colab/colab_screen.py to the VM, which clones the branch, installs it and
     runs `python -m determinagent.eval.screen run`, streaming its output here (and to
     screen-results/<screen>/colab.log).
  4. Downloads determinagent-<screen>.zip, unpacks it into runs/ for the next resume,
     and stops the session (unless --keep), so it does not keep using compute.
  5. Scores the zip on the deterministic checks and the existing rubric labels
     (`python -m determinagent.eval.screen score`) into screen-results/<screen>/report.md.

Exit code 0 means every model and arm finished. Otherwise run the same command again:
it picks up where the last one stopped.

Any option this script does not know (--models, --arms, --tasks, --golden, --limit,
--dry-run) goes to `determinagent.eval.screen run`.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REMOTE = Path(__file__).resolve().parent / "colab_screen.py"
WORK = "/content"


def colab(*args: str, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess[str]:
    cmd = ["colab", *args]
    print(f"+ {' '.join(cmd)}", flush=True)
    r = subprocess.run(cmd, text=True, capture_output=capture)
    if capture and r.stdout:
        print(r.stdout, end="", flush=True)
    if check and r.returncode:
        raise SystemExit(f"colab {args[0]} failed (exit {r.returncode}){': ' + r.stderr.strip() if capture else ''}")
    return r


def session_up(name: str) -> bool:
    r = subprocess.run(["colab", "status", "-s", name], text=True, capture_output=True)
    return r.returncode == 0 and "not found" not in (r.stdout + r.stderr)


def stream(cmd: list[str], log: Path) -> int:
    """Run a command, echoing its output here and appending it to the log."""
    print(f"+ {' '.join(cmd[:6])} ...", flush=True)
    with log.open("a", encoding="utf-8") as fh:
        fh.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(cmd[:6])}\n")
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in p.stdout or []:
            print(line, end="", flush=True)
            fh.write(line)
        return p.wait()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--screen", required=True, help="preset (r1, screen-10, screen-j2-1) or a new name")
    ap.add_argument("--branch", default="main", help="branch the VM runs (default main)")
    ap.add_argument("--gpu", default="T4", help="Colab GPU (default T4; A100 and H100 use compute units much faster)")
    ap.add_argument("--session", help="Colab session name (default determinagent-<screen>)")
    ap.add_argument("--out-dir", help="local results folder (default screen-results/<screen> in the repo)")
    ap.add_argument("--keep", action="store_true", help="leave the VM running afterwards (it keeps using compute)")
    ap.add_argument(
        "--fresh", action="store_true", help="delete earlier run files, here and on a kept VM, and start over"
    )
    ap.add_argument("--no-score", action="store_true", help="skip scoring the zip here")
    a, screen_args = ap.parse_known_args(argv)

    if not shutil.which("colab"):
        print("The Colab CLI is not installed: uv tool install google-colab-cli, then colab usage to sign in.")
        return 2
    name = a.session or f"determinagent-{a.screen}"
    out = Path(a.out_dir) if a.out_dir else ROOT / "screen-results" / a.screen
    runs = out / "runs"
    if a.fresh and runs.exists():
        shutil.rmtree(runs)
    runs.mkdir(parents=True, exist_ok=True)
    log = out / "colab.log"
    remote_zip = f"{WORK}/determinagent-{a.screen}.zip"
    remote_status = f"{WORK}/determinagent-{a.screen}.status.json"
    local_zip = out / f"determinagent-{a.screen}.zip"
    local_status = out / "status.json"
    local_status.unlink(missing_ok=True)

    colab("usage", check=False)
    if session_up(name):
        print(f"reusing session {name}", flush=True)
    else:
        colab("new", "-s", name, "--gpu", a.gpu)

    exit_code = 1
    try:
        earlier = sorted(f for f in runs.iterdir() if f.is_file() and f.suffix in (".jsonl", ".partial"))
        if earlier:
            print(f"uploading {len(earlier)} run file(s) from an earlier attempt", flush=True)
            subprocess.run(
                ["colab", "exec", "-s", name],
                input=f"import os; os.makedirs('{WORK}/resume', exist_ok=True)",
                text=True,
                check=True,
            )
            for f in earlier:
                colab("upload", "-s", name, str(f), f"{WORK}/resume/{f.name}")

        payload = json.dumps(
            ["--branch", a.branch, *(["--fresh"] if a.fresh else []), "--screen", a.screen, *screen_args]
        )
        code = stream(
            [
                "colab", "exec", "-s", name, "-f", str(REMOTE), "--timeout", "0",
                "--env", f"DETERMINAGENT_SCREEN_ARGS={payload}",
            ],
            log,
        )  # fmt: skip
        if code:
            print(f"colab exec exited with {code}; fetching whatever finished", flush=True)
        if colab("download", "-s", name, remote_status, str(local_status), check=False).returncode == 0:
            status = json.loads(local_status.read_text())
            exit_code = status.get("exit_code", 1)
            if status.get("manifest", {}).get("status") not in (None, "complete"):
                print("manifest status:", status["manifest"]["status"], flush=True)
        if colab("download", "-s", name, remote_zip, str(local_zip), check=False).returncode == 0:
            with zipfile.ZipFile(local_zip) as z:
                z.extractall(runs)
            # A run that finished makes its partial file stale.
            for p in runs.glob("*.jsonl.partial"):
                if (runs / p.name.removesuffix(".partial")).exists():
                    p.unlink()
            print(f"saved {local_zip}", flush=True)
        else:
            print("no zip to fetch: nothing finished on this VM", flush=True)
    finally:
        if a.keep:
            print(f"leaving session {name} running: colab stop -s {name} when done", flush=True)
        else:
            colab("stop", "-s", name, check=False)

    if local_zip.exists() and not a.no_score and "--dry-run" not in screen_args:
        r = subprocess.run(
            [sys.executable, "-m", "determinagent.eval.screen", "score", str(local_zip), "--out-dir", str(out)],
            cwd=ROOT,
        )
        if r.returncode:
            print("scoring here failed (is the repo installed? J2 also needs Node 20+ and npm ci)", flush=True)

    if exit_code == 0:
        print(f"\nscreen {a.screen} complete: {local_zip}", flush=True)
    else:
        print(f"\nscreen {a.screen} did not finish. Run the same command again to resume.", flush=True)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
