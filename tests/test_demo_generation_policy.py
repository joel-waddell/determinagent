"""Scripted engineering workflows, never live-model quality or golden labels."""

import json
import sys
from copy import deepcopy

import jsonschema
import pytest

from determinagent import demo
from determinagent.golden import to_request
from determinagent.models import FakeAdapter


class InspectingAdapter(FakeAdapter):
    def __post_init__(self):
        super().__post_init__()
        self.schemas = []

    def complete(self, system, messages, schema, schema_name):
        self.schemas.append(deepcopy(schema))
        return super().complete(system, messages, schema, schema_name)


def array_request():
    return to_request(
        {
            "id": "engineering-generation-policy",
            "task": "js_generation",
            "input": {
                "spec": {
                    "name": "choose",
                    "params": [{"name": "values", "type": "number[]"}],
                    "returns": {"type": "number"},
                    "behavior": "Return the caller-selected end of a nonempty array of numbers.",
                    "examples": [{"args": [[7]], "returns": 7}],
                }
            },
        }
    )


def choice_plan(mode="implement"):
    return {
        "version": "1.0",
        "generation_mode": mode,
        "questions": [
            {
                "id": "end",
                "text": "Which end supplies the value?",
                "alternatives": ["First element", "Last element"],
            }
        ],
    }


def implementation(choice="First element", *, bad_code=False, bad_citation=False):
    index = "values.length - 1" if (choice == "Last element") != bad_code else "0"
    return {
        "code": f"export function choose(values) {{ return values[{index}]; }}",
        "assumptions": [],
        "questions": [],
        "decision": {
            "mode": "implement",
            "settled": [
                {
                    "topic": "selected end",
                    "source": {
                        "path": "/clarifications/0/answer" if bad_citation else "/clarifications/0/chosen_alternative",
                        "quote": choice,
                    },
                }
            ],
            "open": [],
        },
    }


def unresolved_choice():
    return {
        "code": "",
        "assumptions": [],
        "questions": [{"text": "Choose an end?", "alternatives": ["First", "Last"]}],
        "decision": {
            "mode": "clarify",
            "settled": [],
            "open": [
                {
                    "topic": "end",
                    "source": {"path": "/payload/spec/behavior", "quote": "caller-selected end"},
                    "question_index": 0,
                    "witness": {"args": [[3, 8]], "outcomes": [{"returns": 3}, {"returns": 8}]},
                }
            ],
        },
    }


def answered_request(tmp_path, choice="First element"):
    first = demo.run(array_request(), tmp_path / "waiting", intake_plan=choice_plan())
    assert first["status"] == "clarify" and first["question_source"] == "intake"
    assert first["calls"] == []
    request = demo.follow_up(
        first,
        chosen_alternative=choice,
        examples=[{"args": [[7]], "returns": 7}, {"args": [[3, 8]], "returns": 3 if choice == "First element" else 8}],
    )
    return first, request


@pytest.mark.parametrize("choice", ["First element", "Last element"])
def test_selected_policy_reaches_generation_and_checked_draft(tmp_path, choice):
    backend = InspectingAdapter([implementation(choice)])
    waiting = demo.run(array_request(), tmp_path / "waiting", backend, intake_plan=choice_plan())
    assert waiting["status"] == "clarify" and not backend.calls
    request = demo.follow_up(
        waiting,
        chosen_alternative=choice,
        examples=[{"args": [[3, 8]], "returns": 3 if choice == "First element" else 8}],
    )
    before = deepcopy(request)

    result = demo.run(request, tmp_path / "answered", backend, intake_plan=waiting["intake_plan"])

    assert result["status"] == "draft" and len(backend.calls) == 1
    assert request == before and result["intake_plan"]["generation_mode"] == "implement"
    assert all(test["status"] == "pass" for test in result["output"]["execution"]["tests"])
    assert result["calls"][0]["prompt"] == "v1/1.3.0"
    assert choice in backend.calls[0]["messages"][0]["content"]
    schema = json.dumps(backend.schemas[0])
    assert "/clarifications/0/chosen_alternative" in schema
    assert "/clarifications/0/answer" not in schema
    assert demo.run(request, tmp_path / "answered", backend, intake_plan=choice_plan()) == result
    assert len(backend.calls) == 1  # The frozen receipts replay without another call.


