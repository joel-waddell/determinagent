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
    assert fams["T3-B2-028"] == ["money"]  # "a payment above 10,000": one number, and money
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
    assert "just across it (21, a step of 1)" in scenario_checks.problems(far, req)[0]
    near = _reply(
        ("At", [("Given", "an order of 20 kg"), ("When", "it is packed"), ("Then", "it is not flagged")], NO_EX),
        ("Over", [("Given", "an order of 21 kg"), ("When", "it is packed"), ("Then", "it is flagged")], NO_EX),
    )
    assert scenario_checks.problems(near, req) == []


def test_a_neighbour_on_the_same_side_as_the_limit_does_not_count():
    # B2-009 on screen 7: 19 kg sits next to 20 kg, but on the same side, so 25 kg was let through.
    req = BY_ID["T3-B2-009"]["input"]["requirement"]  # orders over 20 kg are flagged
    reply = _reply(
        ("Under", [("Given", "an order of 19 kg"), ("When", "it is packed"), ("Then", "it is not flagged")], NO_EX),
        ("At", [("Given", "an order of 20 kg"), ("When", "it is packed"), ("Then", "it is not flagged")], NO_EX),
        ("Over", [("Given", "an order of 25 kg"), ("When", "it is packed"), ("Then", "it is flagged")], NO_EX),
    )
    assert "just across it (21, a step of 1)" in scenario_checks.problems(reply, req)[0]


def test_an_at_least_limit_wants_the_value_below_it():
    req = {"capability": "guests to be at least 18 to check in", "acceptance_criteria": []}
    above = _reply(
        ("At", [("Given", "a guest aged 18"), ("When", "they check in"), ("Then", "check-in succeeds")], NO_EX),
        ("Above", [("Given", "a guest aged 19"), ("When", "they check in"), ("Then", "check-in succeeds")], NO_EX),
        ("Below", [("Given", "a guest aged 12"), ("When", "they check in"), ("Then", "check-in is refused")], NO_EX),
    )
    assert "just across it (17, a step of 1)" in scenario_checks.problems(above, req)[0]


def test_money_is_stepped_by_one_cent():
    # P003, B2-012 and B2-028 on screen 7: $501 was accepted as next to $500.
    req = BY_ID["T3-P003"]["input"]["requirement"]
    words = scenario_checks.limits(req)[0][1]
    limit = scenario_checks._number("money", words)

    def reply(over):
        return _reply(
            (
                "At",
                [("Given", f"a refund of ${limit:,.0f}"), ("When", "it is requested"), ("Then", "it is paid")],
                NO_EX,
            ),
            ("Over", [("Given", f"a refund of ${over}"), ("When", "it is requested"), ("Then", "it waits")], NO_EX),
        )

    msg = scenario_checks.problems(reply(f"{limit + 1:,.0f}"), req)
    assert msg and "a step of 0.01" in msg[0], msg
    assert scenario_checks.problems(reply(f"{limit + 0.01:,.2f}"), req) == []


@pytest.mark.parametrize("when", ["No action is taken", "the recipient name is not provided", "no payment is received"])
def test_more_non_events_are_reported(when):
    reply = _reply(("S", [("Given", "a delivery"), ("When", when), ("Then", "it cannot be recorded")], NO_EX))
    assert any("does not happen" in p for p in scenario_checks.problems(reply, {"capability": "x"}))


def test_a_count_of_payments_stays_a_count():
    req = {"capability": "a customer may make at most 3 payments per day", "acceptance_criteria": []}
    assert [f for f, _ in scenario_checks.limits(req)] == ["count"]
    reply = _reply(
        (
            "At",
            [
                ("Given", "a customer has made 2 payments today"),
                ("When", "they make payment 3"),
                ("Then", "it is accepted"),
            ],
            NO_EX,
        ),
        (
            "Over",
            [
                ("Given", "a customer has made 3 payments today"),
                ("When", "they make payment 4"),
                ("Then", "it is refused"),
            ],
            NO_EX,
        ),
    )
    assert scenario_checks.problems(reply, req) == []
    assert [f for f, _ in scenario_checks.limits({"capability": "withdrawals above 500 are refused"})] == ["money"]


