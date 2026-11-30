"""Deterministic checks on Gherkin scenario parts, used as T3 retry feedback.

The rubric labels on the pilot (docs/evaluation.md#rubric-checks) found the
same faults again and again in features that pass the Gherkin profile:

* a limit in the requirement tested on one side only, or not at all;
* a When that packs two actions, or describes something that does not happen;
* elapsed time asserted in a Then ("Then the link expires after 1 hour"),
  so no scenario ever tests the time passing.

These checks catch the plain cases. They are a floor, not a judgement: how
close a value sits to its limit, and whether a scenario tests the right
thing, stay with the rubric. Every reference feature in the golden set passes
them (tests/test_scenario_checks.py), so they ask for nothing a correct
feature lacks.
"""

from __future__ import annotations

import re
from typing import Any

_NUM = r"\d[\d,]*(?:\.\d+)?"
_UNITS = {
    "duration": r"(?:seconds?|secs?|minutes?|mins?|hours?|hrs?|days?|weeks?|months?|years?)\b",
    "size": r"(?:KB|MB|GB|TB)\b",
    "weight": r"(?:kg|kilograms?|g|grams?|tonnes?)\b",
    "distance": r"(?:km|kilometres?|kilometers?|miles?|metres?|meters?)\b",
}
# A quantity and the family it belongs to. A limit and the values that test it
# must share a family: a $500 limit is tested by money, not by a count.
_QUANTITY = [
    ("money", re.compile(rf"(?:[$€£]\s?{_NUM}|{_NUM}\s?(?:USD|EUR|GBP|dollars?|euros?|pounds?)\b)", re.I)),
    ("clock", re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b")),
    # An age is a count of years: "aged 18", "18 years old".
    ("count", re.compile(r"\baged \d+\b|\b\d+\s?years? old\b", re.I)),
    ("percent", re.compile(rf"{_NUM}\s?%")),
    *[(fam, re.compile(rf"\b{_NUM}\s?{unit}", re.I)) for fam, unit in _UNITS.items()],
    # An ordinal is a count: the 4th failure tests a limit of 5 failures.
    ("count", re.compile(r"\b\d+(?:st|nd|rd|th)\b", re.I)),
    (
        "date",
        re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}\s(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*", re.I),
    ),
    ("count", re.compile(rf"\b{_NUM}\b")),
]
# A limit can be tested with values of a related family: a 15-minute hold with
# clock times (19:14:59, 19:15:01), a deadline with dates or times.
_TESTED_BY = {"duration": {"duration", "clock"}, "date": {"date", "clock"}}

# Words that make a quantity a limit: something changes on one side of it. A
# comparator counts only when it governs the quantity: just before it ("over
# $500", "by Friday 17:00") or just after it ("$50 or more", "15 minutes after").
_BEFORE = re.compile(
    r"\b(?:up to|over|under|above|below|more than|less than|fewer than|at least|at most|no more than|"
    r"after|before|by|within|until|through|exceed(?:s|ing)?|aged|capacity of|limit of|longer than|"
    r"older than|younger than)\b(?:\W+\w+){0,3}?\W*$",
    re.I,
)
_AFTER = re.compile(r"^\s*(?:or (?:more|less|fewer|over|under|above|below)\b)", re.I)
# "for" makes a limit only of a period: "reserved for 15 minutes", not "a receipt for $10".
_FOR = re.compile(r"\bfor\W*$", re.I)
_PERIOD_AFTER = re.compile(r"^\s*(?:after|before)\b", re.I)
_COMPARATOR = re.compile(
    r"\b(?:up to|over|under|above|below|more than|less than|fewer than|at least|at most|no more than|"
    r"or more|or less|or fewer|after|before|by|within|until|through|exceed(?:s|ing)?|for|aged|capacity of|"
    r"limit of|longer than|older than|younger than)\b",
    re.I,
)
# Date limits with no number: an end date, a due date, a deadline.
_DATE_LIMIT = re.compile(r"\b(?:end date|due date|expiry date|deadline|the day after)\b", re.I)

# A When that describes an absence has no event to test.
_NON_EVENT = re.compile(r"\b(?:does not|do not|doesn't|don't|did not|didn't|never|nobody|no one|fails to)\b", re.I)
# Elapsed time in a Then: the time passing belongs in a Given or When.
_TIME_IN_THEN = re.compile(
    rf"\b(?:after|within|for|later than)\s+(?:{_NUM}|an?|one)\s*{_UNITS['duration']}|\bthe (?:next )?day after\b",
    re.I,
)


def _family(text: str) -> list[tuple[str, str]]:
    """Every (family, value) quantity in ``text``, each span counted once, most specific family first."""
    found, taken = [], []
    for fam, rx in _QUANTITY:
        for m in rx.finditer(text):
            if any(m.start() < e and s < m.end() for s, e in taken):
                continue
            taken.append((m.start(), m.end()))
            value = " ".join(m.group(0).lower().split())
            if fam == "count":
                value = re.sub(r"(?<=\d)(?:st|nd|rd|th)\b", "", value)
            found.append((fam, value))
    return found


def _spans(text: str) -> list[tuple[str, int, int]]:
    """Every (family, start, end) quantity span in ``text``, as in ``_family``."""
    found: list[tuple[str, int, int]] = []
    for fam, rx in _QUANTITY:
        for m in rx.finditer(text):
            if not any(m.start() < e and s < m.end() for _, s, e in found):
                found.append((fam, m.start(), m.end()))
    return sorted(found, key=lambda x: x[1])


def limits(requirement: dict[str, Any]) -> list[tuple[str, str]]:
    """The limits a requirement states, as (family, the words that state it)."""
    parts = [requirement.get("capability", ""), *requirement.get("acceptance_criteria", [])]
    out: list[tuple[str, str]] = []
    for text in parts:
        for clause in re.split(r";|,(?!\d)|\bthen\b", text):
            m = _DATE_LIMIT.search(clause)
            if m and (m.group(0).lower() == "the day after" or _COMPARATOR.search(clause)):
                out.append(("date", m.group(0)))
            for fam, start, end in _spans(clause):
                before, after = clause[:start], clause[end:]
                governed = bool(_BEFORE.search(before) or _AFTER.match(after))
                if fam == "duration":
                    governed = governed or bool(_FOR.search(before) or _PERIOD_AFTER.match(after))
                if fam == "percent" and not re.search(r"\b(?:up to|over|under|above|below|at least|at most)\b", clause):
                    governed = False
                if governed:
                    out.append((fam, clause.strip()))
                    break
    seen: set[str] = set()
    return [x for x in out if not (x[0] in seen or seen.add(x[0]))]


def _instances(sc: dict[str, Any]) -> list[str]:
    """The text of each scenario instance: one per Examples row for an outline."""
    steps = " ".join(st["text"] for st in sc["steps"])
    rows = sc["examples"]["rows"] if sc["examples"]["columns"] else []
    if not rows:
        return [steps]
    cols = sc["examples"]["columns"]
    out = []
    for row in rows:
        text = steps
        for c, v in zip(cols, row, strict=False):
            text = text.replace(f"<{c}>", v)
        out.append(text + " " + " ".join(row))
    return out


# Families whose values are plain numbers in one unit, so a step to the limit can be measured.
_STEPPED = {"money", "count", "size", "weight", "distance", "percent"}


def _number(fam: str, text: str) -> float | None:
    """The first quantity of ``fam`` in ``text``, as a number."""
    for f, v in _family(text):
        if f == fam and (m := re.search(_NUM, v)):
            return float(m.group(0).replace(",", ""))
    return None


def _step(limit: float, values: set[float]) -> float:
    """The smallest step the data allows: one unit for whole numbers, else the finest decimal used."""
    places = [len(repr(x).split(".")[1].rstrip("0")) if x != int(x) else 0 for x in {limit, *values}]
    return 10.0 ** -max(places) if max(places) else 1.0


def problems(reply: dict[str, Any], requirement: dict[str, Any]) -> list[str]:
    """Retry feedback for a Gherkin reply's scenarios. Empty when the scenarios pass."""
    out: list[str] = []
    scenarios = reply.get("scenarios", [])
    instances = [t for sc in scenarios for t in _instances(sc)]
    for fam, words in limits(requirement):
        ok = _TESTED_BY.get(fam, {fam})
        per = [{v for f, v in _family(t) if f in ok} for t in instances]
        if sum(bool(v) for v in per) < 2 or len(set().union(*per) if per else ()) < 2:
            what = (
                "the date itself and the day after (or the day before)"
                if fam == "date"
                else (
                    "a value at the limit or just inside it and one just outside it, "
                    "at the smallest step the data allows"
                )
            )
            out.append(
                f"the requirement sets a limit ({words!r}): test it on both sides, in separate scenarios or "
                f"Examples rows, with {what}"
            )
            continue
        # Both sides are tested. When a scenario tests the limit value itself, check that another
        # value sits next to it, not far from it (25 kg for a 20 kg limit, 600 for 500). Only for plain
        # numbers in one unit; times and dates mix units.
        limit = _number(fam, words)
        if limit is None or fam not in _STEPPED:
            continue
        values = {n for vs in per for v in vs if (n := _number(fam, v)) is not None}
        if limit not in values:
            # The scenarios don't test the limit value itself (a daily total reached by adding two
            # amounts, say), so the distance to it can't be read off the steps.
            continue
        step = _step(limit, values)
        if not any(0 < abs(v - limit) <= step + 1e-9 for v in values):
            out.append(
                f"the requirement sets a limit ({words!r}), but no scenario tests a value next to it; add one "
                f"just across the limit, {step:g} away (the smallest step the data allows), not a distant value"
            )
    for sc in scenarios:
        name = " ".join(sc["name"].split())
        kws = [st["keyword"] for st in sc["steps"]]
        if "When" in kws:
            i = kws.index("When")
            after = kws[i + 1 :]
            extra = kws.count("When") - 1 + (len(after) and after[0] in ("And", "But"))
            when = sc["steps"][i]["text"]
            if extra or re.search(r"\band (?:then )?(?:clicks?|opens?|submits?|enters?|selects?)\b", when, re.I):
                out.append(
                    f"scenario {name!r} has more than one action in its When; keep one triggering event and move "
                    "the rest into Given"
                )
            neg = _NON_EVENT.search(when)
            # A negation inside a relative clause qualifies the actor ("the user who does not have
            # permission opens the report"); only a negated action is an absence.
            if neg and not re.search(r"\b(?:who|that|which|whose|where|without)\b", when[: neg.start()], re.I):
                out.append(
                    f"scenario {name!r}: the When describes something that does not happen ({when!r}); make it "
                    "an event, and put elapsed time or the state before it in a Given"
                )
        then = False
        for st in sc["steps"]:
            then = st["keyword"] == "Then" or (then and st["keyword"] in ("And", "But"))
            if then and _TIME_IN_THEN.search(st["text"]):
                out.append(
                    f"scenario {name!r}: the Then states elapsed time ({st['text']!r}); set the time in a Given "
                    "(for example 'issued 59 minutes ago') and assert only the outcome in the Then"
                )
                break
    return out
