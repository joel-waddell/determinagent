"""Synthetic intake workflows through the real runner and sandbox; no model calls."""

import json
import sys
from copy import deepcopy

import pytest

from determinagent import demo
from determinagent.golden import to_request
from determinagent.models import FakeAdapter


def choice_plan(two=False):
    questions = [
        {
            "id": "array-end",
            "text": "Which end of the array supplies the result?",
            "alternatives": ["First element", "Last element"],
        }
    ]
    if two:
        questions.append(
            {
                "id": "empty-array",
                "text": "What should happen for an empty array?",
                "alternatives": ["Return null", "Throw RangeError"],
            }
        )
    return {"version": "1.0", "questions": questions}


def array_request():
    return to_request(
        {
            "id": "intake-engineering-array",
            "task": "js_generation",
            "input": {
                "spec": {
                    "name": "choose",
                    "params": [{"name": "values", "type": "Array<number>"}],
                    "returns": {"type": "number|null"},
                    "behavior": (
                        "Return an array element according to the caller's selected end. "
                        "Use the caller's empty-array policy when supplied."
                    ),
                    "examples": [{"args": [[7]], "returns": 7}],
                }
            },
        }
    )


def module_reply(code="export function choose(values) { return values[0]; }"):
    return {
        "code": code,
        "assumptions": [],
        "questions": [],
        "decision": {
            "mode": "implement",
            "settled": [
                {
                    "topic": "selected array end",
                    "source": {"path": "/clarifications/0/chosen_alternative", "quote": "First element"},
                }
            ],
            "open": [],
        },
    }


def question_reply():
    question = choice_plan()["questions"][0]
    return {
        "code": "",
        "assumptions": [],
        "questions": [{"text": question["text"], "alternatives": question["alternatives"]}],
        "decision": {
            "mode": "clarify",
            "settled": [],
            "open": [
                {
                    "topic": "array end",
                    "source": {
                        "path": "/payload/spec/behavior",
                        "quote": "Return an array element according to the caller's selected end.",
                    },
                    "question_index": 0,
                    "witness": {"args": [[2, 9]], "outcomes": [{"returns": 2}, {"returns": 9}]},
                }
            ],
        },
    }


def preanswered(plan, selections):
    request = array_request()
    request["prior_request_id"] = "previous-engineering-request"
    request["clarifications"] = [
        {"round": i + 1, "question": deepcopy(question), "chosen_alternative": selection}
        for i, (question, selection) in enumerate(zip(plan["questions"], selections, strict=True))
    ]
    return request


def test_declared_choice_blocks_inference_despite_valid_examples(tmp_path, monkeypatch):
    request, plan = array_request(), choice_plan()
    request_before, plan_before = deepcopy(request), deepcopy(plan)
    backend = FakeAdapter([])

    def forbidden_attempt(*args, **kwargs):
        pytest.fail("Neither local generation nor delegation may precede required intake")

    monkeypatch.setattr(demo.comparison, "attempt", forbidden_attempt)
    result = demo.run(request, tmp_path, backend, intake_plan=plan, escalate=True)

    assert result["status"] == "clarify"
    assert result["question"] == plan["questions"][0]
    assert result["intake_plan"] == plan
    assert not backend.calls and not result["calls"]
    assert not (tmp_path / "local").exists() and not (tmp_path / "exchange").exists()
    assert request == request_before and plan == plan_before
    frozen = json.loads((tmp_path / "intake.json").read_text())
    assert frozen["request"] == request and frozen["intake_plan"] == plan

    # Later caller edits cannot rewrite the already returned audit snapshot.
    request["payload"]["spec"]["behavior"] = "Changed after submission"
    plan["questions"][0]["alternatives"][0] = "Changed after submission"
    assert result["request"] == request_before
    assert result["intake_plan"] == plan_before


def test_selection_reaches_prompt_and_real_visible_execution(tmp_path):
    request, plan = array_request(), choice_plan()
    original = deepcopy(request)
    first = demo.run(request, tmp_path / "first", intake_plan=plan)
    before = deepcopy(first)
    examples = [{"args": [[7]], "returns": 7}, {"args": [[2, 9]], "returns": 2}]
    answered = demo.follow_up(first, chosen_alternative="First element", examples=examples)
    backend = FakeAdapter([module_reply()])

    result = demo.run(answered, tmp_path / "answered", backend, intake_plan=first["intake_plan"])

    assert result["status"] == "draft" and len(backend.calls) == 1
    assert answered["prior_request_id"] == request["request_id"]
    assert answered["request_id"] != request["request_id"]
    assert answered["clarifications"] == [
        {"round": 1, "question": plan["questions"][0], "chosen_alternative": "First element"}
    ]
    assert answered["payload"]["spec"]["behavior"] == original["payload"]["spec"]["behavior"]
    rendered = backend.calls[0]["messages"][0]["content"]
    assert json.dumps(answered["clarifications"], indent=2, ensure_ascii=False) in rendered
    execution = result["output"]["execution"]
    assert execution["parsed"] and not execution["violations"]
    assert [test["status"] for test in execution["tests"]] == ["pass", "pass"]
    assert result == demo.run(answered, tmp_path / "answered", backend, intake_plan=plan)
    assert len(backend.calls) == 1  # Frozen replay uses receipts, not another generation.
    assert request == original and first == before


