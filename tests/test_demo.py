"""Local integration only. No live models, Kaggle jobs or challenge access."""

import json
import sys
from pathlib import Path

import pytest
import yaml

from determinagent import demo
from determinagent.golden import to_request
from determinagent.models import FakeAdapter, ModelError


def statement(text):
    return to_request({"id": "review-1", "task": "rulespeak_validation", "input": {"statement": text}})


def test_replay_routes():
    requests, rules = [], []
    for batch, task, rule, n in [
        ("j2-pilot", "js_generation", "generate-function", 27),
        ("pilot", "rulespeak_validation", "review-statement", 20),
    ]:
        cases = yaml.safe_load(Path(f"golden/v1/{batch}.yaml").read_text(encoding="utf-8"))["cases"]
        inputs = [to_request(c) for c in cases if c["task"] == task and c["split"] == "dev"]
        assert len(inputs) == n
        requests.extend(inputs)
        rules.extend([rule] * n)
    unsupported = to_request(dict(id="t1", task="rulespeak_generation", input={"intent": "One line", "vocabulary": []}))
    requests.extend([None, {}, {**requests[0], "task": "rulespeak_validation"}, unsupported])
    rules.extend(["invalid"] * 3 + ["out-of-scope"])
    first = demo.route(requests)
    assert first == demo.route(requests)
    assert [d["rule"] for d in first] == rules


def test_malformed_no_model(tmp_path):
    backend = FakeAdapter([])
    result = demo.run({}, tmp_path, backend)
    assert result["status"] == "rejected" and not backend.calls
    result = demo.run(statement("API_KEY=fakevalue"), tmp_path / "private", backend)
    assert result["status"] == "rejected" and not (tmp_path / "private").exists()


def test_repair_replay(tmp_path):
    request, backend = demo.fixture("repair")
    result = demo.run(request, tmp_path, backend)
    assert result["status"] == "draft" and result["calls"][0]["attempts"] == 2
    assert "schema" in result["calls"][0]["checks"][0]
    assert len(result["output"]["execution"]["tests"]) == 2
    assert result == demo.run(request, tmp_path, backend)
    assert len(backend.calls) == 2
    with pytest.raises(ValueError, match="changed"):
        demo.run(request, tmp_path, backend, escalate=True)


def test_ask_then_stop(tmp_path):
    request, backend = demo.fixture("draft")
    examples = request["payload"]["spec"].pop("examples")
    first = demo.run(request, tmp_path / "first", backend)
    assert first["status"] == "clarify" and not backend.calls
    second = demo.follow_up(first, "Three should give six", examples)
    assert second["prior_request_id"] == request["request_id"]
    assert demo.run(second, tmp_path / "second", backend)["status"] == "draft"
    assert "Three should give six" in backend.calls[0]["messages"][0]["content"]
    result = first
    for i in range(2):
        result = demo.run(demo.follow_up(result, "Unknown"), tmp_path / str(i), backend)
    assert result["reason"] == "CLARIFICATION_LIMIT" and result["status"] == "review"
    assert len(backend.calls) == 1


@pytest.mark.parametrize("outcome", ["success", "timeout", "malformed"])
def test_single_delegation(tmp_path, outcome):
    request, backend = demo.fixture("escalate")
    result = demo.run(request, tmp_path, backend, escalate=True)
    assert result["status"] == "pending"
    stem = result["request_stem"]
    directory = tmp_path / "exchange"
    assert len(json.loads((directory / f"{stem}.request.json").read_text())["messages"]) == 1
    if outcome == "timeout":
        (directory / f"{stem}.timeout.json").write_text(json.dumps({"request": stem, "status": "timeout"}))
    else:
        reply = next(iter(demo.fixture("draft")[1].replies)) if outcome == "success" else {}
        (directory / f"{stem}.reply.txt").write_text(json.dumps(reply))
    result = demo.run(request, tmp_path, backend, escalate=True)
    assert result["status"] == ("draft" if outcome == "success" else "unresolved")
    assert [stage["attempts"] for stage in result["calls"]] == [2, 1]
    assert len(backend.calls) == 2


