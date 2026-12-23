"""Offline engineering demonstration. All model replies are scripted, not measured."""

import argparse
import json
import re

from determinagent import demo
from determinagent.golden import to_request
from determinagent.models import FakeAdapter


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_id", help="Fresh private receipt directory name")
    parser.add_argument("--choice", choices=["first", "last"], default="first")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", args.run_id):
        parser.error("Choose a short run name without path separators")
    root = demo.STORE / args.run_id
    if root.exists():
        parser.error("Use a fresh run name; existing receipts are preserved")
    question = {
        "id": "array-end",
        "text": "Which end of the array supplies the returned value?",
        "alternatives": ["First element", "Last element"],
    }
    plan = {"version": "1.0", "questions": [question]}
    request = to_request(
        {
            "id": "engineering-intake-start",
            "task": "js_generation",
            "input": {
                "spec": {
                    "name": "pickValue",
                    "params": [{"name": "values", "type": "number[]", "description": "A nonempty array."}],
                    "returns": {"type": "number"},
                    "behavior": "Return the value at the caller-selected end of a nonempty array.",
                    "examples": [{"args": [[4]], "returns": 4}],
                }
            },
        }
    )
    first = demo.run(request, root / "waiting", intake_plan=plan, settings={"mode": "scripted-engineering"})
    if first["status"] != "clarify" or first["calls"]:
        raise RuntimeError("Intake did not pause before generation")
    selected = question["alternatives"][args.choice == "last"]
    answered = demo.follow_up(
        first,
        chosen_alternative=selected,
        examples=[{"args": [[4]], "returns": 4}, {"args": [[4, 9, 6]], "returns": 4 if args.choice == "first" else 6}],
    )
    index = "0" if args.choice == "first" else "values.length - 1"
    reply = {
        "code": f"export function pickValue(values) {{ return values[{index}]; }}",
        "questions": [],
        "assumptions": [],
        "decision": {
            "mode": "implement",
            "settled": [
                {
                    "topic": "selected end",
                    "source": {"path": "/clarifications/0/chosen_alternative", "quote": selected},
                }
            ],
            "open": [],
        },
    }
    backend = FakeAdapter([reply])
    final = demo.run(answered, root / "answered", backend, intake_plan=plan, settings={"mode": "scripted-engineering"})
    if final["status"] != "draft" or len(backend.calls) != 1:
        raise RuntimeError("Answered intake did not produce a checked scripted draft")
    print(
        json.dumps(
            {
                "evidence": "scripted engineering fixture; no live model or benchmark score",
                "selected": selected,
                "before_answer": first["status"],
                "calls_before_answer": len(first["calls"]),
                "after_answer": final["status"],
                "scripted_calls_after_answer": len(backend.calls),
                "execution_tests": final["output"]["execution"]["tests"],
                "private_receipts": str(root),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
