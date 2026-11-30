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
# A money limit written as a bare number ("a daily limit of 500") is tested by bare numbers too.
_TESTED_BY = {"duration": {"duration", "clock"}, "date": {"date", "clock"}, "money": {"money", "count"}}
# Words that make a bare number money, so it is stepped by 0.01 ("withdrawals above 500").
_MONEY_WORDS = re.compile(
    r"\b(?:payments?|withdraw\w*|cash|prices?|fees?|refunds?|amounts?|balances?|spend\w*|costs?|charges?|"
    r"deposits?|invoices?|salar(?:y|ies)|discounts?|budgets?)\b",
    re.I,
)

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

# A When that describes an absence has no event to test: "does not approve", "no action is taken",
# "the recipient name is not provided".
_NON_EVENT = re.compile(
    r"\b(?:does not|do not|doesn't|don't|did not|didn't|never|nobody|no one|fails to|"
    r"no (?:action|response|reply|input|activity|payment|login|change)s? (?:is|are|was|were|has been|have been)|"
    r"(?:is|are|was|were|has|have) not(?: been)? (?:provided|given|entered|supplied|received|made|taken|sent|done))\b",
    re.I,
)
# Which side of a limit the limit value sits on, from the words that state it. "More than 20 kg":
# 20 kg is on the low side, so the value next to it is 20.01 kg. "At least 18": 18 is on the high
# side, so the value next to it is 17. Words that fix no side, such as "capacity of" (a capacity is
# often tested as "500 sold, then 1 more"), accept a neighbour on either side.
_LIMIT_ON_LOW_SIDE = re.compile(
    r"\b(?:over|above|more than|exceed(?:s|ing)?|longer than|older than|after|up to|at most|no more than|"
    r"or (?:less|fewer|under|below)|within|until|by|through)\b",
    re.I,
)
_LIMIT_ON_HIGH_SIDE = re.compile(
    r"\b(?:under|below|less than|fewer than|younger than|before|at least|or (?:more|over|above))\b", re.I
)
# Elapsed time in a Then: the time passing belongs in a Given or When.
_TIME_IN_THEN = re.compile(
    rf"\b(?:after|within|for|later than)\s+(?:{_NUM}|an?|one)\s*{_UNITS['duration']}|\bthe (?:next )?day after\b",
    re.I,
)


