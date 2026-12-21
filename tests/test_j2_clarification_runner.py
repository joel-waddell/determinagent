"""Scripted engineering regressions, not small-model quality measurements."""

import copy
import json

import pytest

from determinagent import contracts, sandbox
from determinagent.eval import runner
from determinagent.models import FakeAdapter


class SchemaAdapter(FakeAdapter):
    def __post_init__(self):
        super().__post_init__()
        self.schemas = []

    def complete(self, system, messages, schema, schema_name):
        self.schemas.append(copy.deepcopy(schema))
        return super().complete(system, messages, schema, schema_name)


def case(*, settled=False):
    spec = {
        "name": "double" if settled else "bestId",
        "params": [{"name": "x" if settled else "records", "type": "number" if settled else "object[]"}],
        "returns": {"type": "number" if settled else "string"},
        "behavior": "Return twice x." if settled else "Return the id of a record with the greatest score.",
        "examples": [{"args": [3], "returns": 6}] if settled else [],
    }
    return {"id": "engineering-clarification", "task": "js_generation", "input": {"spec": spec}}


def clarification():
    return {
        "code": "",
        "assumptions": [],
        "questions": [{"text": "Which tied record wins?", "alternatives": ["First record", "Last record"]}],
        "decision": {
            "mode": "clarify",
            "settled": [],
            "open": [
                {
                    "topic": "tie selection",
                    "source": {"path": "/payload/spec/behavior", "quote": "greatest score"},
                    "question_index": 0,
                    "witness": {
                        "args": [[{"id": "a", "score": 4}, {"id": "b", "score": 4}]],
                        "outcomes": [{"returns": "a"}, {"returns": "b"}],
                    },
                }
            ],
        },
    }


def implementation():
    return {
        "code": "export function double(x) { return x * 2; }",
        "assumptions": [],
        "questions": [],
        "decision": {
            "mode": "implement",
            "settled": [{"topic": "arithmetic", "source": {"path": "/payload/spec/behavior", "quote": "twice x"}}],
            "open": [],
        },
    }


def test_grounded_question_resolves_without_executing_witness(monkeypatch):
    monkeypatch.setattr(runner, "_visible_report", lambda *args: pytest.fail("clarification must not execute"))
    reply = clarification()
    fake = SchemaAdapter([reply])
    record = runner.run_case(case(), fake)
    assert record["response"]["status"] == "resolved"
    assert record["decision"] == record["attempt_diagnostics"][0]["decision"] == reply["decision"]
    assert record["response"]["output"]["questions"][0]["alternatives"] == ["First record", "Last record"]
    assert "decision" not in record["response"]["output"]
    assert contracts.validate("response", record["response"]) == []
    assert fake.calls[0]["schema_name"] == "js_generation"
    assert "decision" in fake.schemas[0]["required"]


def test_implementation_uses_existing_visible_checks():
    record = runner.run_case(case(settled=True), FakeAdapter([implementation()]))
    assert record["response"]["status"] == "resolved"
    execution = record["response"]["output"]["execution"]
    assert sandbox.accepted(execution)
    assert [t["name"] for t in execution["tests"]] == ["example 1"]
    assert contracts.validate("response", record["response"]) == []


def test_unsupported_quote_repairs_and_preserves_both_decisions(monkeypatch):
    monkeypatch.setattr(runner, "_visible_report", lambda *args: pytest.fail("clarification must not execute"))
    bad, good = clarification(), clarification()
    bad["decision"]["open"][0]["source"]["quote"] = "not supplied by caller"
    fake = FakeAdapter([bad, good])
    record = runner.run_case(case(), fake, retries=1)
    assert record["response"]["status"] == "resolved" and record["attempts"] == 2
    assert record["attempt_diagnostics"][0]["problem_count"] > 0
    assert record["attempt_diagnostics"][0]["decision"] == bad["decision"]
    assert record["attempt_diagnostics"][1]["decision"] == good["decision"]
    assert "quote" in fake.calls[1]["messages"][-1]["content"].lower()


def test_open_decision_cannot_execute_implementation(monkeypatch):
    monkeypatch.setattr(runner, "_visible_report", lambda *args: pytest.fail("inconsistent decision must not execute"))
    bad = clarification()
    bad["code"] = "export function bestId(records) { return records[0].id; }"
    record = runner.run_case(case(), FakeAdapter([bad]), retries=0)
    assert record["response"]["status"] == "violated"
    assert record["attempt_diagnostics"][0]["problem_count"] > 0


def test_missing_decision_requires_schema_repair():
    bad = {k: v for k, v in clarification().items() if k != "decision"}
    record = runner.run_case(case(), FakeAdapter([bad]), retries=0)
    assert record["response"]["reason_code"] == "OUTPUT_SCHEMA_INVALID"
    assert record["attempt_diagnostics"][0]["decision_omitted"] == "missing, malformed or oversized"
    assert "decision" not in record


