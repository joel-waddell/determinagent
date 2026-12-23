"""The declared-choice gate is one JS implementation, called through Python."""

import copy
import json
import subprocess

import pytest

from determinagent import intake, sandbox
from determinagent.golden import to_request


def declaration():
    return {
        "version": "1.0",
        "questions": [{"id": "tie", "text": "Which tied entry wins?", "alternatives": ["First entry", "Last entry"]}],
    }


def request():
    return to_request(
        {
            "id": "intake-fixture",
            "task": "js_generation",
            "input": {
                "spec": {
                    "name": "select",
                    "params": [{"name": "entries", "type": "Array<object>"}],
                    "returns": {"type": "object"},
                    "behavior": "Choose an entry with the lowest value.",
                }
            },
        }
    )


def test_bridge_transitions_and_preserves_input():
    plan, req = declaration(), request()
    before = copy.deepcopy((plan, req))
    first = intake.assess(req, plan)
    assert first == {
        "status": "clarify",
        "reason": "INTAKE_REQUIRED_CHOICE",
        "answered": [],
        "question": plan["questions"][0],
    }
    assert (plan, req) == before
    req["prior_request_id"] = "previous"
    req["clarifications"] = [{"round": 1, "question": first["question"], "chosen_alternative": "Last entry"}]
    assert intake.assess(req, plan) == {"status": "ready", "reason": None, "answered": ["tie"]}
    assert intake.validate_plan(plan) == []
    assert intake.validate_plan({"version": "unknown", "questions": []})


@pytest.mark.parametrize("plan", [{}, [], False, {"version": "1.0", "questions": [None]}])
def test_malformed_plans_are_rejected_not_treated_as_absent(plan):
    assert intake.assess(request(), plan)["reason"] == "INTAKE_PLAN_INVALID"


def test_no_plan_has_no_new_runtime_dependency(monkeypatch):
    monkeypatch.setattr(intake, "_call", lambda value: pytest.fail("No plan must not invoke the bridge"))
    assert intake.assess(request(), None) == {"status": "ready", "reason": None, "answered": []}


def test_nonfinite_or_non_json_input_fails_before_spawn(monkeypatch):
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: pytest.fail("Invalid data must not reach Node"))
    for value in [float("nan"), float("inf"), {1, 2}]:
        with pytest.raises(ValueError, match="finite JSON"):
            intake.assess(request(), value)


def test_bridge_failures_are_explicit_and_do_not_echo_private_details(monkeypatch):
    def unavailable(*args, **kwargs):
        raise FileNotFoundError("private machine path")

    monkeypatch.setattr(subprocess, "run", unavailable)
    with pytest.raises(sandbox.SandboxUnavailable, match="could not run"):
        intake.assess(request(), declaration())
    monkeypatch.setattr(
        subprocess, "run", lambda *args, **kwargs: subprocess.CompletedProcess(args=[], returncode=2, stderr="secret")
    )
    with pytest.raises(sandbox.SandboxUnavailable, match="did not return"):
        intake.assess(request(), declaration())


def test_python_and_direct_js_assessment_match():
    plan, req = declaration(), request()
    cli = sandbox.js_root() / "js/bin/trial-intake.js"
    result = subprocess.run(
        [sandbox._node(), str(cli)],
        input=json.dumps({"request": req, "plan": plan}),
        text=True,
        capture_output=True,
        check=True,
    )
    assert intake.assess(req, plan) == json.loads(result.stdout)