@pytest.mark.parametrize(
    "plan", [None, {"version": "1.0", "questions": []}, {"version": "1.0", "questions": [], "generation_mode": "auto"}]
)
def test_missing_or_empty_plan_does_not_declare_requirements_complete(tmp_path, plan):
    backend = FakeAdapter([unresolved_choice()])

    result = demo.run(array_request(), tmp_path, backend, intake_plan=plan)

    assert result["status"] == "clarify" and result["question_source"] == "model"
    assert len(backend.calls) == 1 and "output" not in result


@pytest.mark.parametrize("corrected", [True, False])
def test_explicit_implementation_mode_repairs_question_or_stays_unresolved(tmp_path, corrected):
    # The caller explicitly selects implementation mode. This is not inferred
    # from the existence of examples or an empty required-choice list.
    request = array_request()
    request["payload"]["spec"]["behavior"] = "Return the first element of a nonempty array of numbers."
    good = implementation()
    good["decision"]["settled"][0]["source"] = {"path": "/payload/spec/behavior", "quote": "first element"}
    question = unresolved_choice()
    question["decision"]["open"][0]["source"]["quote"] = "first element"
    backend = FakeAdapter([question, good if corrected else question])
    plan = {"version": "1.0", "questions": [], "generation_mode": "implement"}

    result = demo.run(request, tmp_path, backend, intake_plan=plan)

    assert len(backend.calls) == 2 and result["calls"][0]["attempts"] == 2
    assert "implement" in backend.calls[1]["messages"][-1]["content"]
    assert result["status"] == ("draft" if corrected else "unresolved")
    assert ("output" in result) == corrected


@pytest.mark.parametrize("corrected", [True, False])
def test_bad_citation_requires_a_real_correction_before_handoff(tmp_path, corrected):
    first, request = answered_request(tmp_path, "Last element")
    bad = implementation("Last element", bad_citation=True)
    good = implementation("Last element")
    backend = FakeAdapter([bad, good if corrected else bad])

    result = demo.run(request, tmp_path / "answered", backend, intake_plan=first["intake_plan"])

    assert len(backend.calls) == 2
    feedback = backend.calls[1]["messages"][-1]["content"]
    assert "/clarifications/0/chosen_alternative" in feedback and "Last element" in feedback
    assert result["status"] == ("draft" if corrected else "unresolved")
    assert ("output" in result) == corrected
    # The bad first response is retained as received, not silently repaired.
    assert json.loads(backend.calls[1]["messages"][-2]["content"]) == bad


@pytest.mark.parametrize("corrected", [True, False])
def test_visible_failure_repair_preserves_budget_and_real_sandbox(tmp_path, corrected):
    first, request = answered_request(tmp_path)
    bad, good = implementation(bad_code=True), implementation()
    backend = FakeAdapter([bad, good if corrected else bad])

    result = demo.run(request, tmp_path / "answered", backend, intake_plan=first["intake_plan"])

    assert len(backend.calls) == 2 and result["calls"][0]["attempts"] == 2
    feedback = backend.calls[1]["messages"][-1]["content"]
    assert "Visible repair evidence" in feedback
    assert '"args"' in feedback and "3" in feedback and "8" in feedback
    assert '"expected"' in feedback and '"report"' in feedback
    assert result["status"] == ("draft" if corrected else "unresolved")
    if corrected:
        assert all(test["status"] == "pass" for test in result["output"]["execution"]["tests"])
    else:
        assert "output" not in result
        assert "expected" in " ".join(result["calls"][0]["checks"])


def test_implementation_policy_cannot_change_under_a_frozen_run(tmp_path):
    first, request = answered_request(tmp_path)
    backend = FakeAdapter([implementation()])
    result = demo.run(request, tmp_path / "answered", backend, intake_plan=first["intake_plan"])
    assert result["status"] == "draft"

    with pytest.raises(ValueError, match="changed"):
        demo.run(request, tmp_path / "answered", backend, intake_plan=choice_plan("auto"))
    assert len(backend.calls) == 1


