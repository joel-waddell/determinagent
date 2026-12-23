"""Paired development trial. Run again after each batch of fresh worker replies."""

import argparse
import json
import subprocess
import urllib.request
from dataclasses import asdict
from datetime import UTC, datetime
from itertools import product
from pathlib import Path

import yaml

from ..models import Completion, ModelError, OpenAICompatAdapter
from . import challenge, delegate, runner, score

GRID = {"small": [0.02, 0.05, 0.10], "overhead": [0, 0.02, 0.05]}
ARMS = ("direct", "small", "hybrid")
TASKS = {"js_generation": "j2-pilot", "rulespeak_validation": "pilot"}
ROOT = Path("screen-results/feasibility")


def scenarios(direct, escalations, small, n):
    """Use integer hundredths so exact 30% boundaries never lose an escalation."""
    rows = []
    for r, h in product(GRID["small"], GRID["overhead"]):
        extra = round(r * 100) * small + round(h * 100) * n
        limit = (30 * direct - extra) // 100
        rows.append(
            {
                "r": r,
                "h": h,
                "ratio": (100 * escalations + extra) / (100 * direct) if direct else None,
                "max_escalations": min(limit, n) if direct and limit >= 0 else None,
            }
        )
    return rows


def manifest(cases, directory, commit, settings, reserve):
    if not cases or len({c["id"] for c in cases}) != len(cases):
        raise ValueError("Need nonempty unique cases")
    task = cases[0]["task"]
    if task not in TASKS or any(c["split"] != "dev" or c["task"] != task for c in cases):
        raise ValueError("Choose one development task")
    if reserve and task != "js_generation":
        raise ValueError("Reserve applies to J2 only")
    inputs = [
        {"id": c["id"], "case": delegate._digest(c), "prompt": delegate._digest(vars(runner.prepare(c)[2]))}
        for c in cases
    ]
    return {
        "run": directory.name,
        "commit": commit,
        "task": task,
        "inputs": inputs,
        "schema": delegate._digest(runner.REPLY_SCHEMAS[task]),
        "settings": settings,
        "reserve": challenge.RESERVE if reserve else None,
        "policy": "visible-v1",
        "repairs": 1,
        "escalation_attempts": 1,
        "pricing": {"delegated_unit": 1, **GRID},
        "arms": {arm: f"{directory.name}/{arm}" for arm in ARMS},
    }


class Worker(delegate.SubagentAdapter):
    """The controller can record a missed deadline without inventing a worker reply."""

    def complete(self, system, messages, schema, schema_name):
        try:
            completion = super().complete(system, messages, schema, schema_name)
        except delegate.Pending as exc:
            key = str(exc)
            marker = self.directory / f"{key}.timeout.json"
            if not marker.exists():
                raise
            delegate._freeze(marker, {"request": key, "status": "timeout"})
            self.calls.append(key)
            raise ModelError("delegation deadline expired") from exc
        if (self.directory / f"{self.calls[-1]}.timeout.json").exists():
            raise ValueError("Conflicting reply and timeout")
        return completion


class RecordedSmall:
    """Persist each local call before proceeding. Never silently repeat a lost call."""

    def __init__(self, path, case_id, backend):
        self.path, self.case_id, self.backend = path, case_id, backend
        self.name = backend.name
        self.calls = []

    def complete(self, system, messages, schema, schema_name):
        packet = dict(system=system, messages=messages, schema=schema, task=schema_name)
        key = delegate._digest([self.case_id, packet])
        self.calls.append(key)
        request = self.path / f"{key}.request.json"
        receipt = self.path / f"{key}.receipt.json"
        reply = self.path / f"{key}.reply.json"
        started = request.exists()
        delegate._freeze(request, packet)
        if not reply.exists():
            if started or receipt.exists() or isinstance(self.backend, Replay):
                raise ValueError(f"Interrupted small call {key}. Preserve it and use a new run.")
            try:
                data = asdict(self.backend.complete(system, messages, schema, schema_name))
            except ModelError:
                data = {"error": "local model failed or timed out"}
            delegate._freeze(reply, data)
        data = json.loads(reply.read_text(encoding="utf-8"))
        delegate._freeze(receipt, {"request": key, "reply_sha256": delegate._digest(data)})
        if "error" in data:
            raise ModelError(data["error"])
        return Completion(**data)


