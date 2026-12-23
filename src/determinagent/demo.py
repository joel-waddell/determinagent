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
from . import intake as explicit_intake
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
        **({"generation_mode": record["generation_mode"]} if "generation_mode" in record else {}),
    }


def run(request, path, backend=None, *, settings=None, escalate=False, intake_plan=None):
    start = time.monotonic()
    if any(SECRET.search(json.dumps(value)) for value in (request, settings, intake_plan)):
        return {"status": "rejected", "reason": "Remove credentials before using the demo"}
    request, intake_plan = deepcopy(request), deepcopy(intake_plan)
    (decision,) = route([request])
    if decision["rule"] == "invalid":
        return {"status": "rejected", "route": decision, "calls": []}
    report = {"request": request, "policy": POLICY, "route": decision, "calls": [], "settings": settings}
    if intake_plan is not None:
        report["intake_plan"] = intake_plan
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

    def ask(question, *, source="model"):
        # Retain IDs and alternatives so a follow-up answers the actual question.
        question = deepcopy(question)
        for previous in request.get("clarifications", []) if source == "model" else []:
            prior = previous["question"]
            same_id = question.get("id") and question.get("id") == prior.get("id")
            same_text = " ".join(question["text"].split()).casefold() == " ".join(prior["text"].split()).casefold()
            answered = (previous.get("answer") or previous.get("chosen_alternative") or "").strip()
            if answered and (same_id or same_text):
                return finish("review", reason="REPEATED_QUESTION", question=question)
        if len(request.get("clarifications", [])) >= POLICY["clarification_rounds"]:
            return finish("review", reason="CLARIFICATION_LIMIT")
        return finish("clarify", question=question, question_source=source)

    if "task" not in decision:
        return finish("review" if decision["rule"] == "review-limit" else "rejected")
    if intake_plan is not None:
        try:
            assessment = explicit_intake.assess(request, intake_plan)
        except sandbox.SandboxUnavailable:
            return finish("blocked", reason="Intake checker unavailable")
        report["intake"] = assessment
        if assessment["status"] == "clarify":
            return ask(assessment["question"], source="intake")
        if assessment["status"] != "ready":
            return finish(assessment["status"], reason=assessment["reason"])
    # This is an explicit caller policy, never inferred from answered choices
    # or an empty declaration. The intake gate above still runs first.
    generation_mode = intake_plan.get("generation_mode", "auto") if intake_plan is not None else "auto"
    case = as_case(request)
    if contracts.validate("request", to_request(case)):
        return finish("rejected", reason="Invalid request after clarification")
    t2 = case["task"] == "rulespeak_validation"
    if t2:
        if backend is None:
            return finish("review", question={"text": "What wording states the intended obligation or permission?"})
    elif not case["input"]["spec"].get("examples"):
        return ask({"text": "What example input and expected result should the function satisfy?"}, source="example")
    if backend is None:
        return finish("unresolved", reason="No local candidate configured")
    try:
        record = comparison.attempt(
            case, path / "local", backend, retries=POLICY["repairs"], generation_mode=generation_mode
        )
        report["calls"].append(trace(record, path / "local"))
        if record["response"]["status"] != "resolved":
            if not escalate or not POLICY["escalations"]:
                return finish("unresolved", reason="Local checks failed and delegation is unavailable")
            if SECRET.search(json.dumps(report)):
                return finish("blocked", reason="Possible credentials in feedback")
            delegate._freeze(path / "escalation.json", report)
            record = comparison.attempt(case, path / "exchange", retries=0, generation_mode=generation_mode)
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
            return ask(item["questions"][0])
        return finish("review", output=output)
    if output["questions"]:
        return ask(output["questions"][0])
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


