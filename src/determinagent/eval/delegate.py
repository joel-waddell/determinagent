"""File exchange between an active Codex session and the evaluation runner.

The host delegates each pending request to a fresh subagent. The application
itself never launches an agent or calls a provider. See docs/subagent-runs.md.
"""

import argparse
import hashlib
import json
from pathlib import Path

import yaml

from ..models import Completion
from . import runner, score


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


class Pending(Exception):
    """Suspend a case before scoring it."""


def _freeze(path, value):
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8")) != value:
            raise ValueError(f"{path} changed. Use a new run directory.")
    else:
        path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")


class SubagentAdapter:
    name = "simulation:codex-subagent"

    def __init__(self, directory, case_id):
        self.directory = directory
        self.case_id = case_id
        self.calls = []

    def complete(self, system, messages, schema, schema_name):
        packet = {"system": system, "messages": messages, "schema": schema, "task": schema_name}
        key = _digest([self.case_id, packet])
        _freeze(self.directory / f"{key}.request.json", packet)
        path = self.directory / f"{key}.reply.txt"
        receipt = self.directory / f"{key}.receipt.json"
        if not path.exists():
            if receipt.exists():
                raise ValueError(f"Missing recorded reply {key}")
            raise Pending(key)
        text = path.read_text(encoding="utf-8-sig")
        _freeze(receipt, {"request": key, "reply_sha256": _digest(text)})
        self.calls.append(key)
        return Completion(text=text, model=self.name)


def exchange(cases, directory, *, escalation=False):
    if not cases or len({c["id"] for c in cases}) != len(cases):
        raise ValueError("Choose a nonempty set of unique cases")
    if any(c["split"] != "dev" or c["task"] not in {"js_generation", "rulespeak_validation"} for c in cases):
        raise ValueError("Only development J2 and T2 cases are supported")
    directory.mkdir(parents=True, exist_ok=True)
    manifest = {
        "mode": "escalation" if escalation else "direct",
        "adapter": SubagentAdapter.name,
        "inputs": [
            [c["id"], _digest(c), _digest(vars(runner.prepare(c)[2])), _digest(runner.REPLY_SCHEMAS[c["task"]])]
            for c in cases
        ],
    }
    _freeze(directory / "manifest.json", manifest)
    records, pending = [], []
    for case in cases:
        adapter = SubagentAdapter(directory, case["id"])
        try:
            record = runner.run_case(case, adapter, retries=0 if escalation else 1)
        except Pending as exc:
            pending.append(str(exc))
            continue
        # Local file I/O is not inference. Unknown provider metrics must not
        # appear as zero-cost or near-zero-latency wins in the scorecard.
        for field in ("latency_ms", "routing_latency_ms", "cost_usd", "input_tokens", "output_tokens"):
            record[field] = None
        record["simulation"] = {"mode": manifest["mode"], "requests": adapter.calls}
        records.append(record)
    (directory / "pending.json").write_text(json.dumps(pending, indent=2), encoding="utf-8")
    if pending:
        return {"pending": len(pending), "complete": len(records)}
    metrics = score.score_run(cases, records).metrics()
    metrics["routing_accuracy"] = None  # run_case supplies the task, bypassing the router
    summary = {
        "adapter": SubagentAdapter.name,
        "mode": manifest["mode"],
        "calls": sum(r["attempts"] for r in records),
        "metrics": metrics,
    }
    (directory / "records.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    (directory / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("golden", type=Path)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--task", choices=["js_generation", "rulespeak_validation"], required=True)
    parser.add_argument("--ids", nargs="+")
    parser.add_argument("--escalation", action="store_true", help="One attempt on the supplied routed IDs")
    args = parser.parse_args()
    cases = [
        c
        for c in yaml.safe_load(args.golden.read_text(encoding="utf-8"))["cases"]
        if c["task"] == args.task and c["split"] == "dev"
    ]
    if args.escalation and not args.ids:
        parser.error("Escalations require explicit routed IDs")
    if args.ids:
        cases = [c for c in cases if c["id"] in args.ids]
        if len(cases) != len(args.ids):
            parser.error("Unknown, repeated or non-development case")
    print(json.dumps(exchange(cases, args.directory, escalation=args.escalation), indent=2))


if __name__ == "__main__":
    main()