def test_unavailable_and_blocked(tmp_path):
    request, _ = demo.fixture("draft")
    assert demo.run(request, tmp_path / "a")["status"] == "unresolved"
    error = FakeAdapter([ModelError("private backend detail")])
    result = demo.run(request, tmp_path / "b", error)
    assert result["status"] == "unresolved" and "private backend" not in json.dumps(result)
    invalid = {
        "code": "export function double(x) { return Date.now() }",
        "assumptions": [],
        "questions": [],
        "decision": {
            "mode": "implement",
            "settled": [{"topic": "result", "source": {"path": "/payload/spec/behavior", "quote": "Return twice x."}}],
            "open": [],
        },
    }
    result = demo.run(request, tmp_path / "c", FakeAdapter([invalid, invalid]))
    assert result["status"] == "unresolved" and "output" not in result


def test_human_review(tmp_path):
    original = "The system shall check each order."
    result = demo.run(statement(original), tmp_path)
    assert result["status"] == "review" and result["route"]["evidence"]["findings"]
    assert "reviewer_decision" not in result
    for action in ("accept", "decline"):
        assert demo.review(result, action)["reviewer_decision"] == action
    corrected = demo.review(result, "correct", "Each order must have at least one item.")
    assert corrected["request"]["payload"]["statements"][0]["text"] == original
    assert corrected["correction_check"]["outcome"]["form"] == "conforms"
    with pytest.raises(ValueError):
        demo.review(result, "correct")


def test_review_cli(tmp_path, monkeypatch):
    answers = iter(["t2", "An order should be processed soon.", "decline"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    monkeypatch.setattr(demo, "STORE", tmp_path)
    monkeypatch.setattr(sys, "argv", ["demo", "trial", "--review"])
    demo.main()
    export = json.loads((tmp_path / "trial/export.json").read_text())
    assert export["reviewer_decision"] == "decline" and export["question"] and not export["calls"]


def test_t2_model_question_and_answer(tmp_path):
    reply = {
        "form": "undetermined",
        "rationale": "Timing is open.",
        "rs_refs": [],
        "questions": [{"text": "Which deadline applies?", "alternatives": []}],
    }
    first = demo.run(statement("Each order must be processed soon."), tmp_path / "one", FakeAdapter([reply]))
    assert first["status"] == "clarify"
    next_request = demo.follow_up(first, "Each order must be processed within two days.")
    result = demo.run(next_request, tmp_path / "two", FakeAdapter([{**reply, "form": "conforms", "questions": []}]))
    assert result["status"] == "review"
    assert result["output"]["results"][0]["fidelity"] == "unverified"
    assert result["request"]["prior_request_id"] == "review-1"
    assert "two days" in result["request"]["clarifications"][0]["answer"]


def test_blocked_module_not_exported(tmp_path):
    request, _ = demo.fixture("draft")
    code = "export function double(x) { return typeof process === 'object' ? 0 : 2 * x }"
    result = demo.run(
        request,
        tmp_path,
        FakeAdapter(
            [
                {
                    "code": code,
                    "questions": [],
                    "assumptions": [],
                    "decision": {
                        "mode": "implement",
                        "settled": [
                            {
                                "topic": "result",
                                "source": {"path": "/payload/spec/behavior", "quote": "Return twice x."},
                            }
                        ],
                        "open": [],
                    },
                }
            ]
            * 2
        ),
    )
    assert result["status"] == "unresolved" and "output" not in result
    assert result["calls"][0]["checks"]


def test_j2_demo_preserves_typed_clarification_history():
    request, _ = demo.fixture("draft")
    request["clarifications"] = [{"round": 1, "question": {"text": "Which scale?"}, "answer": "Two."}]
    request["prior_request_id"] = "earlier"
    case = demo.as_case(request)
    assert case["input"]["spec"] == request["payload"]["spec"]
    assert case["input"]["clarifications"] == request["clarifications"]
    assert case["input"]["prior_request_id"] == "earlier"
    case["input"]["clarifications"][0]["answer"] = "changed"
    assert request["clarifications"][0]["answer"] == "Two."
