"""Run a model screen headlessly, and score its zip: the notebook's steps as one command.

    python -m determinagent.eval.screen run --screen r1 [--setup] [--models qwen3:8b] [--arms A,B]
    python -m determinagent.eval.screen score determinagent-r1.zip [--out-dir DIR]
    python -m determinagent.eval.screen presets

``run`` is what notebooks/slm-screen.ipynb does, cell for cell: start Ollama (``--setup``
installs it, and Node for J2, on a fresh VM), pull each model, run the selected golden cases
with two checker-feedback retries, write one JSONL run file per model (and per R1 arm) to
``runs/``, write ``summary.csv`` and zip ``runs/`` as ``determinagent-<screen>.zip``.

It resumes. A finished run file is never run again, and each case is appended to
``<stem>.jsonl.partial`` as it finishes, so a run stopped mid-arm restarts at the next case.
The zip is rewritten after every case, so a stopped session still leaves a zip with every
case that finished. The zip holds the same files as before, plus ``screen-manifest.json`` (the settings,
commit and GPU); the ``.partial`` files are only there while a run is unfinished.

``score`` is the deterministic half of the scoring: every run file in a zip is scored against
the golden cases, the J2 sandbox and the rubric labels already in ``golden/v1/rubric``. It
writes ``report.md`` and ``report.json``. Outputs the rubric has not judged are counted, not
guessed; they still need labels (``tools/golden/rubric.py draft``). For R1, each pair of arms
gets an exact McNemar test on the paired cases.

The presets live here so the notebook and the Colab CLI path run the same settings.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import os
import pathlib
import platform
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from datetime import UTC, datetime
from typing import Any

import yaml

# Experiment R1 (docs/rules-first-pipeline.md): T3 only, Qwen3 8B, the 60 T3 cases, arms A to D
# in one session. A = prompt 1.4.0, B = 1.5.0 with the expectation rules, C = 1.6.0-rules with
# the frozen RuleSpeak rules, D = 1.6.0-prose with the same rules as plain sentences.
PRESETS: dict[str, dict[str, Any]] = {
    # Separate from the immutable transfer archive. Run --limit 2 before a full screen.
    "screen-j2-2": {
        "golden": ["golden/v1/j2-pilot.yaml"],
        "tasks": ["js_generation"],
        "models": ["qwen3:8b", "qwen2.5-coder:14b"],
        "splits": ["dev"],
    },
    # Dev only. Keep the two candidates separate to avoid a model/task cross product.
    **{
        f"screen-11-{tag}": {
            "golden": ["golden/v1/pilot.yaml", "golden/v1/batch2.yaml"],
            "tasks": [task],
            "models": [model],
            "splits": ["dev"],
        }
        for tag, task, model in (
            ("t1", "rulespeak_generation", "qwen3:14b"),
            ("t2", "rulespeak_validation", "qwen3:8b"),
        )
    },
    "r1": {
        "golden": ["golden/v1/pilot.yaml", "golden/v1/batch2.yaml"],
        "tasks": ["gherkin_requirements"],
        "models": ["qwen3:8b"],
        "arms": ["A", "B", "C", "D"],
    },
    # T3 Gherkin only, Qwen3 8B, prompt 1.5.0 with the expectation rules, pilot and batch 2.
    "screen-10": {
        "golden": ["golden/v1/pilot.yaml", "golden/v1/batch2.yaml"],
        "tasks": ["gherkin_requirements"],
        "models": ["qwen3:8b"],
    },
    # J2 JavaScript generation: the 27 labelled pilot cases (18 to write, 9 to ask about) on a
    # code-model shortlist, smallest first. Needs Node 22, which --setup installs.
    "screen-j2-1": {
        "golden": ["golden/v1/j2-pilot.yaml"],
        "tasks": ["js_generation"],
        "models": [
            "qwen2.5-coder:1.5b",
            "qwen2.5-coder:3b",
            "qwen3:4b",
            "qwen2.5-coder:7b",
            "qwen3:8b",
            "qwen2.5-coder:14b",
        ],
    },
}

OLLAMA_URL = "http://localhost:11434"
MANIFEST = "screen-manifest.json"
SCREEN_TIMEOUT_S = 600
SUMMARY_FIELDS = [
    "model",
    "task",
    "cases",
    "task_success",
    "first_pass",
    "wellformed",
    "violations",
    "precision",
    "recall",
    "task_success_rubric",
    "rubric_unjudged",
    "js_test_pass_rate",
    "sandbox_violations",
    "p95_ms",
]


def say(*parts: Any) -> None:
    print(*parts, flush=True)


def _csv(value: str | None) -> list[str] | None:
    return [v.strip() for v in value.split(",") if v.strip()] if value else None


def default_work_dir() -> pathlib.Path:
    for p in ("/kaggle/working", "/content"):
        if os.path.isdir(p):
            return pathlib.Path(p)
    return pathlib.Path.cwd()


def resolve(a: argparse.Namespace) -> dict[str, Any]:
    """The settings for a run: a preset, with any of its fields replaced from the command line."""
    if a.screen in PRESETS:
        cfg = {k: list(v) for k, v in PRESETS[a.screen].items()}
    elif a.golden and a.tasks and a.models:
        cfg = {}
    else:
        raise SystemExit(
            f"unknown screen {a.screen!r}: use a preset ({', '.join(PRESETS)}) or give --golden, --tasks and --models"
        )
    for key in ("golden", "tasks", "models", "arms"):
        if (v := _csv(getattr(a, key))) is not None:
            cfg[key] = v
    cfg.setdefault("arms", [])
    cfg["screen"] = a.screen
    cfg["limit"] = a.limit
    cfg["retries"] = a.retries
    return cfg


# ----- setup -------------------------------------------------------------------------------------


def _sh(cmd: str) -> int:
    say(f"+ {cmd}")
    return subprocess.run(["bash", "-o", "pipefail", "-c", cmd]).returncode


def ollama_up() -> bool:
    try:
        urllib.request.urlopen(f"{OLLAMA_URL}/api/version", timeout=2)
        return True
    except Exception:
        return False


def ensure_ollama(install: bool) -> None:
    """Start Ollama (installing it first with ``install``), as notebook section 1 does."""
    if ollama_up():
        say("Ollama is already up")
        return
    if not shutil.which("ollama"):
        if not install:
            raise SystemExit("ollama is not installed: pass --setup on a fresh VM, or install it")
        if not shutil.which("zstd"):
            # Fresh Kaggle images may have empty apt indexes. Keep diagnostics
            # visible and try the install even if an unrelated mirror is down.
            _sh("apt-get update -qq")
            if _sh("apt-get install -y --no-install-recommends zstd") or not shutil.which("zstd"):
                raise SystemExit("zstd unavailable, cannot extract Ollama. Check the apt output above.")
        if _sh("curl -fsSL https://ollama.com/install.sh | sh > /tmp/ollama-install.log 2>&1") != 0:
            _sh("tail -20 /tmp/ollama-install.log")
            raise SystemExit("ollama install failed")
        say("ollama installed")
    log = open("/tmp/ollama.log", "w")  # noqa: SIM115 (the server outlives this function)
    # A retry carries the earlier reply and the checker's feedback, so the conversation
    # outgrows Ollama's default context window. Raise it.
    subprocess.Popen(
        ["ollama", "serve"],
        stdout=log,
        stderr=subprocess.STDOUT,
        env={**os.environ, "OLLAMA_KEEP_ALIVE": "30m", "OLLAMA_CONTEXT_LENGTH": "8192"},
        start_new_session=True,
    )
    for _ in range(60):
        if ollama_up():
            say("Ollama is up:", urllib.request.urlopen(f"{OLLAMA_URL}/api/version").read().decode())
            return
        time.sleep(1)
    raise SystemExit("Ollama did not start; see /tmp/ollama.log")


def ensure_node(install: bool, runs: pathlib.Path) -> dict[str, Any]:
    """Node 20+ and the repo's npm packages for the J2 sandbox, as notebook section 2b does."""
    v = (
        subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip()
        if shutil.which("node")
        else ""
    )
    if not v.startswith(("v20", "v22", "v24")):
        if not install:
            raise SystemExit(f"J2 needs Node 20 or later (found {v or 'none'}): pass --setup, or install it")
        _sh("curl -fsSL https://deb.nodesource.com/setup_22.x | bash - > /tmp/node-install.log 2>&1")
        if _sh("apt-get install -y -qq nodejs >> /tmp/node-install.log 2>&1") != 0:
            _sh("tail -20 /tmp/node-install.log")
    if not pathlib.Path("node_modules").is_dir() or install:
        _sh("npm ci --no-audit --no-fund --loglevel=error")
    from .. import sandbox

    sandbox.available.cache_clear()
    info = sandbox.info()
    say("sandbox:", info)
    (runs / "sandbox-info.json").write_text(json.dumps(info, indent=2))
    return info