def test_a_time_limit_needs_a_second_either_side():
    req = BY_ID["T3-B2-024"]["input"]["requirement"]  # codes expire after 5 minutes

    def reply(before, after):
        return _reply(
            (
                "Before",
                [("Given", f"a code sent {before} ago"), ("When", "the holder enters it"), ("Then", "ok")],
                NO_EX,
            ),
            ("After", [("Given", f"a code sent {after} ago"), ("When", "the holder enters it"), ("Then", "no")], NO_EX),
        )

    assert "1 second either side" in scenario_checks.problems(reply("5 minutes", "5 minutes and 1 second"), req)[0]
    assert "1 second either side" in scenario_checks.problems(reply("4 minutes", "6 minutes"), req)[0]
    assert scenario_checks.problems(reply("4 minutes and 59 seconds", "5 minutes and 1 second"), req) == []


def test_a_hold_tested_with_clock_times_is_measured_from_the_booking():
    req = BY_ID["T3-B2-023"]["input"]["requirement"]  # released 15 minutes after the booking time
    schedule = _reply(
        (
            "Held",
            [("Given", "a booking at 14:00"), ("When", "the booking is made"), ("Then", "held until 14:15")],
            NO_EX,
        ),
    )
    assert "limit" in scenario_checks.problems(schedule, req)[0]
    # Screen 8's B2-023: three schedules from one booking, none just either side of 14:15.
    three = _reply(
        *[
            (n, [("Given", "the booking time is 14:00"), ("When", "the booking is made"), ("Then", then)], NO_EX)
            for n, then in [("A", "held until 14:15"), ("B", "released at 14:15"), ("C", "not held beyond 14:15")]
        ]
    )
    assert any("time limit" in p for p in scenario_checks.problems(three, req))
    exact = _reply(
        ("A", [("Given", "a booking for 19:00"), ("When", "the time is 19:14:59"), ("Then", "still held")], NO_EX),
        ("B", [("Given", "a booking for 19:00"), ("When", "the time is 19:15:01"), ("Then", "released")], NO_EX),
    )
    assert scenario_checks.problems(exact, req) == []


def test_a_when_that_states_the_outcome_the_then_denies():
    reply = _reply(
        (
            "S",
            [
                ("Given", "the venue holds 500"),
                ("When", "the 501st ticket is sold"),
                ("Then", "the ticket is not sold"),
            ],
            NO_EX,
        )
    )
    assert any("states an outcome" in p for p in scenario_checks.problems(reply, {"capability": "x"}))
    attempt = _reply(
        (
            "S",
            [
                ("Given", "500 tickets are sold"),
                ("When", "a customer tries to buy 1 ticket"),
                ("Then", "it is not sold"),
            ],
            NO_EX,
        )
    )
    assert not any("states an outcome" in p for p in scenario_checks.problems(attempt, {"capability": "x"}))


def test_same_setup_with_opposite_outcomes_is_reported():
    steps = [("Given", "4 failed logins"), ("When", "the user fails again")]
    reply = _reply(
        ("A", [*steps, ("Then", "the account is locked")], NO_EX),
        ("B", [*steps, ("Then", "the account is not locked")], NO_EX),
    )
    assert any("opposite Thens" in p for p in scenario_checks.problems(reply, {"capability": "x"}))
    # The same setup asserting two different outcomes is fine (B2-017: queue, then customer told).
    two = _reply(
        ("A", [*steps, ("Then", "the account is locked")], NO_EX), ("B", [*steps, ("Then", "an alert is sent")], NO_EX)
    )
    assert not any("opposite" in p for p in scenario_checks.problems(two, {"capability": "x"}))
