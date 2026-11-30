"""Rubric checks: the judgement part of T1 and T3 success (Phase 0.3).

The checkers settle form. They can't tell whether a RuleSpeak statement says
what the intent meant, or whether a Gherkin scenario really tests a criterion.
The rubric asks those questions as yes/no checks that the domain expert
answers, once for each distinct model output.

A label belongs to one output, identified by a digest of the part being
judged (the statements and vocabulary proposals for T1, the feature for T3).
The scorer reuses a label only for an output with the same digest, so a
rubric score is as reproducible as the checker score: the same run file and
the same label file always give the same result. An output nobody has judged
yet is reported as unjudged, never guessed.

    python -m determinagent.eval score GOLDEN.yaml RUN.jsonl --rubric golden/v1/rubric/LABELS.yaml
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

VERSION = "1.0.0"
TASKS = ("rulespeak_generation", "gherkin_requirements")
ANSWERS = ("yes", "no", "n/a")


@dataclass(frozen=True)
class Check:
    id: str
    question: str
    rs_refs: tuple[str, ...] = ()
    # Only a check that may not apply to a case (a boundary check on a
    # requirement with no limit) accepts n/a.
    na_ok: bool = False


T1_CHECKS = (
    Check(
        "T1-R1",
        "Same kind and force: an obligation stays must, a prohibition must not, a permission may "
        "and an exemption need not, as the intent meant.",
        ("RS-03", "RS-08", "RS-09", "RS-10", "RS-11"),
    ),
    Check(
        "T1-R2",
        "Same subject and scope: each statement governs what the intent constrains, "
        "for the same cases (each, every, only).",
        ("RS-20", "RS-21"),
    ),
    Check(
        "T1-R3",
        "Facts kept exactly: every threshold, quantity, unit, period, trigger and exception in the intent "
        "is in the statements, unchanged.",
        ("RS-12", "RS-13", "RS-14", "RS-15", "RS-16", "RS-18"),
    ),
    Check(
        "T1-R4",
        "Nothing added: no statement adds a condition, exception or decision that the intent does not state.",
        ("RS-17",),
    ),
    Check(
        "T1-R5",
        "Complete: together the statements cover everything the intent asks for.",
        ("RS-17", "RS-27"),
    ),
    Check(
        "T1-R6",
        "Right terms: each term comes from the vocabulary or a proposal whose definition fits, "
        "and is used in its agreed meaning.",
        ("RS-22",),
    ),
)

T3_CHECKS = (
    Check("T3-G1", "Nothing added: no scenario asserts behaviour that the acceptance criteria do not state."),
    Check(
        "T3-G2",
        "Boundaries: each limit in the criteria is tested just inside and just outside, "
        "with the smallest step the data allows.",
        na_ok=True,
    ),
    Check(
        "T3-G3",
        "Well-shaped scenarios: each tests one behaviour, in domain terms, with Given, When and Then "
        "that make sense in that order.",
    ),
)


def checks_for(case: dict[str, Any]) -> list[Check]:
    """The rubric for a draft case. T3 gets one check per acceptance check, then the general ones."""
    if case["task"] == "rulespeak_generation":
        return list(T1_CHECKS)
    if case["task"] == "gherkin_requirements":
        acs = [
            Check(f"AC-{i}", f"A scenario tests this, and its Then asserts it: {text}")
            for i, text in enumerate(case["expected"].get("acceptance_checks", []), 1)
        ]
        return acs + list(T3_CHECKS)
    return []


def applies(case: dict[str, Any]) -> bool:
    return case["task"] in TASKS and case["expected"].get("behavior") == "draft"


def judged_output(task: str, out: dict[str, Any]) -> Any:
    """The part of an output the rubric judges, in a canonical form."""
    if task == "rulespeak_generation":
        return {
            "statements": [s["text"] for s in out.get("statements", [])],
            "vocabulary_proposals": sorted(
                [p["term"], p.get("definition", "")] for p in out.get("vocabulary_proposals", [])
            ),
        }
    return {"feature": out.get("feature") or ""}


def digest(task: str, out: dict[str, Any]) -> str:
    blob = json.dumps(judged_output(task, out), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def output_text(task: str, out: dict[str, Any]) -> str:
    """The judged output as the expert reads it."""
    j = judged_output(task, out)
    if task == "gherkin_requirements":
        return j["feature"]
    lines = list(j["statements"])
    if j["vocabulary_proposals"]:
        lines += ["", "Proposed terms:"] + [f"{t}: {d}" for t, d in j["vocabulary_proposals"]]
    return "\n".join(lines)


def passes(case: dict[str, Any], answers: dict[str, str]) -> bool | None:
    """True when every check is yes (or n/a where allowed), False on any no, None if incomplete."""
    result = True
    for chk in checks_for(case):
        a = answers.get(chk.id)
        if a == "no" or (a == "n/a" and not chk.na_ok):
            return False
        if a not in ANSWERS:
            result = None
    return result


@dataclass
class Labels:
    """Expert rubric labels, keyed by case id and output digest."""

    by_key: dict[tuple[str, str], dict[str, Any]]

    def verdict(self, case: dict[str, Any], out: dict[str, Any]) -> str:
        """'pass', 'fail' or 'unjudged' for this exact output."""
        entry = self.by_key.get((case["id"], digest(case["task"], out)))
        if entry is None:
            return "unjudged"
        ok = passes(case, entry["checks"])
        return "unjudged" if ok is None else ("pass" if ok else "fail")


def load(paths: list[str | Path]) -> Labels:
    """Labelled entries from one or more rubric label files. Drafts are ignored."""
    by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for p in paths:
        data = yaml.safe_load(Path(p).read_text(encoding="utf-8")) or {}
        for e in data.get("labels", []):
            if e.get("status") == "labelled":
                by_key[(e["case_id"], e["output_sha256"])] = e
    return Labels(by_key)


def draft_entries(cases: list[dict[str, Any]], records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Unlabelled entries for every output the rubric should judge.

    Only outputs that already succeed on the deterministic checks are judged:
    a failed output fails whatever the rubric says, so judging it wastes the
    expert's time.
    """
    from .score import score_case

    by_id = {c["id"]: c for c in cases}
    out: list[dict[str, Any]] = []
    for r in records:
        c = by_id.get(r["case_id"])
        if c is None or not applies(c) or not score_case(c, r).success:
            continue
        o = r["response"]["output"]
        out.append(
            {
                "case_id": c["id"],
                "system": r.get("system"),
                "prompt_version": r.get("prompt_version"),
                "output_sha256": digest(c["task"], o),
                "output": output_text(c["task"], o),
                "status": "draft",
                "proposed": {},
                "proposal_note": None,
                "checks": {},
                "verdict": None,
                "labelled_by": None,
                "notes": None,
            }
        )
    return out