def gpu_name() -> str:
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=20,
        ).stdout.strip()
        return out or "none"
    except Exception:
        return "none"


def git_commit() -> str | None:
    try:
        return (
            subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10).stdout.strip()
            or None
        )
    except Exception:
        return None


# ----- run ---------------------------------------------------------------------------------------


def load_cases(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    cases_all = [c for g in cfg["golden"] for c in yaml.safe_load(open(g, encoding="utf-8"))["cases"]]
    cases = [c for c in cases_all if c["task"] in cfg["tasks"]]
    if cfg.get("splits"):
        cases = [c for c in cases if c["split"] in cfg["splits"]]
    if cfg.get("limit"):
        cases = [c for t in cfg["tasks"] for c in [x for x in cases if x["task"] == t][: cfg["limit"]]]
    return cases


def load_labels():
    from . import rubric

    # Joel's rubric labels (and Claude's drafts, which are ignored): outputs already judged are scored on the rubric.
    return rubric.load(sorted(pathlib.Path("golden/v1/rubric").glob("*.yaml")))


def summarize(cases, tasks, label: str, recs: list[dict[str, Any]], labels) -> list[dict[str, Any]]:
    from .score import score_run

    rows = []
    rep = score_run(cases, recs, system=label, labels=labels)
    for t in tasks:
        m = rep.subset(task=t).metrics()
        if not m["cases"]:
            continue
        rows.append(
            {
                "model": label,
                "task": t,
                "cases": m["cases"],
                "task_success": m["task_success"],
                "first_pass": m["wellformed_first_pass"],
                "wellformed": m["wellformed_final"],
                "violations": m["violation_rate"],
                "precision": m.get("validation_precision"),
                "recall": m.get("validation_recall"),
                "task_success_rubric": m.get("task_success_rubric"),
                "rubric_unjudged": m.get("rubric_unjudged"),
                "js_test_pass_rate": m.get("js_test_pass_rate"),
                "sandbox_violations": m.get("sandbox_violation_rate"),
                "p95_ms": m["latency_p95_ms"],
            }
        )
    return rows


def print_rows(rows: list[dict[str, Any]]) -> None:
    for r in rows:
        js = ""
        if r["js_test_pass_rate"] is not None:
            js = f"  tests passed {r['js_test_pass_rate']:.0%}  sandbox violations {r['sandbox_violations']:.0%}"
        say(
            f"  {r['task']:<22} success {r['task_success']:.0%}  first-pass {r['first_pass']:.0%}{js}"
            f"  unjudged by the rubric {r['rubric_unjudged']}  p95 {r['p95_ms'] or 0:.0f} ms"
        )


def stem_for(model: str, arm: str | None) -> str:
    return model.replace(":", "_").replace("/", "_") + ("" if arm is None else f"-arm-{arm}")


def _read_jsonl(path: pathlib.Path) -> list[dict[str, Any]]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                break  # a line cut off when the session stopped; that case runs again
    return out


def write_summary(runs: pathlib.Path, summary: list[dict[str, Any]]) -> None:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=SUMMARY_FIELDS, lineterminator="\n")
    w.writeheader()
    w.writerows(summary)
    (runs / "summary.csv").write_text(buf.getvalue())