def attempt(case, path, backend=None, retries=1, *, generation_mode="auto"):
    request, _, prompt = runner.prepare(case, generation_mode=generation_mode)
    schema = runner.reply_schema(case["task"], prompt.version, request, generation_mode=generation_mode)
    path.mkdir(exist_ok=True)
    identity = path / f"{delegate._digest(case['id'])}.attempt.json"
    if not identity.exists() and any(path.iterdir()) and not any(path.glob("*.attempt.json")):
        raise ValueError("Unversioned attempt directory; preserve it and use a fresh run")
    delegate._freeze(
        identity,
        {
            "case_id": case["id"],
            "case_sha256": delegate._digest(case),
            "generation_mode": generation_mode,
            "retries": retries,
            "adapter": backend.name if backend is not None else Worker.name,
            "prompt_sha256": delegate._digest(vars(prompt)),
            "reply_schema_sha256": delegate._digest(schema),
        },
    )
    adapter = RecordedSmall(path, case["id"], backend) if backend is not None else Worker(path, case["id"])
    record = runner.run_case(case, adapter, retries=retries, generation_mode=generation_mode)
    record["requests"] = adapter.calls
    record["cost_usd"] = record["routing_latency_ms"] = None
    if backend is None or record["response"].get("reason_code") == "MODEL_ERROR":
        record["latency_ms"] = record["input_tokens"] = record["output_tokens"] = None
    return record


def collect(cases, directory, backend):
    """Finish and freeze every visible routing decision before hidden scoring."""
    arms = {arm: [] for arm in ARMS}
    routes = []
    for case in cases:
        for arm in ("small", "hybrid"):
            arms[arm].append(attempt(case, directory / arm, backend))
        response = arms["hybrid"][-1]["response"]
        routes.append(
            {
                "id": case["id"],
                "escalate": response["status"] != "resolved",
                "reason": response.get("reason_code", "visible checks passed"),
            }
        )
    delegate._freeze(directory / "routes.json", routes)
    delegate._freeze(directory / "small" / "records.json", arms["small"])
    initial = arms["hybrid"].copy()
    delegate._freeze(directory / "hybrid" / "small.json", initial)
    pending = []
    for i, (case, route) in enumerate(zip(cases, routes, strict=True)):
        for mode in ["direct", "escalation"] if route["escalate"] else ["direct"]:
            try:
                record = attempt(case, directory / mode, retries=int(mode == "direct"))
            except delegate.Pending as exc:
                pending.append(f"{mode}/{exc}")
                continue
            if mode == "direct":
                arms["direct"].append(record)
            else:
                arms["hybrid"][i] = record
    (directory / "pending.json").write_text(json.dumps(pending, indent=2), encoding="utf-8")
    return arms, routes, initial, pending


def evaluate(cases, arms, routes, prefix):
    """Score identical ordered records. Repairs only follow a failed visible check."""
    ids = [c["id"] for c in cases]
    if any([r["case_id"] for r in arms[a]] != ids for a in ARMS) or [r["id"] for r in routes] != ids:
        raise ValueError("Mismatched case manifests")
    ledger = [
        {"id": c["id"], "group": c["expected"].get("behavior", "validation"), "route": route}
        for c, route in zip(cases, routes, strict=True)
    ]
    totals = {}
    for arm in ARMS:
        report = score.score_run(cases, arms[arm])
        for row, result, record in zip(ledger, report.scores, arms[arm], strict=True):
            first = result.success and record["attempts"] == 1 and not (arm == "hybrid" and row["route"]["escalate"])
            row[arm] = {
                "final": result.success,
                "first": first,
                "status": result.status,
                "valid_output": result.contract_valid and result.wellformed and result.status == "resolved",
                "violations": result.sandbox_violations,
                "reasons": result.reasons,
                "passed_tests": result.js_tests_passed,
                "total_tests": result.js_tests_total,
            }
        metrics = report.metrics()
        groups = {}
        for row in ledger:
            group = groups.setdefault(row["group"], {"n": 0, "passed": 0})
            group["n"] += 1
            group["passed"] += row[arm]["final"]
        totals[arm] = {
            "run": f"{prefix}/{arm}",
            **{k: sum(row[arm][k] for row in ledger) for k in ("first", "final", "valid_output")},
            "groups": groups,
            "sandbox_violations": sum(len(row[arm]["violations"] or []) for row in ledger),
            "precision": metrics["validation_precision"],
            "recall": metrics["validation_recall"],
        }
    pairs = {
        name: [row["id"] for row in ledger if row["hybrid"]["final"] == win and row["direct"]["final"] != win]
        for name, win in (("wins", True), ("losses", False))
    }
    return ledger, {"n": len(cases), "arms": totals, "hybrid_vs_direct": pairs}