@pytest.mark.parametrize("variant", ["1.0.0", "1.1.0"])
def test_legacy_prompts_keep_original_reply_contract(variant, monkeypatch):
    monkeypatch.setattr(sandbox, "clarification_problems", lambda *args: pytest.fail("legacy schema must stay legacy"))
    legacy = {k: v for k, v in clarification().items() if k != "decision"}
    fake = SchemaAdapter([legacy])
    record = runner.run_case(case(), fake, prompt_variant=variant)
    assert record["prompt_version"] == f"v1/{variant}"
    assert record["response"]["status"] == "resolved"
    assert set(fake.schemas[0]["required"]) == {"code", "assumptions", "questions"}
    assert fake.schemas[0] == runner.LEGACY_J2_REPLY_SCHEMA
    assert "decision" not in record
    assert "decision" not in record["attempt_diagnostics"][0]
    assert runner.run([case()], FakeAdapter([legacy]), prompt_variant=variant)[0]["prompt_version"] == f"v1/{variant}"


@pytest.mark.parametrize("variant", ["1.2.0", "unknown", "1.3.0"])
def test_unknown_or_nonhistorical_variant_rejected_before_calls(variant):
    fake = FakeAdapter([])
    with pytest.raises(ValueError, match="archived J2"):
        runner.run_case(case(), fake, prompt_variant=variant)
    assert fake.calls == []


def test_schema_dispatch_rejects_unknown_j2_version():
    with pytest.raises(ValueError, match="unsupported J2"):
        runner.reply_schema("js_generation", "v1/9.9.9")
    assert runner.reply_schema("rulespeak_validation", "v1/anything") is runner.REPLY_SCHEMAS["rulespeak_validation"]
    with pytest.raises(ValueError, match="archived J2"):
        runner.prepare({"task": "rulespeak_validation"}, prompt_variant="1.1.0")


def test_answered_question_is_rejected_but_unrelated_new_question_survives(monkeypatch):
    monkeypatch.setattr(runner, "_visible_report", lambda *args: pytest.fail("clarification must not execute"))
    c = case()
    c["input"]["clarifications"] = [
        {"round": 1, "question": {"text": "  WHICH tied record wins?  "}, "answer": "First record"}
    ]
    c["input"]["spec"]["behavior"] += " Records without a score have unspecified handling."
    bad, good = clarification(), clarification()
    good["questions"][0] = {
        "text": "Should records without scores be retained or rejected?",
        "alternatives": ["Keep record", "Reject input"],
    }
    good["decision"]["open"][0].update(
        topic="missing scores",
        source={"path": "/payload/spec/behavior", "quote": "without a score"},
        witness={"args": [[{"id": "a"}]], "outcomes": [{"returns": "a"}, {"throws": "TypeError"}]},
    )
    fake = FakeAdapter([bad, good])
    record = runner.run_case(c, fake, retries=1)
    assert record["attempts"] == 2 and record["response"]["status"] == "resolved"
    assert "First record" in fake.calls[0]["messages"][0]["content"]
    assert record["attempt_diagnostics"][0]["problem_count"] > 0


def test_hidden_labels_and_tests_do_not_enter_prompt_or_feedback():
    c = case()
    c["expected"] = {"behavior": "HIDDEN_LABEL_SENTINEL", "hidden_tests": [{"name": "HIDDEN_TEST_SENTINEL"}]}
    bad = clarification()
    bad["decision"]["open"][0]["source"]["path"] = "/expected/hidden_tests/0/name"
    fake = FakeAdapter([bad, clarification()])
    record = runner.run_case(c, fake, retries=1)
    assert record["response"]["status"] == "resolved"
    payload = json.dumps(fake.calls)
    assert "HIDDEN_LABEL_SENTINEL" not in payload and "HIDDEN_TEST_SENTINEL" not in payload


def test_nonfinite_witness_is_rejected_without_node(monkeypatch):
    monkeypatch.setattr(sandbox, "available", lambda: True)
    monkeypatch.setattr(
        sandbox.subprocess, "run", lambda *args, **kwargs: pytest.fail("non-JSON data must not reach Node")
    )
    bad = clarification()
    bad["decision"]["open"][0]["witness"]["outcomes"][0]["returns"] = float("nan")
    assert sandbox.clarification_problems(bad, runner.prepare(case())[0]) == [
        "the decision record must contain only finite JSON values"
    ]


@pytest.mark.parametrize("constant", ["NaN", "Infinity", "-Infinity"])
def test_nonfinite_reply_enters_normal_schema_repair(constant):
    bad = json.dumps(clarification()).replace('"returns": "a"', '"returns": ' + constant, 1)
    fake = FakeAdapter([bad, clarification()])
    record = runner.run_case(case(), fake, retries=1)
    assert record["attempts"] == 2 and record["response"]["status"] == "resolved"
    assert "finite JSON" in fake.calls[1]["messages"][-1]["content"]
    failed = runner.run_case(case(), FakeAdapter([bad]), retries=0)
    assert failed["response"]["reason_code"] == "OUTPUT_SCHEMA_INVALID"


def test_js_witness_objects_do_not_receive_rulespeak_cleanup():
    reply = clarification()
    reply["decision"]["open"][0]["witness"]["outcomes"] = [
        {"returns": {"rs_refs": ["RS-01 form"]}},
        {"returns": {"rs_refs": ["RS-02 something"]}},
    ]
    record = runner.run_case(case(), FakeAdapter([reply]))
    assert record["response"]["status"] == "resolved"
    assert record["decision"]["open"][0]["witness"]["outcomes"] == reply["decision"]["open"][0]["witness"]["outcomes"]