def write_zip(runs: pathlib.Path, zip_path: pathlib.Path) -> pathlib.Path:
    """Zip runs/ flat, as the notebook's shutil.make_archive did. Written atomically."""
    tmp = zip_path.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(runs.iterdir()):
            if f.is_file():
                z.write(f, f.name)
    tmp.replace(zip_path)
    return zip_path


RUN_FILE_SUFFIXES = (".jsonl", ".jsonl.partial")


def seed_runs(runs: pathlib.Path, source: pathlib.Path, screen: str) -> list[str]:
    """Copy run files from an earlier session's zip (or unpacked folder) into runs/, to resume from them.

    Files already in runs/ are kept, and a ``.partial`` is skipped when its finished run is there.
    A source whose manifest names another screen is skipped. Returns the names copied.
    """
    runs.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        files = {f.name: f.read_bytes for f in source.iterdir() if f.is_file()}
    elif zipfile.is_zipfile(source):
        z = zipfile.ZipFile(source)
        files = {pathlib.PurePath(n).name: (lambda n=n: z.read(n)) for n in z.namelist() if not n.endswith("/")}
    else:
        say(f"resume: {source} is not a zip or a folder; skipped")
        return []
    if MANIFEST in files:
        other = json.loads(files[MANIFEST]()).get("screen")
        if other and other != screen:
            say(f"resume: {source} is screen {other}, not {screen}; skipped")
            return []
    copied = []
    for name, read in sorted(files.items()):
        keep = name == MANIFEST or name.endswith(RUN_FILE_SUFFIXES)
        if not keep or (runs / name).exists():
            continue
        if name.endswith(".jsonl.partial") and (runs / name.removesuffix(".partial")).exists():
            continue
        if name.endswith(".jsonl") and (runs / f"{name}.partial").exists():
            (runs / f"{name}.partial").unlink()  # the finished run replaces a partial one
        (runs / name).write_bytes(read())
        copied.append(name)
    if copied:
        say(f"resume: {len(copied)} file(s) from {source}: {', '.join(copied)}")
    return copied


