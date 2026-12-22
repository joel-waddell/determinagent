"""Terminal review desk for the Phase 0 trial. Run from the checkout root."""

import argparse
import json
import re
import subprocess
import time
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from . import contracts, sandbox
from .eval import comparison, delegate, screen
from .golden import to_request
from .models import FakeAdapter

ROOT = sandbox.js_root()
POLICY = json.loads((ROOT / "config/trial.json").read_text())
STORE = comparison.ROOT / "demo"
SECRET = re.compile(r"(?i)\b(?:bearer\s+|(?:token|password|api[_-]?key)\s*[:=]\s*|sk-|KGAT_)[^\s,;]+")


def route(requests):
    result = subprocess.run(
        ["node", "js/bin/trial-route.js"],
        input=json.dumps(requests),
        text=True,
        capture_output=True,
        cwd=ROOT,
        timeout=20,
        check=True,
    )
    return json.loads(result.stdout)


def as_case(request):
    payload = request["payload"]
    if request["task"] == "js_generation":
        data = {"spec": dict(payload["spec"])}
        # Preserve typed history so the prompt and repeat-question check see
        # the same caller-supplied answers without rewriting the specification.
        for key in ("clarifications", "prior_request_id"):
            if key in request:
                data[key] = deepcopy(request[key])
    else:
        data = {"statement": payload["statements"][0]["text"], "vocabulary": payload.get("vocabulary", [])}
    return {"id": request["request_id"], "task": request["task"], "input": data}


def trace(record, directory):
    response = record["response"]
    feedback = []
    for key in record["requests"][1:]:
        packet = json.loads((directory / f"{key}.request.json").read_text(encoding="utf-8"))
        feedback.append(packet["messages"][-1]["content"])
    if record.get("problems"):
        feedback.extend(record["problems"])
    return {
        "checks": feedback,
        "adapter": record["system"],
        "prompt": record["prompt_version"],
        "status": response["status"],
        "reason": response.get("reason_code"),
        **{k: record[k] for k in ("attempts", "requests", "latency_ms", "input_tokens", "output_tokens", "cost_usd")},
    }


def run(request, path, backend=None, *, settings=None, escalate=False):
    start = time.monotonic()
    if SECRET.search(json.dumps(request)) or SECRET.search(json.dumps(settings)):
        return {"status": "rejected", "reason": "Remove credentials before using the demo"}
    (decision,) = route([request])
    if decision["rule"] == "invalid":
        return {"status": "rejected", "route": decision, "calls": []}
    report = {"request": request, "policy": POLICY, "route": decision, "calls": [], "settings": settings}
    path.mkdir(parents=True, exist_ok=True)
    delegate._freeze(path / "intake.json", {**report, "delegate": escalate, "model": backend.name if backend else None})

    def finish(status, **details):
        result = {**report, "status": status, **details}
        if SECRET.search(json.dumps(result)):
            result = {"status": "blocked", "reason": "Possible credentials in output"}
        delegate._freeze(path / "result.json", result)
        timing = path / "timing.json"
        if not timing.exists():
            delegate._freeze(timing, {"local_elapsed_ms": round((time.monotonic() - start) * 1000)})
        return {**result, **json.loads(timing.read_text())}

    def ask(text):
        if len(request.get("clarifications", [])) >= POLICY["clarification_rounds"]:
            return finish("review", reason="CLARIFICATION_LIMIT")
        return finish("clarify", question={"text": text})

    if "task" not in decision:
        return finish("review" if decision["rule"] == "review-limit" else "rejected")
    case = as_case(request)
    if contracts.validate("request", to_request(case)):
        return finish("rejected", reason="Invalid request after clarification")
    t2 = case["task"] == "rulespeak_validation"
    if t2:
        if backend is None:
            return finish("review", question={"text": "What wording states the intended obligation or permission?"})
    elif not case["input"]["spec"].get("examples"):
        return ask("What example input and expected result should the function satisfy?")
    if backend is None:
        return finish("unresolved", reason="No local candidate configured")
    try:
        record = comparison.attempt(case, path / "local", backend, retries=POLICY["repairs"])
        report["calls"].append(trace(record, path / "local"))
        if record["response"]["status"] != "resolved":
            if not escalate or not POLICY["escalations"]:
                return finish("unresolved", reason="Local checks failed and delegation is unavailable")
            if SECRET.search(json.dumps(report)):
                return finish("blocked", reason="Possible credentials in feedback")
            delegate._freeze(path / "escalation.json", report)
            record = comparison.attempt(case, path / "exchange", retries=0)
            report["calls"].append(trace(record, path / "exchange"))
    except delegate.Pending as pending:
        return {**report, "status": "pending", "request_stem": str(pending)}
    except sandbox.SandboxUnavailable:
        return finish("blocked", reason="Sandbox unavailable")
    if record["response"]["status"] != "resolved":
        return finish("unresolved", reason="Escalation failed")
    output = record["response"]["output"]
    if t2:
        item = output["results"][0]
        item["statement_id"] = request["payload"]["statements"][0]["id"]
        if item.get("questions"):
            return ask(item["questions"][0]["text"])
        return finish("review", output=output)
    if output["questions"]:
        return ask(output["questions"][0]["text"])
    return finish("draft", output=output)


