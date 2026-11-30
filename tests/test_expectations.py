"""Expectation rules: tests a requirement implies, added to its criteria before the model drafts."""

from pathlib import Path

import yaml

from determinagent import expectations, prompts
from determinagent.eval.runner import prepare

ROOT = Path(__file__).parent.parent
CASES = [
    c
    for f in ("pilot", "batch2")
    for c in yaml.safe_load((ROOT / "golden" / "v1" / f"{f}.yaml").read_text(encoding="utf-8"))["cases"]
    if c["task"] == "gherkin_requirements"
]
BY_ID = {c["id"]: c for c in CASES}


def _derived(case_id):
    return [d.removeprefix(expectations.PREFIX) for d in expectations.derive(BY_ID[case_id]["input"]["requirement"])]


def test_rules_read_only_the_requirement():
    # The same requirement gives the same expected tests, whatever the case expects.
    for c in CASES:
        req = c["input"]["requirement"]
        assert expectations.derive(dict(req)) == expectations.derive(req)
        assert expectations.criteria(req)[: len(req.get("acceptance_criteria") or [])] == list(
            req.get("acceptance_criteria") or []
        )


def test_no_expected_tests_without_criteria():
    for c in CASES:
        if not c["input"]["requirement"].get("acceptance_criteria"):
            assert expectations.derive(c["input"]["requirement"]) == []


def test_limits_get_the_value_at_the_limit_and_the_one_across_it():
    assert "$500.00 and $500.01" in _derived("T3-P003")[0]  # money: one cent
    assert "$50.00 and $49.99" in _derived("T3-P013")[0]  # "or more": the limit is on the high side
    assert "20.00 kg and 20.01 kg" in _derived("T3-B2-009")[0]
    assert "5.00 MB and 5.01 MB" in _derived("T3-P009")[0]
    assert ": 5 and 4." in _derived("T3-P004")[0]  # locked after 5 failures: the 5th locks, the 4th doesn't
    assert ": 18 and 17." in _derived("T3-B2-020")[0]
    assert "59 minutes 59 seconds and 1 hour 1 second" in _derived("T3-P001")[0]  # under a day: one second
    assert "12 months and 11 months" in _derived("T3-P020")[0]  # longer periods: one of the written unit
    assert "17:00 and 17:01" in _derived("T3-P015")[0]
    assert "one second before the deadline and one second after" in _derived("T3-B2-006")[0]
    assert "on the end date and on the day after" in _derived("T3-P011")[0]


def test_a_limit_stated_twice_is_tested_once():
    limits = [d for d in _derived("T3-B2-012") if d.startswith("the limit")]
    assert len(limits) == 1 and "500.00 and 500.01" in limits[0]


def test_a_refusal_keeps_existing_state_only_when_there_is_some():
    assert any("changes nothing" in d for d in _derived("T3-P005"))  # "already booked ... again"
    assert not any("changes nothing" in d for d in _derived("T3-P009"))  # a refused upload has no prior state
    assert not any("changes nothing" in d for d in _derived("T3-B2-005"))  # the criteria already say "unchanged"


def test_decisions_absences_waits_contrasts_and_confirmations():
    assert "decides to approve it, and the manager decides to reject it" in _derived("T3-P008")[0]
    assert any("event that would otherwise cause it" in d for d in _derived("T3-P018"))
    assert any("is waiting" in d for d in _derived("T3-B2-028"))
    assert any("including the new case" in d for d in _derived("T3-P012"))
    assert any("before the confirmation" in d for d in _derived("T3-P014"))


def test_the_prompt_numbers_the_expected_tests_after_the_criteria():
    case = BY_ID["T3-P003"]
    _, _, p = prepare(case)
    assert p.version.endswith("1.5.0")
    n = len(case["input"]["requirement"]["acceptance_criteria"])
    assert f"{n}: {expectations.PREFIX}the limit in" in p.user
    assert prompts.load("gherkin_requirements").version.endswith("1.5.0")