def test_implementation_policy_does_not_bypass_missing_visible_examples(tmp_path):
    request = array_request()
    request["payload"]["spec"].pop("examples")
    backend = FakeAdapter([])
    plan = {"version": "1.0", "questions": [], "generation_mode": "implement"}

    result = demo.run(request, tmp_path, backend, intake_plan=plan)

    assert result["status"] == "clarify" and result["question_source"] == "example"
    assert not backend.calls and not result["calls"]


def test_cli_follow_inherits_policy_and_uses_checked_generation(tmp_path, monkeypatch):
    first, _ = answered_request(tmp_path)
    first_file = tmp_path / "waiting/result.json"
    store = tmp_path / "receipts"
    backend = FakeAdapter([implementation()])
    monkeypatch.setattr(demo, "STORE", store)
    monkeypatch.setattr(demo.comparison, "local_model", lambda *args: (backend, {"mode": "scripted-engineering"}))
    answers = iter(["First element", ""])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    monkeypatch.setattr(sys, "argv", ["demo", "follow", "--follow", str(first_file), "--ollama", "qwen3:8b"])

    demo.main()

    result = json.loads((store / "follow/result.json").read_text())
    assert result["status"] == "draft" and len(backend.calls) == 1
    assert result["intake_plan"] == first["intake_plan"]
    assert result["intake_plan"]["generation_mode"] == "implement"
    assert result["request"]["clarifications"][0]["chosen_alternative"] == "First element"
    assert result["calls"][0]["prompt"] == "v1/1.3.0"


def test_implementation_policy_survives_escalation_packet_and_handoff(tmp_path):
    first, request = answered_request(tmp_path)
    bad, good = implementation(bad_code=True), implementation()
    backend = FakeAdapter([bad, bad])
    directory = tmp_path / "answered"

    pending = demo.run(request, directory, backend, intake_plan=first["intake_plan"], escalate=True)

    assert pending["status"] == "pending" and len(backend.calls) == 2
    exchange = directory / "exchange"
    packet = json.loads((exchange / f"{pending['request_stem']}.request.json").read_text())
    jsonschema.validate(good, packet["schema"])
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(unresolved_choice(), packet["schema"])
    identity = json.loads(next(exchange.glob("*.attempt.json")).read_text())
    assert identity["generation_mode"] == "implement" and identity["retries"] == 0

    # This is a scripted exchange reply, not an agent invocation or model call.
    (exchange / f"{pending['request_stem']}.reply.txt").write_text(json.dumps(good))
    result = demo.run(request, directory, backend, intake_plan=first["intake_plan"], escalate=True)

    assert result["status"] == "draft" and len(backend.calls) == 2
    assert [call["attempts"] for call in result["calls"]] == [2, 1]
    assert all(call["generation_mode"] == "implement" for call in result["calls"])
    assert all(test["status"] == "pass" for test in result["output"]["execution"]["tests"])


def test_visible_repair_packet_never_uses_hidden_scorer_fields(tmp_path):
    _, request = answered_request(tmp_path)
    case = demo.as_case(request)
    case["expected"] = {
        "hidden_tests": [{"name": "HIDDEN_REPAIR_SENTINEL", "args": [[55]], "returns": 55}],
        "reference_solution": "REFERENCE_REPAIR_SENTINEL",
        "open_questions": ["LABEL_REPAIR_SENTINEL"],
    }
    backend = FakeAdapter([implementation(bad_code=True), implementation()])

    result = demo.comparison.attempt(case, tmp_path / "attempt", backend, retries=1, generation_mode="implement")

    assert result["response"]["status"] == "resolved" and len(backend.calls) == 2
    sent = json.dumps(backend.calls)
    assert all(
        marker not in sent
        for marker in ["HIDDEN_REPAIR_SENTINEL", "REFERENCE_REPAIR_SENTINEL", "LABEL_REPAIR_SENTINEL"]
    )
