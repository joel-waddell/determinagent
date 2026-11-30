"""Expectation rules: tests a Gherkin requirement implies but does not state.

The rubric labels on screens 7 to 9 (docs/slm-strategy.md) show that most T3
misses are tests the expert expects but the acceptance criteria never name:
the value just across a limit, the state a refusal leaves unchanged, each
outcome of a decision. These rules write those tests out once, as plain
criteria, so the model is asked for them instead of having to infer them.

The rules are deterministic and read only the requirement (its capability and
criteria), never a golden case's expected output, so they apply the same way
to dev, held-out and live requests. Each rule adds at most one criterion per
thing it finds, and adds nothing when the criteria already state it.

``RULES_VERSION`` changes whenever a rule changes, like a prompt version.
"""

from __future__ import annotations

import re
from typing import Any

from .eval import scenario_checks as sc

RULES_VERSION = "1.0.0"
PREFIX = "(expected test) "

# --- Rule 1: a limit is tested on both sides, at the smallest step -------------------------------

_DAY = 86400
_FINE_STEP = {"money": 0.01, "size": 0.01, "weight": 0.01, "distance": 0.01, "count": 1.0}
_UNIT_WORDS = [("year", 365.25 * _DAY), ("month", 30.4375 * _DAY), ("week", 7 * _DAY), ("day", _DAY)]


def _side(words: str) -> str:
    """'low' when the limit value is on the low side ("over 20 kg"), 'high' ("at least 18"), else ''."""
    if sc._LIMIT_ON_HIGH_SIDE.search(words):
        return "high"
    if sc._LIMIT_ON_LOW_SIDE.search(words):
        return "low"
    return ""


def _fmt_number(x: float, like: str, places: int) -> str:
    s = f"{x:,.{places}f}" if "," in like else f"{x:.{places}f}"
    return s


def _quantity(fam: str, words: str) -> tuple[str, float] | None:
    """The limit's own text, as written, and its value: ("$500", 500.0)."""
    for f, s, e in sc._spans(words):
        if f == fam or (fam == "money" and f == "count"):
            text = re.sub(r"(?<=\d)(?:st|nd|rd|th)\b", "", words[s:e])
            m = re.search(sc._NUM, text)
            if m:
                return text, float(m.group(0).replace(",", ""))
    return None


def _swap(text: str, number: str) -> str:
    return re.sub(sc._NUM, number, text, count=1)


def _hms(seconds: float) -> str:
    s = int(round(seconds))
    parts = []
    for name, n in (("hour", 3600), ("minute", 60), ("second", 1)):
        k, s = divmod(s, n)
        if k:
            parts.append(f"{k} {name}{'s' if k != 1 else ''}")
    return " ".join(parts) or "0 seconds"


def _limit_rule(req: dict[str, Any]) -> list[str]:
    out: list[str] = []
    values: set[float] = set()
    for fam, words in sc.limits(req):
        pair = None
        if fam in _FINE_STEP:
            q = _quantity(fam, words)
            if not q:
                continue
            text, value = q
            if value in values:  # the same limit stated twice ("up to 500 ... above 500")
                continue
            values.add(value)
            step = _FINE_STEP[fam]
            places = 2 if step < 1 else 0
            if fam in ("size", "weight", "distance") and value == int(value):
                places = 2
            side = _side(words)
            if fam == "count" and re.search(r"\b(?:after|on)\b", words, re.I):
                side = "high"  # "locked after 5 failed logins": the 5th triggers it, so test the 4th and 5th
            across = value - step if side == "high" else value + step
            pair = (_swap(text, _fmt_number(value, text, places)), _swap(text, _fmt_number(across, text, places)))
        elif fam == "duration":
            secs = sc._durations(words)
            if not secs:
                continue
            limit = secs[0]
            if limit < _DAY:
                pair = (_hms(limit - 1), _hms(limit + 1))
            else:
                written = re.search(r"(year|month|week|day)s?", words, re.I)
                unit = written.group(1).lower() if written else "day"
                size = dict(_UNIT_WORDS)[unit]
                k = round(limit / size)
                other = k - 1 if _side(words) != "low" else k + 1
                pair = (f"{k} {unit}{'s' if k != 1 else ''}", f"{other} {unit}{'s' if other != 1 else ''}")
        elif fam == "clock":
            m = sc._CLOCK.search(words)
            if not m:
                continue
            h, mi = int(m.group(1)), int(m.group(2))
            nxt = (h * 60 + mi + 1) % (24 * 60)
            pair = (m.group(0), f"{nxt // 60:02d}:{nxt % 60:02d}")
        elif fam == "date":
            if words.lower() == "deadline":
                pair = ("one second before the deadline", "one second after the deadline")
            else:
                pair = (f"on the {words}" if "after" not in words.lower() else "on the date itself", "on the day after")
        if pair:
            out.append(
                f'{PREFIX}the limit in "{words}" is tested on both sides, in separate scenarios or Examples rows: '
                f"{pair[0]} and {pair[1]}."
            )
    return out


# --- Rule 2: a refusal leaves what existed unchanged ----------------------------------------------