def test_two_choices_complete_in_two_rounds_before_generation(tmp_path):
    request, plan = array_request(), choice_plan(two=True)
    code = "export function choose(values) { if (!values.length) throw new RangeError(); return values[0]; }"
    backend = FakeAdapter([module_reply(code)])
    first = demo.run(request, tmp_path / "one", backend, intake_plan=plan)
    second_request = demo.follow_up(first, chosen_alternative="First element")
    second = demo.run(second_request, tmp_path / "two", backend, intake_plan=plan)
    assert second["status"] == "clarify" and second["question"] == plan["questions"][1]
    assert not backend.calls
    examples = [{"args": [[2, 9]], "returns": 2}, {"args": [[]], "throws": "RangeError"}]
    third_request = demo.follow_up(second, chosen_alternative="Throw RangeError", examples=examples)
    third = demo.run(third_request, tmp_path / "three", backend, intake_plan=plan)

    assert third["status"] == "draft" and len(backend.calls) == 1
    assert [item["round"] for item in third_request["clarifications"]] == [1, 2]
    assert [item["chosen_alternative"] for item in third_request["clarifications"]] == [
        "First element",
        "Throw RangeError",
    ]
    assert third_request["prior_request_id"] == second_request["request_id"]
    assert all(test["status"] == "pass" for test in third["output"]["execution"]["tests"])


@pytest.mark.parametrize("bad_answer", ["out-of-list", "free-text", "changed-question", "conflicting", "duplicate"])
def test_invalid_or_conflicting_history_never_reaches_backend(tmp_path, bad_answer):
    plan = choice_plan()
    request = preanswered(plan, ["First element"])
    first = request["clarifications"][0]
    if bad_answer == "out-of-list":
        first["chosen_alternative"] = "Middle element"
    elif bad_answer == "free-text":
        first["answer"] = first.pop("chosen_alternative")
    elif bad_answer == "changed-question":
        first["question"]["text"] = "A different question with the same ID"
    else:
        duplicate = {**deepcopy(first), "round": 2}
        if bad_answer == "conflicting":
            duplicate["chosen_alternative"] = "Last element"
        request["clarifications"].append(duplicate)
    backend = FakeAdapter([])

    result = demo.run(request, tmp_path, backend, intake_plan=plan)

    assert result["status"] in {"rejected", "review"}
    assert not backend.calls and not result["calls"] and "output" not in result


@pytest.mark.parametrize(
    "kwargs",
    [
        {"chosen_alternative": "Middle element"},
        {"chosen_alternative": ""},
        {"answer": "First element"},
        {"answer": "Explain", "chosen_alternative": "First element"},
    ],
)
def test_follow_up_rejects_untyped_or_invalid_declared_selection(tmp_path, kwargs):
    first = demo.run(array_request(), tmp_path, intake_plan=choice_plan())
    before = deepcopy(first)
    with pytest.raises(ValueError):
        demo.follow_up(first, **kwargs)
    assert first == before


def test_existing_history_consumes_the_two_round_budget(tmp_path):
    request = array_request()
    request["prior_request_id"] = "earlier-engineering-request"
    request["clarifications"] = [
        {"round": 1, "question": {"text": "What input type?"}, "answer": "An array of numbers"},
        {"round": 2, "question": {"text": "May the input mutate?"}, "answer": "No"},
    ]
    backend = FakeAdapter([])

    result = demo.run(request, tmp_path, backend, intake_plan=choice_plan())

    assert result["status"] == "review" and result["reason"] == "CLARIFICATION_LIMIT"
    assert not backend.calls


def test_frozen_plan_and_answer_history_cannot_change_under_same_run_id(tmp_path):
    plan = choice_plan()
    request = preanswered(plan, ["First element"])
    backend = FakeAdapter([module_reply()])
    assert demo.run(request, tmp_path, backend, intake_plan=plan)["status"] == "draft"
    changed_plan = deepcopy(plan)
    changed_plan["questions"].append(choice_plan(two=True)["questions"][1])
    with pytest.raises(ValueError, match="changed"):
        demo.run(request, tmp_path, backend, intake_plan=changed_plan)
    changed_answer = deepcopy(request)
    changed_answer["clarifications"][0]["chosen_alternative"] = "Last element"
    with pytest.raises(ValueError, match="changed"):
        demo.run(changed_answer, tmp_path, backend, intake_plan=plan)
    assert len(backend.calls) == 1