def review(result, decision, correction=None):
    if result.get("status") != "review" or result["route"]["rule"] != "review-statement":
        raise ValueError("Only review a RuleSpeak statement")
    if decision not in ("accept", "correct", "decline"):
        raise ValueError("Choose accept, correct or decline")
    export = {**result, "reviewer_decision": decision}
    if decision == "correct":
        if not correction or not correction.strip() or SECRET.search(correction):
            raise ValueError("A nonempty correction without credentials is required")
        amended = deepcopy(result["request"])
        amended["payload"]["statements"][0]["text"] = correction
        (checked,) = route([amended])
        if checked["rule"] != "review-statement":
            raise ValueError("Invalid corrected statement")
        export.update(correction=correction, correction_check=checked["evidence"])
    return export


def follow_up(result, answer, examples=None):
    if result["status"] != "clarify" or not answer.strip():
        raise ValueError("An open question and a nonempty answer are required")
    request = deepcopy(result["request"])
    request["prior_request_id"] = request["request_id"]
    request["request_id"] = uuid4().hex
    request["submitted_at"] = datetime.now(UTC).isoformat()
    history = request.setdefault("clarifications", [])
    history.append({"round": len(history) + 1, "question": result["question"], "answer": answer})
    if request["task"] == "rulespeak_validation":
        request["payload"]["statements"][0]["text"] = answer
    elif examples is not None:
        request["payload"]["spec"]["examples"] = examples
    return request


def intake():
    task = input("Task (j2 / t2) > ").strip().lower()
    if task == "t2":
        data = {"statement": input("RuleSpeak statement > ")}
        name = "rulespeak_validation"
    elif task == "j2":
        name = "js_generation"
        data = {
            "spec": {
                "name": input("Function name > "),
                "params": json.loads(input('Parameters, e.g. [{"name":"x","type":"number"}] > ')),
                "returns": {"type": input("Return type > ")},
                "behavior": input("Required behavior > "),
                "examples": json.loads(input('Examples, e.g. [{"args":[3],"returns":6}] > ') or "[]"),
            }
        }
    else:
        raise ValueError("Choose j2 or t2")
    return {
        **to_request({"id": uuid4().hex, "task": name, "input": data}),
        "submitted_at": datetime.now(UTC).isoformat(),
    }


def fixture(mode):
    case = {
        "id": "demo-001",
        "task": "js_generation",
        "input": {
            "spec": {
                "name": "double",
                "params": [{"name": "x", "type": "number"}],
                "returns": {"type": "number"},
                "behavior": "Return twice x.",
                "examples": [{"args": [3], "returns": 6}, {"args": [-4], "returns": -8}],
            }
        },
    }
    module = {
        "code": "export function double(x) { return 2 * x }",
        "assumptions": [],
        "questions": [],
        "decision": {
            "mode": "implement",
            "settled": [{"topic": "result", "source": {"path": "/payload/spec/behavior", "quote": "Return twice x."}}],
            "open": [],
        },
    }
    replies = {"draft": [module], "repair": [{}, module], "escalate": [{}, {}]}
    return to_request(case), FakeAdapter(replies[mode])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_id")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--request", type=Path)
    source.add_argument("--fixture", choices=["draft", "repair", "escalate"])
    source.add_argument("--follow", type=Path, help="Previous result.json")
    parser.add_argument("--ollama", help="Installed local tag, pinned by digest on the first call")
    parser.add_argument("--delegate", action="store_true", help="Queue one fresh Codex worker on local failure")
    parser.add_argument("--review", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", args.run_id):
        parser.error("Choose a short run name without path separators")
    path = STORE / args.run_id
    if path.is_symlink():
        parser.error("Use a dedicated directory")
    backend = settings = None
    try:
        if args.fixture:
            if args.ollama:
                parser.error("Fixtures cannot use a live model")
            request, backend = fixture(args.fixture)
            settings = {"mode": "fixture"}
        elif args.request:
            request = json.loads(args.request.read_text(encoding="utf-8"))
        elif args.follow:
            previous = json.loads(args.follow.read_text(encoding="utf-8"))
            print(json.dumps(previous["question"]["text"]))
            if previous["request"]["task"] == "js_generation":
                answer = input("Answer > ")
                examples = input("Revised examples as JSON (blank to keep) > ")
                request = follow_up(previous, answer, json.loads(examples) if examples else None)
            else:
                request = follow_up(previous, input("Revised statement > "))
        elif (path / "intake.json").exists():
            request = json.loads((path / "intake.json").read_text(encoding="utf-8"))["request"]
        else:
            request = intake()
        if args.ollama and args.ollama not in screen.PRESETS["screen-j2-1"]["models"]:
            parser.error("Use a local candidate from the trial screen")
        if args.ollama:
            backend, settings = comparison.local_model(args.ollama, parser)
            settings["mode"] = "local"
        result = run(request, path, backend, settings=settings, escalate=args.delegate)
        print(json.dumps(result, indent=2))
        if result["status"] == "pending":
            print("Worker packet", path / "exchange" / (result["request_stem"] + ".request.json"))
            return
        if args.review and result["status"] == "review" and result["route"]["rule"] == "review-statement":
            choice = input("Reviewer decision (accept / correct / decline) > ").strip()
            correction = input("Revised statement > ") if choice == "correct" else None
            delegate._freeze(path / "export.json", review(result, choice, correction))
        if path.exists():
            print("Local receipts", path)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        parser.error(f"Could not complete request ({type(exc).__name__}). Check input, runtime and run ID.")


if __name__ == "__main__":
    main()
