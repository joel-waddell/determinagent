"""T3 scenario checks: limits on both sides, one event per When, no elapsed time in a Then."""

from pathlib import Path

import pytest
import yaml
from test_runner import FakeAdapter, feature_parts, oracle_reply

from determinagent.eval import scenario_checks
from determinagent.eval.runner import run_case

ROOT = Path(__file__).parent.parent
CASES = [
    c
    for f in ("pilot", "batch2")
    for c in yaml.safe_load((ROOT / "golden" / "v1" / f"{f}.yaml").read_text(encoding="utf-8"))["cases"]
]
BY_ID = {c["id"]: c for c in CASES}
DRAFTS = [c for c in CASES if c["task"] == "gherkin_requirements" and c["expected"]["behavior"] == "draft"]


@pytest.mark.parametrize("case", DRAFTS, ids=[c["id"] for c in DRAFTS])
def test_every_reference_feature_passes(case):
    parts = feature_parts(case["expected"]["reference_feature"])
    assert scenario_checks.problems(parts, case["input"]["requirement"]) == []


def test_limits_are_found_in_the_capability_and_the_criteria():
    fams = {c["id"]: [f for f, _ in scenario_checks.limits(c["input"]["requirement"])] for c in DRAFTS}
    assert fams["T3-P003"] == ["money"]
    assert fams["T3-P009"] == ["size"]
    assert fams["T3-P015"] == ["clock"]  # "submitted by Friday 17:00", in the capability
    assert fams["T3-P011"] == ["date"]  # "valid through its end date"
    assert fams["T3-B2-028"] == ["count"]  # "above 10,000" is one number
    # A rate or a computed date is not a limit.
    assert fams["T3-P006"] == [] and fams["T3-B2-001"] == [] and fams["T3-B2-033"] == []


def _reply(*scenarios):
    return {
        "feature_name": "F",
        "scenarios": [
            {"name": n, "criteria": [0], "steps": [{"keyword": k, "text": t} for k, t in steps], "examples": ex}
            for n, steps, ex in scenarios
        ],
        "questions": [],
    }


NO_EX = {"columns": [], "rows": []}


def test_one_sided_limit_is_reported():
    req = BY_ID["T3-P013"]["input"]["requirement"]  # free shipping on orders of $50 or more
    one = _reply(
        ("Under", [("Given", "an order of $49.99"), ("When", "it is placed"), ("Then", "shipping is charged")], NO_EX)
    )
    assert "test it on both sides" in scenario_checks.problems(one, req)[0]
    two = _reply(
        ("Under", [("Given", "an order of $49.99"), ("When", "it is placed"), ("Then", "shipping is charged")], NO_EX),
        ("At", [("Given", "an order of $50.00"), ("When", "it is placed"), ("Then", "shipping is free")], NO_EX),
    )
    assert scenario_checks.problems(two, req) == []


def test_outline_rows_count_as_both_sides():
    req = BY_ID["T3-P013"]["input"]["requirement"]
    outline = _reply(
        (
            "Shipping by total",
            [("Given", "an order of <total>"), ("When", "it is placed"), ("Then", "shipping is <shipping>")],
            {"columns": ["total", "shipping"], "rows": [["$49.99", "charged"], ["$50.00", "free"]]},
        )
    )
    assert scenario_checks.problems(outline, req) == []


def test_screen_3_shapes_are_reported():
    # The faults Joel's rubric labels found in Qwen3 8B's screen 3 features.
    req = BY_ID["T3-P001"]["input"]["requirement"]
    p001 = feature_parts(
        "Feature: Password reset by email\n\n"
        "  Scenario: Reset link expires after 1 hour\n"
        "    Given the user is registered with a valid email address\n"
        "    When the user requests a password reset and clicks the link\n"
        "    Then the link expires after 1 hour\n"
    )
    got = " | ".join(scenario_checks.problems(p001, req))
    assert "test it on both sides" in got and "more than one action" in got and "elapsed time" in got
    p008 = _reply(
        (
            "Pending",
            [("Given", "an employee submits a leave request"), ("When", "the manager does not approve or reject it")]
            + [("Then", "the request remains pending")],
            NO_EX,
        )
    )
    got = scenario_checks.problems(p008, BY_ID["T3-P008"]["input"]["requirement"])
    assert len(got) == 1 and "does not happen" in got[0]


def test_runner_feeds_the_checks_back():
    case = BY_ID["T3-P013"]
    bad = oracle_reply(case)
    ex = bad["scenarios"][0]["examples"]  # the reference is an outline with rows $49.99 and $50.00
    ex["rows"] = ex["rows"][:1]
    fake = FakeAdapter([bad, oracle_reply(case)])
    rec = run_case(case, fake)
    assert rec["attempts"] == 2 and rec["response"]["status"] == "resolved"
    assert "test it on both sides" in fake.calls[1]["messages"][-1]["content"]


def test_review_cases_are_not_flagged():
    # A fixed amount is not a limit: "for" makes a limit only of a period.
    assert (
        scenario_checks.limits({"capability": "to pay", "acceptance_criteria": ["a receipt for $10 is emailed"]}) == []
    )
    # Ordinals count: the 4th and 5th failure test a limit of 5 failed logins.
    req = BY_ID["T3-P004"]["input"]["requirement"]
    ordinals = _reply(
        *[
            (
                n,
                [
                    ("Given", f"the user's {v} consecutive login attempt has failed"),
                    ("When", "a wrong password is entered"),
                ]
                + [("Then", t)],
                NO_EX,
            )
            for n, v, t in (("Fourth", "3rd", "the account is not locked"), ("Fifth", "4th", "the account is locked"))
        ]
    )
    assert scenario_checks.problems(ordinals, req) == []
    # A negation that qualifies the actor is not an absence.
    actor = _reply(
        (
            "No permission",
            [("Given", "a report"), ("When", "a user who does not have permission opens the report")]
            + [("Then", "access is refused")],
            NO_EX,
        )
    )
    assert scenario_checks.problems(actor, {"capability": "to view reports", "acceptance_criteria": []}) == []


def test_a_distant_outside_value_is_reported():
    req = BY_ID["T3-B2-009"]["input"]["requirement"]  # orders over 20 kg are flagged
    far = _reply(
        ("At", [("Given", "an order of 20 kg"), ("When", "it is packed"), ("Then", "it is not flagged")], NO_EX),
        ("Over", [("Given", "an order of 25 kg"), ("When", "it is packed"), ("Then", "it is flagged")], NO_EX),
    )
    assert "no scenario tests a value next to it" in scenario_checks.problems(far, req)[0]
    near = _reply(
        ("At", [("Given", "an order of 20 kg"), ("When", "it is packed"), ("Then", "it is not flagged")], NO_EX),
        ("Over", [("Given", "an order of 21 kg"), ("When", "it is packed"), ("Then", "it is flagged")], NO_EX),
    )
    assert scenario_checks.problems(near, req) == []
