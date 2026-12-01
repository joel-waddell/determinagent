"""Experiment R1 arms for T3 (docs/rules-first-pipeline.md).

Each arm fixes the prompt variant and the numbered criteria the model is given. Everything
else (model, runner, checks, retries) is shared, so the arms differ only in their input.

    A  requirement only                           prompt 1.4.0
    B  requirement plus expectation rules         prompt 1.5.0 (the current default)
    C  requirement plus validated RuleSpeak rules prompt 1.6.0-rules
    D  the same content as C, as plain sentences  prompt 1.6.0-prose

The rules for C and D come from the frozen ``golden/v1/rules-first/rules.yaml``. An ask case
with no statements gets no extra criteria, so its open questions stay unanswered.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .. import expectations

RULE_PREFIX = "(business rule) "
DEFAULT_RULES = Path("golden/v1/rules-first/rules.yaml")


@dataclass(frozen=True)
class Arm:
    name: str
    variant: str | None
    expected_tests: bool
    rules_field: str | None  # "rulespeak" or "prose"


ARMS: dict[str, Arm] = {
    "A": Arm("A", "1.4.0", False, None),
    "B": Arm("B", None, True, None),
    "C": Arm("C", "1.6.0-rules", False, "rulespeak"),
    "D": Arm("D", "1.6.0-prose", False, "prose"),
}


def load_rules(path: Path = DEFAULT_RULES, *, require_frozen: bool = True) -> dict[str, list[dict[str, Any]]]:
    """The statements for each case id. Refuses a file that is not frozen, or whose digest differs."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if require_frozen:
        if data.get("status") != "frozen":
            raise ValueError(f"{path} is not frozen")
        digest = (path.parent / "FROZEN.sha256").read_text(encoding="utf-8").strip()
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"{path} has changed since it was frozen")
    return {c["id"]: c["statements"] for c in data["cases"]}


def criteria(case: dict[str, Any], arm: Arm, rules: dict[str, list[dict[str, Any]]] | None = None) -> list[str]:
    """The numbered criteria the model is given for a T3 case in this arm."""
    req = case["input"]["requirement"]
    out = list(req.get("acceptance_criteria") or [])
    if arm.expected_tests:
        out += expectations.derive(req)
    if arm.rules_field:
        if rules is None:
            raise ValueError(f"arm {arm.name} needs the frozen rules")
        out += [RULE_PREFIX + st[arm.rules_field] for st in rules.get(case["id"], [])]
    return out