def follow_up(result, answer=None, examples=None, *, chosen_alternative=None):
    if result["status"] != "clarify" or (answer is None) == (chosen_alternative is None):
        raise ValueError("An open question and exactly one answer or chosen alternative are required")
    question = result["question"]
    if chosen_alternative is not None:
        if not isinstance(chosen_alternative, str) or chosen_alternative not in question.get("alternatives", []):
            raise ValueError("Choose an exact offered alternative")
        response = {"chosen_alternative": chosen_alternative}
    else:
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("A nonempty answer is required")
        response = {"answer": answer}
    plan = result.get("intake_plan")
    if plan is not None:
        assessment = explicit_intake.assess(result["request"], plan)
        if assessment["status"] not in ("ready", "clarify"):
            raise ValueError("Invalid prior intake state")
        if assessment["status"] == "clarify":
            if assessment["question"] != question or chosen_alternative is None:
                raise ValueError("Answer the declared intake choice with an offered alternative")
    elif result.get("question_source") == "intake":
        raise ValueError("The declared intake plan must be retained")
    request = deepcopy(result["request"])
    request["prior_request_id"] = request["request_id"]
    request["request_id"] = uuid4().hex
    request["submitted_at"] = datetime.now(UTC).isoformat()
    history = request.setdefault("clarifications", [])
    history.append({"round": len(history) + 1, "question": deepcopy(question), **response})
    if request["task"] == "rulespeak_validation":
        request["payload"]["statements"][0]["text"] = answer or chosen_alternative
    elif examples is not None:
        request["payload"]["spec"]["examples"] = deepcopy(examples)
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
    parser.add_argument(
        "--intake-plan", type=Path, help="Required J2 choices and optional generation_mode auto/implement (JSON)"
    )
    parser.add_argument("--ollama", help="Installed local tag, pinned by digest on the first call")
    parser.add_argument("--delegate", action="store_true", help="Queue one fresh Codex worker on local failure")
    parser.add_argument("--review", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", args.run_id):
        parser.error("Choose a short run name without path separators")
    path = STORE / args.run_id
    if path.is_symlink():
        parser.error("Use a dedicated directory")
    backend = settings = intake_plan = None
    try:
        if args.follow and args.intake_plan:
            parser.error("Follow-ups retain the previous intake plan; use a fresh request to change it")
        if args.intake_plan:
            intake_plan = json.loads(args.intake_plan.read_text(encoding="utf-8"))
            if not isinstance(intake_plan, dict):
                parser.error("An intake plan must be a JSON object")
        if args.fixture:
            if args.ollama:
                parser.error("Fixtures cannot use a live model")
            request, backend = fixture(args.fixture)
            settings = {"mode": "fixture"}
        elif args.request:
            request = json.loads(args.request.read_text(encoding="utf-8"))
        elif args.follow:
            previous = json.loads(args.follow.read_text(encoding="utf-8"))
            intake_plan = previous.get("intake_plan")
            print(json.dumps(previous["question"]["text"]))
            if previous["request"]["task"] == "js_generation":
                selection = previous.get("question_source") == "intake"
                if previous["question"].get("alternatives"):
                    print(json.dumps(previous["question"]["alternatives"], ensure_ascii=False))
                answer = input("Choose an exact alternative > " if selection else "Answer > ")
                examples = input("Revised examples as JSON (blank to keep) > ")
                response = {"chosen_alternative": answer} if selection else {"answer": answer}
                request = follow_up(previous, examples=json.loads(examples) if examples else None, **response)
            else:
                request = follow_up(previous, input("Revised statement > "))
        elif (path / "intake.json").exists():
            saved = json.loads((path / "intake.json").read_text(encoding="utf-8"))
            request = saved["request"]
            if intake_plan is None:
                intake_plan = saved.get("intake_plan")
        else:
            request = intake()
        if args.ollama and args.ollama not in screen.PRESETS["screen-j2-1"]["models"]:
            parser.error("Use a local candidate from the trial screen")
        if args.ollama:
            # A required intake question needs no model server or installed weights.
            readiness = explicit_intake.assess(request, intake_plan)
            if readiness["status"] == "ready":
                backend, settings = comparison.local_model(args.ollama, parser)
                settings["mode"] = "local"
        result = run(request, path, backend, settings=settings, escalate=args.delegate, intake_plan=intake_plan)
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
    except (OSError, ValueError, KeyError, subprocess.SubprocessError, sandbox.SandboxUnavailable) as exc:
        parser.error(f"Could not complete request ({type(exc).__name__}). Check input, runtime and run ID.")


if __name__ == "__main__":
    main()