def pull(model: str) -> bool:
    say(f"\n=== {model}: pulling")
    t0 = time.time()
    proc = subprocess.Popen(["ollama", "pull", model], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    last = 0.0
    tail: list[str] = []
    for line in proc.stdout or []:
        tail = (tail + [line.strip()])[-5:]
        if time.time() - last > 20:  # keep the log (and the Colab CLI's idle timer) alive, without flooding it
            say(f"  pulling {model}: {line.strip()[-80:]}")
            last = time.time()
    if proc.wait() != 0:
        say(f"{model}: pull failed (check the tag), skipping", *tail, sep="\n  ")
        return False
    say(f"  pulled in {time.time() - t0:.0f}s; loading")
    # Load the model before timing anything, so the first cases do not time out.
    subprocess.run(["ollama", "run", model, "Reply with OK."], capture_output=True, text=True, timeout=900)
    return True


def run_screen(
    cfg: dict[str, Any],
    runs: pathlib.Path,
    zip_path: pathlib.Path,
    *,
    remove_after_run: bool = True,
    adapter_for=None,
    pull_models: bool = True,
    deadline: float | None = None,
) -> list[dict[str, Any]]:
    """Run every model (and arm) not already run, writing as it goes. Returns the summary rows.

    With ``deadline`` (a ``time.time()`` value), no case starts after it: the run stops cleanly with
    the zip current and the manifest's status ``stopped``, so a session with a hard limit (a Kaggle
    commit has 12 hours) ends with its output saved, and the next session resumes from that zip.
    """
    from . import arms as r1_arms
    from .runner import run_case

    # Qwen3 8B's reasoning runs past the adapter's 120 s default on a T4 (7 of the first 11 R1 cases timed out
    # there on 2026-12-01). A timeout scores as a failure that has nothing to do with the prompt, so screens
    # allow 600 s unless DETERMINAGENT_TIMEOUT_S says otherwise.
    os.environ.setdefault("DETERMINAGENT_TIMEOUT_S", str(SCREEN_TIMEOUT_S))
    if adapter_for is None:
        from ..models import from_spec

        def adapter_for(model: str):
            return from_spec(f"ollama:{model}")

    runs.mkdir(parents=True, exist_ok=True)
    cases = load_cases(cfg)
    if "js_generation" in cfg["tasks"]:
        from .. import prompts

        # Never resume old J2 outputs under a new prompt/transport protocol.
        # Check before writing a manifest, pulling a model or spending quota.
        version = prompts.load("js_generation").version
        for model in cfg["models"]:
            for suffix in RUN_FILE_SUFFIXES:
                path = runs / f"{stem_for(model, None)}{suffix}"
                if path.exists() and any(r.get("prompt_version") != version for r in _read_jsonl(path)):
                    raise ValueError("J2 prompt changed; use a fresh runs directory and preserve the old archive")
    if cfg.get("splits"):
        # A shared runs directory may still contain another screen's outputs.
        from .. import prompts

        versions = {c["id"]: prompts.load(c["task"]).version for c in cases}
        stems = {stem_for(model, None) for model in cfg["models"]}
        for path in runs.glob("*.jsonl*"):
            records = _read_jsonl(path)
            if (
                path.name not in {stem + suffix for stem in stems for suffix in RUN_FILE_SUFFIXES}
                or any(
                    r["case_id"] not in versions or r.get("prompt_version") != versions[r["case_id"]] for r in records
                )
                or (path.suffix == ".jsonl" and {r["case_id"] for r in records} != versions.keys())
            ):
                raise ValueError(f"{path} does not match this development screen. Use a separate runs directory.")
    labels = load_labels()
    arms = cfg["arms"] or [None]
    # The frozen R1 rules (arms C and D). load_rules refuses a file that is not frozen or has changed.
    rules = r1_arms.load_rules() if any(a in ("C", "D") for a in arms) else None
    manifest_path = runs / MANIFEST
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    manifest.update(
        {
            "screen": cfg["screen"],
            "settings": {
                k: cfg[k] for k in ("golden", "tasks", "models", "arms", "limit", "retries", "splits") if k in cfg
            },
            "model_timeout_s": float(os.environ.get("DETERMINAGENT_TIMEOUT_S", 120)),
            "cases": len(cases),
            "commit": git_commit(),
            "gpu": gpu_name(),
            "python": platform.python_version(),
            "status": "running",
        }
    )
    manifest.setdefault("started_utc", datetime.now(UTC).isoformat(timespec="seconds"))
    manifest.setdefault("runs", {})
    manifest_path.write_text(json.dumps(manifest, indent=2))
    say(f"screen {cfg['screen']}: {len(cases)} cases x {len(cfg['models'])} models x {len(arms)} arm(s)")

    summary: list[dict[str, Any]] = []
    failed: list[str] = []
    stopped = False
    for model in cfg["models"]:
        if stopped:
            break
        pulled = False
        for arm in arms:
            label = model if arm is None else f"{model} arm {arm}"
            stem = stem_for(model, arm)
            out = runs / f"{stem}.jsonl"
            if out.exists():
                say(f"{label}: already run, skipping")
                summary += summarize(cases, cfg["tasks"], label, _read_jsonl(out), labels)
                continue
            if deadline is not None and time.time() >= deadline:
                stopped = True
                break
            if not pulled and pull_models:
                if not pull(model):
                    failed.append(model)
                    break
                pulled = True
            partial = runs / f"{stem}.jsonl.partial"
            done = {r["case_id"]: r for r in _read_jsonl(partial)} if partial.exists() else {}
            if partial.exists():
                # Rewrite it from the lines that parsed, so a line cut off mid-write is not appended to.
                partial.write_text("".join(json.dumps(r) + "\n" for r in done.values()))
            if done:
                say(f"{label}: resuming after {len(done)} of {len(cases)} cases")
            adapter = adapter_for(model)
            arm_def = None if arm is None else r1_arms.ARMS[arm]
            t0 = time.time()
            with partial.open("a", encoding="utf-8") as fh:
                for i, case in enumerate(cases, 1):
                    if case["id"] in done:
                        continue
                    if deadline is not None and time.time() >= deadline:
                        stopped = True
                        break
                    rec = run_case(case, adapter, retries=cfg["retries"], arm=arm_def, rules=rules)
                    fh.write(json.dumps(rec) + "\n")
                    fh.flush()
                    done[case["id"]] = rec
                    status = rec.get("response", {}).get("status", "?")
                    say(f"  [{i}/{len(cases)}] {case['id']} {status} ({rec['latency_ms'] / 1000:.0f}s)")
                    # Keep the zip current, so whatever stops the run, the zip holds every finished case.
                    write_zip(runs, zip_path)
            if stopped:
                say(f"{label}: time limit reached after {len(done)} of {len(cases)} cases; stopping")
                write_zip(runs, zip_path)
                break
            recs = [done[c["id"]] for c in cases]
            out.write_text("".join(json.dumps(r) + "\n" for r in recs))
            partial.unlink()
            rows = summarize(cases, cfg["tasks"], label, recs, labels)
            summary += rows
            secs = time.time() - t0
            say(f"{label}: {len(recs)} cases in {secs:.0f}s")
            print_rows(rows)
            manifest["runs"][stem] = {
                "label": label,
                "seconds": round(secs),
                "finished_utc": datetime.now(UTC).isoformat(timespec="seconds"),
            }
            manifest_path.write_text(json.dumps(manifest, indent=2))
            write_summary(runs, summary)
            write_zip(runs, zip_path)
        if remove_after_run and pulled and not stopped:
            subprocess.run(["ollama", "rm", model], capture_output=True)

    if stopped:
        manifest["status"] = "stopped: time limit reached; run again with this zip to resume"
    else:
        manifest["status"] = "failed: " + ", ".join(failed) if failed else "complete"
    manifest["finished_utc"] = datetime.now(UTC).isoformat(timespec="seconds")
    manifest_path.write_text(json.dumps(manifest, indent=2))
    write_summary(runs, summary)
    write_zip(runs, zip_path)
    return summary


def cmd_run(a: argparse.Namespace) -> int:
    cfg = resolve(a)
    if a.repo_dir:
        os.chdir(a.repo_dir)
    work = pathlib.Path(a.work_dir) if a.work_dir else default_work_dir()
    runs = pathlib.Path(a.runs_dir) if a.runs_dir else pathlib.Path("runs")
    zip_path = pathlib.Path(a.zip) if a.zip else work / f"determinagent-{cfg['screen']}.zip"
    runs.mkdir(parents=True, exist_ok=True)
    for src in a.resume_from or []:
        seed_runs(runs, pathlib.Path(src), cfg["screen"])
    deadline = time.time() + a.stop_after_hours * 3600 if a.stop_after_hours else None
    say("GPU:", gpu_name())
    if a.dry_run:
        from .runner import prepare

        cases = load_cases(cfg)
        say(json.dumps(cfg, indent=2))
        say(f"{len(cases)} cases; first prompt version {prepare(cases[0])[2].version}; zip would be {zip_path}")
        return 0
    if "js_generation" in cfg["tasks"]:
        ensure_node(a.setup, runs)
    ensure_ollama(a.setup)
    summary = run_screen(cfg, runs, zip_path, remove_after_run=not a.keep_models, deadline=deadline)
    say("\nSaved", zip_path)
    for r in summary:
        say(f"{r['model']:<28} {r['task']:<22} success {r['task_success']:.0%}  rubric unjudged {r['rubric_unjudged']}")
    status = json.loads((runs / MANIFEST).read_text())["status"]
    return 0 if status == "complete" else 1


# ----- score -------------------------------------------------------------------------------------


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value for b and c discordant pairs."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2**n)


def _fmt(v: Any) -> str:
    if v is None:
        return "–"
    if isinstance(v, float):
        return f"{v:.0%}" if 0 <= v <= 1 else f"{v:.0f}"
    return str(v)


def score_zip(zip_path: pathlib.Path, screen: str | None = None) -> dict[str, Any]:
    """Score every run file in a screen zip on the deterministic checks and the existing rubric labels."""
    from .score import score_run

    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        manifest = json.loads(z.read(MANIFEST)) if MANIFEST in names else {}
        runs = {n[: -len(".jsonl")]: z.read(n).decode() for n in names if n.endswith(".jsonl")}
        partial = [n for n in names if n.endswith(".jsonl.partial")]
    settings = manifest.get("settings")
    if settings is None:
        name = screen or zip_path.stem.removeprefix("determinagent-")
        if name not in PRESETS:
            raise SystemExit(f"{zip_path} has no {MANIFEST}; pass --screen with one of {', '.join(PRESETS)}")
        settings = {**PRESETS[name], "limit": None}
    cfg = settings
    cases = load_cases(cfg)
    labels = load_labels()
    out: dict[str, Any] = {
        "zip": zip_path.name,
        "screen": manifest.get("screen", screen),
        "manifest": manifest,
        "runs": {},
        "pairs": [],
    }
    per_case: dict[str, dict[str, Any]] = {}
    for stem, text in sorted(runs.items()):
        recs = [json.loads(line) for line in text.splitlines() if line.strip()]
        rep = score_run(cases, recs, system=stem, labels=labels)
        entry: dict[str, Any] = {"records": len(recs), "tasks": {}}
        for t in cfg["tasks"]:
            sub = rep.subset(task=t)
            if not sub.scores:
                continue
            m = sub.metrics()
            entry["tasks"][t] = {
                "all": m,
                "by_split": {s: sub.subset(split=s).metrics() for s in sorted({x.split for x in sub.scores})},
                "unjudged_cases": [x.case_id for x in sub.scores if x.rubric == "unjudged"],
                "failed_cases": [x.case_id for x in sub.scores if not x.success],
            }
        out["runs"][stem] = entry
        per_case[stem] = {
            x.case_id: {
                "success": x.success,
                "rubric": x.success and x.rubric in ("pass", "n/a"),
                "judged": x.rubric != "unjudged",
            }
            for x in rep.scores
        }
    # Paired comparisons between the arms of the same model (R1).
    by_model: dict[str, list[str]] = {}
    for stem in per_case:
        if "-arm-" in stem:
            by_model.setdefault(stem.split("-arm-")[0], []).append(stem)
    for model, stems in by_model.items():
        for i, x in enumerate(stems):
            for y in stems[i + 1 :]:
                ids = sorted(set(per_case[x]) & set(per_case[y]))
                for measure in ("success", "rubric"):
                    if measure == "rubric" and not all(per_case[s][c]["judged"] for s in (x, y) for c in ids):
                        unj = sum(not per_case[s][c]["judged"] for s in (x, y) for c in ids)
                        out["pairs"].append({"model": model, "a": x, "b": y, "measure": measure, "unjudged": unj})
                        continue
                    a_only = sum(per_case[x][c][measure] and not per_case[y][c][measure] for c in ids)
                    b_only = sum(per_case[y][c][measure] and not per_case[x][c][measure] for c in ids)
                    pa = sum(per_case[x][c][measure] for c in ids) / len(ids) if ids else None
                    pb = sum(per_case[y][c][measure] for c in ids) / len(ids) if ids else None
                    out["pairs"].append(
                        {
                            "model": model,
                            "a": x,
                            "b": y,
                            "measure": measure,
                            "cases": len(ids),
                            "a_rate": pa,
                            "b_rate": pb,
                            "a_only": a_only,
                            "b_only": b_only,
                            "p_mcnemar": mcnemar_exact(a_only, b_only),
                        }
                    )
    out["partial_runs"] = partial
    out["unjudged_total"] = sum(len(t["unjudged_cases"]) for r in out["runs"].values() for t in r["tasks"].values())
    return out


def report_md(rep: dict[str, Any]) -> str:
    m = rep["manifest"]
    lines = [f"# Screen results: {rep['screen'] or rep['zip']}", ""]
    if m:
        lines.append(
            f"Run on {m.get('gpu', '?')} at commit `{(m.get('commit') or '?')[:10]}`, "
            f"{m.get('started_utc', '?')} to {m.get('finished_utc', '?')}, status **{m.get('status', '?')}**."
        )
        lines.append("")
    if rep["partial_runs"]:
        lines += [f"Unfinished runs in the zip (not scored): {', '.join(rep['partial_runs'])}.", ""]
    lines += [
        "| Run | Task | Cases | Success | First pass | Rubric success | Unjudged | JS tests | p95 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for stem, r in rep["runs"].items():
        for t, d in r["tasks"].items():
            a = d["all"]
            lines.append(
                f"| {stem} | {t} | {a['cases']} | {_fmt(a['task_success'])} | {_fmt(a['wellformed_first_pass'])} | "
                f"{_fmt(a['task_success_rubric'])} | {_fmt(a['rubric_unjudged'])} | {_fmt(a['js_test_pass_rate'])} | "
                f"{_fmt((a['latency_p95_ms'] or 0) / 1000)}s |"
            )
    lines += ["", "By split (deterministic success, rubric success):", ""]
    for stem, r in rep["runs"].items():
        for t, d in r["tasks"].items():
            parts = [
                f"{s} {_fmt(v['task_success'])} / {_fmt(v['task_success_rubric'])} (n={v['cases']})"
                for s, v in d["by_split"].items()
            ]
            lines.append(f"- {stem} {t}: " + "; ".join(parts))
    if rep["pairs"]:
        lines += [
            "",
            "## Paired arms (exact McNemar)",
            "",
            "| Measure | A | B | Cases | A rate | B rate | Only A | Only B | p |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for p in rep["pairs"]:
            if "unjudged" in p:
                lines.append(
                    f"| {p['measure']} | {p['a']} | {p['b']} | waits on {p['unjudged']} unjudged outputs | | | | | |"
                )
            else:
                lines.append(
                    f"| {p['measure']} | {p['a']} | {p['b']} | {p['cases']} | "
                    f"{_fmt(p['a_rate'])} | {_fmt(p['b_rate'])} | {p['a_only']} | {p['b_only']} | "
                    f"{p['p_mcnemar']:.3f} |"
                )
    lines += [""]
    if rep["unjudged_total"]:
        lines += [
            f"**{rep['unjudged_total']} outputs pass the deterministic checks but have no rubric label yet.** "
            "Rubric success counts them as failing until they are labelled. They need Joel's labels: "
            "draft them with `python tools/golden/rubric.py draft ...` and build the labelling workbook.",
            "",
        ]
    else:
        lines += ["Every output that passes the deterministic checks is already judged by the rubric.", ""]
    return "\n".join(lines)


def cmd_score(a: argparse.Namespace) -> int:
    if a.repo_dir:
        os.chdir(a.repo_dir)
    zip_path = pathlib.Path(a.zip).resolve()
    rep = score_zip(zip_path, a.screen)
    out = pathlib.Path(a.out_dir) if a.out_dir else zip_path.with_suffix("")
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(rep, indent=2, default=str))
    md = report_md(rep)
    (out / "report.md").write_text(md)
    say(md)
    say(f"written to {out}/report.md and report.json")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="determinagent.eval.screen", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run a screen (resumes)")
    r.add_argument(
        "--screen", required=True, help=f"preset ({', '.join(PRESETS)}) or a new name with --golden/--tasks/--models"
    )
    r.add_argument("--golden", help="comma-separated golden files (replaces the preset's)")
    r.add_argument("--tasks", help="comma-separated tasks, e.g. gherkin_requirements,js_generation")
    r.add_argument("--models", help="comma-separated Ollama tags, e.g. qwen3:8b,qwen3:14b")
    r.add_argument("--arms", help="comma-separated R1 arms (A to D); T3 only")
    r.add_argument("--limit", type=int, help="first N cases of each task, for a smoke test")
    r.add_argument("--retries", type=int, default=2)
    r.add_argument("--setup", action="store_true", help="install Ollama (and Node for J2) if missing; for a fresh VM")
    r.add_argument("--keep-models", action="store_true", help="do not delete each model after its run")
    r.add_argument("--repo-dir", help="the repository checkout (default: the current directory)")
    r.add_argument(
        "--work-dir", help="where the zip goes (default: /content, /kaggle/working or the current directory)"
    )
    r.add_argument("--runs-dir", help="default: runs/ in the repository")
    r.add_argument("--zip", help="zip path (default: <work-dir>/determinagent-<screen>.zip)")
    r.add_argument(
        "--resume-from",
        action="append",
        help="an earlier session's zip or unpacked folder to resume from (repeatable)",
    )
    r.add_argument(
        "--stop-after-hours",
        type=float,
        help="start no case after this many hours, then save and stop cleanly (for a session with a hard limit)",
    )
    r.add_argument("--dry-run", action="store_true", help="print the settings and the case count; run nothing")
    s = sub.add_parser("score", help="score a screen zip on the deterministic checks and existing rubric labels")
    s.add_argument("zip")
    s.add_argument("--screen", help="preset, for an old zip with no manifest (default: from the file name)")
    s.add_argument("--out-dir", help="default: next to the zip, named after it")
    s.add_argument("--repo-dir")
    sub.add_parser("presets", help="print the presets")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        return cmd_run(a)
    if a.cmd == "score":
        return cmd_score(a)
    say(json.dumps(PRESETS, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