def compare(cases, directory, backend, *, commit, settings, reserve=None):
    settings = {**settings, "small": backend.name, "delegated": delegate.SubagentAdapter.name}
    spec = manifest(cases, directory, commit, settings, reserve)
    directory.mkdir(parents=True, exist_ok=True)
    if not (directory / "manifest.json").exists() and any(directory.iterdir()):
        raise ValueError("Nonempty run directory without manifest")
    manifest_path = directory / "manifest.json"
    spec["created_utc"] = (
        json.loads(manifest_path.read_text(encoding="utf-8"))["created_utc"]
        if manifest_path.exists()
        else datetime.now(UTC).isoformat()
    )
    delegate._freeze(manifest_path, spec)
    if reserve:
        if cases != challenge.locked(Path("golden/v1/j2-pilot.yaml"), challenge.PILOT)["cases"]:
            raise ValueError("Reserve requires the original pilot")
        strengthened = challenge.load(reserve)
    arms, routes, initial, pending = collect(cases, directory, backend)
    if pending:
        if (directory / "summary.json").exists():
            raise ValueError("Missing delegation evidence in completed run")
        return {"pending": len(pending)}
    for arm, records in arms.items():
        delegate._freeze(directory / arm / "records.json", records)
    ledger, summary = evaluate(cases, arms, routes, directory.name)
    if reserve:
        extra, summary["challenge"] = evaluate(strengthened, arms, routes, directory.name)
        for row, edge in zip(ledger, extra, strict=True):
            row["challenge"] = {a: edge[a] for a in ARMS}
    add_costs(ledger, summary, arms, routes, initial, settings)
    delegate._freeze(directory / "ledger.json", ledger)
    delegate._freeze(directory / "summary.json", summary)
    return summary


def add_costs(ledger, summary, arms, routes, initial, settings):
    grid = list(product(GRID["small"], GRID["overhead"]))
    d = e = s = 0
    for i, row in enumerate(ledger):
        calls = {
            "direct": arms["direct"][i]["attempts"],
            "small": arms["small"][i]["attempts"],
            "hybrid_small": initial[i]["attempts"],
            "escalations": int(routes[i]["escalate"]),
        }
        d += calls["direct"]
        e += calls["escalations"]
        s += calls["hybrid_small"]
        row["calls"] = calls
        row["direct_units"] = calls["direct"]
        row["small_units"] = [round(r * calls["small"], 2) for r, h in grid]
        row["hybrid_units"] = [round(calls["escalations"] + r * calls["hybrid_small"] + h, 2) for r, h in grid]
        for arm, rec in (("small", arms["small"][i]), ("hybrid", initial[i])):
            row[arm]["small_ms"] = rec["latency_ms"]
    summary.update(
        {
            "settings": settings,
            "direct_attempts": d,
            "small_attempts": sum(r["calls"]["small"] for r in ledger),
            "hybrid_small_attempts": s,
            "escalations": e,
            "delegated_ratio": e / d if d else None,
            "grid": scenarios(d, e, s, len(ledger)),
            "provider_usd": None,
            "routing_accuracy": None,
        }
    )
    for arm in ("small", "hybrid"):
        values = [row[arm]["small_ms"] for row in ledger]
        summary["arms"][arm]["small_p95_ms"] = score._p95(values) if None not in values else None


class Replay:
    """Fail closed if a saved trial would need any new inference."""

    def __init__(self, name):
        self.name = name

    def complete(self, *args):
        raise ValueError("Missing small-model reply in replay")


def local_model(tag, parser):
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=10) as response:
            models = {m["name"]: m["digest"] for m in json.load(response)["models"]}
    except OSError:
        parser.error("Local Ollama is unavailable. Use --replay for a completed run.")
    if not models.get(tag):
        parser.error("Select an installed local Ollama tag including its version")
    backend = OpenAICompatAdapter("http://127.0.0.1:11434/v1", tag, timeout_s=600)
    return backend, {
        "digest": models[tag],
        "temperature": backend.temperature,
        "max_tokens": backend.max_tokens,
        "timeout_s": backend.timeout_s,
        "worker_settings": None,
        "mode": "local + simulation",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=TASKS)
    parser.add_argument("run_id")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--ollama", help="Local model tag on port 11434")
    mode.add_argument("--replay", action="store_true", help="Recheck completed receipts offline")
    parser.add_argument("--reserve", type=Path, help="Frozen J2 trial only")
    args = parser.parse_args()
    if not args.run_id or Path(args.run_id).name != args.run_id or args.run_id == "..":
        parser.error("Use a single directory name")
    if subprocess.check_output(["git", "status", "--porcelain"]):
        parser.error("Commit changes before starting or resuming a trial")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    path = Path("golden/v1") / (TASKS[args.task] + ".yaml")
    cases = [
        c
        for c in yaml.safe_load(path.read_text(encoding="utf-8"))["cases"]
        if c["task"] == args.task and c["split"] == "dev"
    ]
    directory = ROOT / args.run_id
    if directory.is_symlink():
        parser.error("Use a dedicated run directory")
    if args.replay:
        if not (directory / "summary.json").is_file():
            parser.error("Replay requires a completed run")
        settings = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))["settings"]
        backend = Replay(settings["small"])
    else:
        backend, settings = local_model(args.ollama, parser)
    result = compare(cases, directory, backend, commit=revision, settings=settings, reserve=args.reserve)
    print(json.dumps({"replay": args.replay, "result": result}, indent=2))


if __name__ == "__main__":
    main()