_REFUSAL = re.compile(r"\b(?:refused|rejected|declined|cannot|can't|not be \w+ed|prevent\w*)\b", re.I)
# A refusal only has something to leave unchanged when the requirement names state that already exists.
_EXISTING = re.compile(r"\b(?:already|again|existing|current|double|duplicate|total|balance)\b", re.I)
_UNCHANGED = re.compile(r"\b(?:unchanged|keeps?|remains?|stays?|leaves?)\b", re.I)


def _refusal_rule(req: dict[str, Any]) -> list[str]:
    crit = req.get("acceptance_criteria", [])
    text = " ".join([req.get("capability", ""), *crit])
    if not crit or not _REFUSAL.search(text) or not _EXISTING.search(text) or _UNCHANGED.search(" ".join(crit)):
        return []
    return [
        f"{PREFIX}a refused attempt changes nothing: its scenario sets up what already exists in a Given, "
        "and a Then asserts that this is unchanged after the refusal."
    ]


# --- Rule 3: each outcome of a decision is its own scenario ----------------------------------------

_DECISION = re.compile(r"\b(?:the )?(\w+) (?:can )?(\w+) or (\w+) it\b", re.I)


def _base(verb: str) -> str:
    return verb[:-1] if verb.endswith("s") and not verb.endswith("ss") else verb


def _decision_rule(req: dict[str, Any]) -> list[str]:
    out = []
    for c in req.get("acceptance_criteria", []):
        m = _DECISION.search(c)
        if m:
            actor, a, b = m.group(1), _base(m.group(2)), _base(m.group(3))
            out.append(
                f'{PREFIX}each decision in "{c}" is its own scenario: the {actor} decides to {a} it, '
                f"and the {actor} decides to {b} it, each with a Then that asserts the status that results."
            )
    return out


# --- Rule 4: an absence is tested with the event that would cause it -------------------------------

_ABSENCE = re.compile(r"\bno ([\w-]+(?: [\w-]+)?) (?:is|are) (\w+)\b|\b(\w+) (?:is|are) not (\w+ed|shown|sent)\b", re.I)


def _absence_rule(req: dict[str, Any]) -> list[str]:
    out = []
    for c in req.get("acceptance_criteria", []):
        if _ABSENCE.search(c):
            out.append(
                f'{PREFIX}"{c}" is tested with an event that would otherwise cause it, in the When, '
                "and a Then that asserts it does not happen; a When that only sets up the policy does not test it."
            )
    return out


# --- Rule 5: a wait is observed, not restated -------------------------------------------------------

_WAITS = re.compile(r"\bwaits? for\b", re.I)


def _wait_rule(req: dict[str, Any]) -> list[str]:
    out = []
    for c in req.get("acceptance_criteria", []):
        if _WAITS.search(c):
            out.append(
                f'{PREFIX}for "{c}", the Then asserts that it has not gone ahead and is waiting, '
                "not only that the step is required."
            )
    return out


# --- Rule 6: both sides of a named contrast are tested ----------------------------------------------

_PAIRS = [("known", "new"), ("registered", "unregistered"), ("verified", "unverified"), ("signed", "unsigned")]


def _contrast_rule(req: dict[str, Any]) -> list[str]:
    crit = " ".join(req.get("acceptance_criteria", [])).lower()
    text = (req.get("capability", "") + " " + crit).lower()
    out = []
    for a, b in _PAIRS:
        has_a, has_b = re.search(rf"\b{a}\b", text), re.search(rf"\b{b}\b", text)
        if has_a and has_b:
            missing = [w for w in (a, b) if not re.search(rf"\b{w}\b", crit)]
            if missing:
                out.append(
                    f"{PREFIX}the requirement names both the {a} and the {b} case; each has its own scenario, "
                    f"including the {missing[0]} case, with the outcome the requirement gives it."
                )
    return out


# --- Rule 7: an action that needs a confirmation or approval waits for it --------------------------

_NEEDS = re.compile(r"\b(?:requires?|needs?|need) (confirmation|approval)\b", re.I)


def _confirmation_rule(req: dict[str, Any]) -> list[str]:
    text = " ".join([req.get("capability", ""), *req.get("acceptance_criteria", [])])
    m = _NEEDS.search(text)
    if not m or re.search(r"\bpending\b|\buntil\b|\bwaits?\b", text, re.I):
        return []
    word = m.group(1).lower()
    return [
        f"{PREFIX}before the {word}, nothing has happened yet: one scenario asserts the state before the {word}, "
        f"and another asserts the result after it."
    ]


RULES = (_limit_rule, _refusal_rule, _decision_rule, _absence_rule, _wait_rule, _contrast_rule, _confirmation_rule)


def derive(requirement: dict[str, Any]) -> list[str]:
    """The expected tests the rules add to a requirement's criteria, in rule order."""
    if not requirement.get("acceptance_criteria"):
        return []
    out: list[str] = []
    for rule in RULES:
        for c in rule(requirement):
            if c not in out:
                out.append(c)
    return out


def criteria(requirement: dict[str, Any]) -> list[str]:
    """The criteria the model is given: the requirement's own, then the expected tests."""
    return [*requirement.get("acceptance_criteria", []), *derive(requirement)]