def test_model_repeating_answered_question_cannot_become_a_draft(tmp_path):
    plan = choice_plan()
    request = preanswered(plan, ["First element"])
    backend = FakeAdapter([question_reply(), question_reply()])

    result = demo.run(request, tmp_path, backend, intake_plan=plan)

    assert result["status"] == "unresolved" and "output" not in result
    assert len(backend.calls) == 2
    assert result["calls"][0]["attempts"] == 2
    assert "repeats a question" in " ".join(result["calls"][0]["checks"]).lower()


def test_ineffective_repair_never_exports_failed_code(tmp_path):
    plan = choice_plan()
    request = preanswered(plan, ["First element"])
    request["payload"]["spec"]["examples"].append({"args": [[2, 9]], "returns": 2})
    wrong = module_reply("export function choose(values) { return values[values.length - 1]; }")
    backend = FakeAdapter([wrong, wrong])

    result = demo.run(request, tmp_path, backend, intake_plan=plan)

    assert result["status"] == "unresolved" and "output" not in result
    assert len(backend.calls) == 2 and result["calls"][0]["attempts"] == 2
    assert "expected" in " ".join(result["calls"][0]["checks"])


def test_model_question_keeps_alternatives_in_follow_up_history(tmp_path):
    first = demo.run(array_request(), tmp_path, FakeAdapter([question_reply()]))
    assert first["status"] == "clarify"
    assert first["question"]["alternatives"] == ["First element", "Last element"]
    answered = demo.follow_up(first, chosen_alternative="First element")
    assert answered["clarifications"][0]["question"] == first["question"]
    assert answered["clarifications"][0]["chosen_alternative"] == "First element"


def test_cli_follow_inherits_plan_and_typed_choice(tmp_path, monkeypatch):
    plan = choice_plan()
    request_file, plan_file = tmp_path / "request.json", tmp_path / "plan.json"
    request_file.write_text(json.dumps(array_request()))
    plan_file.write_text(json.dumps(plan))
    store = tmp_path / "receipts"
    monkeypatch.setattr(demo, "STORE", store)
    monkeypatch.setattr(sys, "argv", ["demo", "first", "--request", str(request_file), "--intake-plan", str(plan_file)])
    demo.main()
    first = json.loads((store / "first/result.json").read_text())
    assert first["status"] == "clarify" and not first["calls"]
    answers = iter(["First element", ""])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    monkeypatch.setattr(sys, "argv", ["demo", "follow", "--follow", str(store / "first/result.json")])
    demo.main()
    result = json.loads((store / "follow/result.json").read_text())
    assert result["status"] == "unresolved"  # No live candidate configured by this offline test.
    assert result["intake_plan"] == plan
    assert result["request"]["clarifications"][0]["chosen_alternative"] == "First element"
    assert result["request"]["prior_request_id"] == first["request"]["request_id"]


def test_cli_follow_cannot_replace_its_frozen_plan(tmp_path, monkeypatch):
    previous = demo.run(array_request(), tmp_path / "initial", intake_plan=choice_plan())
    previous_file = tmp_path / "previous.json"
    previous_file.write_text(json.dumps(previous))
    plan_file = tmp_path / "replacement.json"
    plan_file.write_text(json.dumps(choice_plan(two=True)))
    monkeypatch.setattr(demo, "STORE", tmp_path / "receipts")
    monkeypatch.setattr(
        sys, "argv", ["demo", "follow", "--follow", str(previous_file), "--intake-plan", str(plan_file)]
    )
    with pytest.raises(SystemExit) as exc:
        demo.main()
    assert exc.value.code == 2
    assert not (tmp_path / "receipts/follow").exists()


def test_cli_pending_choice_does_not_require_a_live_candidate(tmp_path, monkeypatch):
    request_file, plan_file = tmp_path / "request.json", tmp_path / "plan.json"
    request_file.write_text(json.dumps(array_request()))
    plan_file.write_text(json.dumps(choice_plan()))
    monkeypatch.setattr(demo, "STORE", tmp_path / "receipts")

    def forbidden_candidate(*args, **kwargs):
        pytest.fail("A missing intake choice must be displayed before backend setup")

    monkeypatch.setattr(demo.comparison, "local_model", forbidden_candidate)
    monkeypatch.setattr(
        sys,
        "argv",
        ["demo", "pending", "--request", str(request_file), "--intake-plan", str(plan_file), "--ollama", "qwen3:8b"],
    )
    demo.main()
    result = json.loads((tmp_path / "receipts/pending/result.json").read_text())
    assert result["status"] == "clarify" and not result["calls"]