# A number followed by what it counts stays a count: "at most 3 payments", "the 4th charge".
_COUNTS_THINGS = re.compile(
    r"^(?:st|nd|rd|th)?\s*(?!(?:is|was|has|does|less|plus|minus|needs|waits|gets|requires|pays)\b)[a-z-]+s\b|^(?:st|nd|rd|th)\b",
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
                    if fam == "count" and _MONEY_WORDS.search(clause) and not _COUNTS_THINGS.match(after):
                        fam = "money"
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
        if f in _TESTED_BY.get(fam, {fam}) and (m := re.search(_NUM, v)):
            return float(m.group(0).replace(",", ""))
    return None


def _step(fam: str, limit: float, values: set[float]) -> float:
    """The smallest step the data allows: a cent for money, a unit for whole numbers, else the finest decimal."""
    if fam == "money":
        return 0.01
    places = [len(repr(x).split(".")[1].rstrip("0")) if x != int(x) else 0 for x in {limit, *values}]
    return 10.0 ** -max(places) if max(places) else 1.0


_UNIT_SECONDS = [
    (r"seconds?|secs?", 1),
    (r"minutes?|mins?", 60),
    (r"hours?|hrs?", 3600),
    (r"days?", 86400),
    (r"weeks?", 7 * 86400),
    (r"months?", 30.4375 * 86400),
    (r"years?", 365.25 * 86400),
]
_DUR_PART = re.compile(rf"({_NUM}|an?|one)\s*({'|'.join(u for u, _ in _UNIT_SECONDS)})\b", re.I)
_DUR_RUN = re.compile(
    rf"(?:{_DUR_PART.pattern})(?:\s*(?:,|and)?\s*(?:{_DUR_PART.pattern}))*",
    re.I,
)
_CLOCK = re.compile(r"\b(\d{1,2}):(\d{2})(?::(\d{2}))?\b")


def _durations(text: str) -> list[float]:
    """Every duration in ``text``, in seconds: "1 hour and 1 minute" is 3660."""
    out = []
    for run in _DUR_RUN.finditer(text):
        total = 0.0
        for n, unit in _DUR_PART.findall(run.group(0)):
            k = 1.0 if n.lower() in ("a", "an", "one") else float(n.replace(",", ""))
            total += k * next(sec for rx, sec in _UNIT_SECONDS if re.fullmatch(rx, unit, re.I))
        out.append(total)
    return out


def _clock_seconds(text: str) -> list[int]:
    return [int(h) * 3600 + int(m) * 60 + int(sec or 0) for h, m, sec in _CLOCK.findall(text)]


def _time_problem(fam: str, words: str, instances: list[str]) -> str | None:
    """A time limit must be tested just either side of it, at the smallest step the units allow.

    For a period under a day the step is one second: "expires after 5 minutes" is tested at
    4 minutes 59 seconds and 5 minutes 1 second, because a test at exactly 5 minutes doesn't say
    which side the limit falls. For days, weeks, months or years the step is one of the limit's own
    unit, and the limit value itself may be one of the two. A clock time ("by 17:00") is stepped by
    the minute, or by the second when the scenarios use seconds.
    """
    if fam == "duration":
        lim = _durations(words)
        if not lim:
            return None
        limit = lim[0]
        unit = min(sec for rx, sec in _UNIT_SECONDS if re.search(rf"\b{_NUM}\s*(?:{rx})\b", words, re.I))
        values: set[float] = set()
        for t in instances:
            values.update(_durations(t))
            clocks = _clock_seconds(t)
            if len(clocks) >= 2:
                values.add(max(clocks) - min(clocks))  # a booking at 19:00, checked at 19:14:59
        sub_day = unit < 86400
        step = 1.0 if sub_day else unit
        shown = "1 second" if sub_day else re.sub(r"^\D*", "1 ", _UNIT_NAMES[unit])
    else:
        lim = _clock_seconds(words)
        if not lim:
            return None
        limit = lim[0]
        values = {v for t in instances for v in _clock_seconds(t)}
        step = 1.0 if any(":" in m for t in instances for m in re.findall(r"\d{1,2}:\d{2}:\d{2}", t)) else 60.0
        sub_day = False
        shown = "1 second" if step == 1 else "1 minute"
    tol = 1e-3 * step
    below = any(limit - step - tol <= v < limit - tol for v in values)
    above = any(limit + tol < v <= limit + step + tol for v in values)
    at = any(abs(v - limit) <= tol for v in values)
    # Under a day, both sides are needed. For longer periods and clock times, the limit itself and
    # one neighbour will do: "inactive for 12 months" is tested at 12 months and 11 months.
    if (below and above) or (not sub_day and at and (below or above)):
        return None
    return (
        f"the requirement sets a time limit ({words!r}): test it just before and just after, {shown} either side"
        + (" (for example 4 minutes 59 seconds and 5 minutes 1 second for 5 minutes)" if sub_day else "")
        + ", with the time already passed set in a Given"
    )


_UNIT_NAMES = {
    1: "second",
    60: "minute",
    3600: "hour",
    86400: "day",
    7 * 86400: "week",
    30.4375 * 86400: "month",
    365.25 * 86400: "year",
}

# "When the 501st ticket is sold" followed by "Then the ticket is not sold": the When states the outcome.
_WHEN_STATE = re.compile(r"\b(?:is|are|was|were|gets?|has been|have been)\s+(\w+)\b", re.I)
_NEGATED = re.compile(r"\b(?:not|no longer|never)\s+", re.I)


def _norm_then(text: str) -> str:
    return " ".join(_NEGATED.sub("", text.lower()).split())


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
        if fam in ("duration", "clock"):
            if msg := _time_problem(fam, words, instances):
                out.append(msg)
            continue
        limit = _number(fam, words)
        if limit is None or fam not in _STEPPED:
            continue
        values = {n for vs in per for v in vs if (n := _number(fam, v)) is not None}
        if limit not in values:
            # The scenarios don't test the limit value itself (a daily total reached by adding two
            # amounts, say), so the distance to it can't be read off the steps.
            continue
        step = _step(fam, limit, values)
        # "Locked after 5 failed logins" happens at the 5th: after and before fix a side only for time.
        side_words = re.sub(r"\b(?:after|before)\b", "", words, flags=re.I) if fam == "count" else words
        low, high = bool(_LIMIT_ON_LOW_SIDE.search(side_words)), bool(_LIMIT_ON_HIGH_SIDE.search(side_words))
        # The neighbour must be on the far side of the limit from the limit value: 20.01 kg for
        # "more than 20 kg", not 19 kg, which has the same outcome as 20 kg.
        sign = 1 if low and not high else -1 if high and not low else 0
        near = [v for v in values if 0 < abs(v - limit) <= step + 1e-9 and (sign == 0 or (v - limit) * sign > 0)]
        if not near:
            if sign:
                decimals = 2 if fam == "money" else max(0, len(f"{step:g}".partition(".")[2]))
                where = f" ({limit + sign * step:,.{decimals}f}, a step of {step:g})"
            else:
                where = f", {step:g} away"
            out.append(
                f"the requirement sets a limit ({words!r}), but no scenario tests the value just across it{where}; "
                "replace the distant value with that one"
            )
    # The same setup and event with opposite outcomes can't both hold (P004 on screen 8).
    seen: dict[tuple, tuple[str, list[str]]] = {}
    for sc in scenarios:
        if sc["examples"]["columns"]:
            continue
        name = " ".join(sc["name"].split())
        kws = [st["keyword"] for st in sc["steps"]]
        cut = next((i for i, k in enumerate(kws) if k == "Then"), len(kws))
        setup = tuple(" ".join(st["text"].lower().split()) for st in sc["steps"][:cut])
        thens = [" ".join(st["text"].lower().split()) for st in sc["steps"][cut:]]
        if setup in seen:
            other, other_thens = seen[setup]
            # An exact repeat is redundant but not wrong (Joel passed B2-015 with one), so only
            # opposite outcomes are reported.
            if thens != other_thens and [_norm_then(t) for t in thens] == [_norm_then(t) for t in other_thens]:
                out.append(
                    f"scenarios {other!r} and {name!r} have the same Given and When but opposite Thens; "
                    "change the Given so each tests a different value or state"
                )
        else:
            seen[setup] = (name, thens)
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
            thens = " ".join(st["text"] for st in sc["steps"][i + 1 :] if st["keyword"] != "Given")
            for m in _WHEN_STATE.finditer(when):
                if re.search(rf"\b(?:not|no longer|never)\s+(?:be\s+)?{re.escape(m.group(1))}\b", thens, re.I):
                    out.append(
                        f"scenario {name!r}: the When states an outcome ({when!r}) that the Then denies; make the "
                        "When an attempt, such as 'a customer tries to buy 1 ticket'"
                    )
                    break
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
