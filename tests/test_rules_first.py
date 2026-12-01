"""Rules-first experiment R1: the blind export, the drafted rules and the validation workbook."""

import importlib.util
import shutil
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("rules_first", ROOT / "tools" / "golden" / "rules_first.py")
rf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rf)


def test_export_is_requirement_only_and_current():
    exported = yaml.safe_load(rf.EXPORT.read_text(encoding="utf-8"))["cases"]
    golden = rf._t3_cases()
    assert len(exported) == len(golden) == 60
    for e, g in zip(exported, golden, strict=True):
        assert set(e) == {"id", "split", "requirement"}
        assert e == {"id": g["id"], "split": g["split"], "requirement": g["input"]["requirement"]}


def test_drafted_rules_pass_the_checker_and_prose_has_no_keywords():
    assert rf.check_rules(rf.load_rules()) == []


def test_workbook_hides_reference_features_and_locks_ask_questions(tmp_path):
    pytest.importorskip("openpyxl")
    from openpyxl import load_workbook

    out = tmp_path / "r1.xlsx"
    counts = rf.build(out)
    assert counts["cases"] == 60
    wb = load_workbook(out)
    cells = {str(v).strip() for ws in wb for row in ws.iter_rows(values_only=True) for v in row if v}
    assert not any("Feature:" in v or "Scenario" in v for v in cells)
    for c in rf._t3_cases():
        e = c["expected"]
        if e.get("reference_feature"):
            assert e["reference_feature"].strip() not in cells
        # A check may repeat a criterion's words, so test whole cells, not substrings.
        assert not cells & {a.strip() for a in e.get("acceptance_checks") or []}
    asks = rf._ask_ids()
    assert len(asks) == 5
    q = wb["Open questions"]
    for row in q.iter_rows(min_row=2, values_only=True):
        assert (row[6] == "Leave blank: ask case") == (row[0] in asks)


def test_import_round_trip(tmp_path):
    pytest.importorskip("openpyxl")
    from openpyxl import load_workbook

    rules = tmp_path / "rules.yaml"
    shutil.copy(rf.RULES, rules)
    out = tmp_path / "r1.xlsx"
    rf.build(out, rules)
    wb = load_workbook(out)
    ws = wb["Rules"]
    for row in ws.iter_rows(min_row=2):
        row[7].value = "Agree"
    first_case, first_rule = ws["A2"].value, ws["D2"].value
    ws["H2"], ws["I2"] = (
        "Correct",
        "A password reset link must not be accepted if 1 hour or more has passed since sending.",
    )
    ws["H3"] = "Drop"
    q = wb["Open questions"]
    answered = q["A2"].value
    q["G2"] = "A"
    for row in q.iter_rows(min_row=2):
        if row[0].value in rf._ask_ids():
            row[6].value = "B"  # ignored: ask-case questions stay unanswered
    for row in ws.iter_rows(min_row=2):
        if row[0].value == "T3-B2-037":
            row[7].value = "Drop"
    ps = wb["Prose spot-check"]
    rejected = (ps["A2"].value, ps["B2"].value)
    ps["E2"], ps["F2"] = "No", "says more"
    wb.save(out)

    counts = rf.import_labels(out, rules)
    assert counts["Correct"] == 1 and counts["Drop"] == 2 and counts["answered"] == 1
    data = yaml.safe_load(rules.read_text(encoding="utf-8"))
    cases = {c["id"]: c for c in data["cases"]}
    st = next(s for s in cases[first_case]["statements"] if s["id"] == first_rule)
    assert st["prose_status"] == "to write" and "drafted" in st
    assert cases[answered]["tag"] == "adds information"
    for cid in rf._ask_ids():
        assert all("answer" not in q for q in cases[cid]["open_questions"])
    assert rules.read_text(encoding="utf-8").startswith("# Governing rules")
    b037 = cases["T3-B2-037"]
    assert b037["proposed_behavior"] == "ask" and b037["statements"] == [] and b037["tag"] is None
    st = next(s for s in cases[rejected[0]]["statements"] if s["id"] == rejected[1])
    assert st["prose_status"] == "to write" and st["prose_check"]["same_content"] == "No"
    assert counts["prose_rejected"] == 1


# ---------------------------------------------------------------------------
# Frozen rules and the R1 arms (determinagent.eval.arms)


def _arms():
    from determinagent.eval import arms

    return arms


def test_rules_are_frozen_and_unchanged():
    arms = _arms()
    rules = arms.load_rules(rf.RULES)
    assert len(rules) == 60 and sum(map(len, rules.values())) > 0
    data = rf.load_rules()
    assert data["status"] == "frozen"
    # Every answered open question reached a statement, so arms C and D carry it: either one
    # of Joel's own rules states it (stated_by) or a statement restates the answer.
    for c in data["cases"]:
        from_answers = {s["from"].split()[-1] for s in c["statements"] if s["from"].startswith("owner answer")}
        ids = {s["id"] for s in c["statements"]}
        for q in c["open_questions"]:
            if "answer" in q:
                assert q["id"] in from_answers or q.get("stated_by") in ids, (c["id"], q["id"])


def test_each_arm_gives_its_own_criteria_and_prompt():
    from determinagent.eval.runner import prepare

    arms = _arms()
    rules = arms.load_rules(rf.RULES)
    case = next(c for c in rf._t3_cases() if c["id"] == "T3-P003")
    own = case["input"]["requirement"]["acceptance_criteria"]
    versions = {}
    for name, arm in arms.ARMS.items():
        crit = arms.criteria(case, arm, rules)
        _, _, p = prepare(case, arm, rules)
        versions[name] = p.version
        assert crit[: len(own)] == own
        for c in crit:
            assert c in p.user
    assert versions == {"A": "v1/1.4.0", "B": "v1/1.5.0", "C": "v1/1.6.0-rules", "D": "v1/1.6.0-prose"}
    assert arms.criteria(case, arms.ARMS["A"], rules) == own
    assert any(c.startswith("(expected test)") for c in arms.criteria(case, arms.ARMS["B"], rules))
    c_rules = arms.criteria(case, arms.ARMS["C"], rules)[len(own) :]
    d_prose = arms.criteria(case, arms.ARMS["D"], rules)[len(own) :]
    assert len(c_rules) == len(d_prose) == len(rules["T3-P003"]) and all(" must " in c for c in c_rules[:1])
    assert not any(" must " in c for c in d_prose)


def test_ask_cases_get_no_rules_and_questions_stay_out():
    arms = _arms()
    rules = arms.load_rules(rf.RULES)
    for case in rf._t3_cases():
        if case["id"] in {"T3-P017", "T3-B2-035", "T3-B2-036", "T3-B2-038"}:
            own = case["input"]["requirement"].get("acceptance_criteria") or []
            assert arms.criteria(case, arms.ARMS["C"], rules) == own


def test_arm_run_checks_coverage_against_the_arms_criteria():
    from determinagent.eval.runner import run_case
    from determinagent.models import FakeAdapter

    arms = _arms()
    rules = arms.load_rules(rf.RULES)
    case = next(c for c in rf._t3_cases() if c["id"] == "T3-B2-009")
    n = len(arms.criteria(case, arms.ARMS["C"], rules))
    steps = [
        {"keyword": "Given", "text": "an order weighing 20.01 kg"},
        {"keyword": "When", "text": "the warehouse manager reviews the order"},
        {"keyword": "Then", "text": "the order is flagged for a two-person lift"},
    ]
    sc = {"name": "Heavy order", "criteria": [0], "steps": steps, "examples": {"columns": [], "rows": []}}
    reply = {"feature_name": "Two-person lift", "scenarios": [sc], "questions": []}
    fake = FakeAdapter([reply, reply, reply])
    rec = run_case(case, fake, retries=1, arm=arms.ARMS["C"], rules=rules)
    assert rec["arm"] == "C" and rec["prompt_version"] == "v1/1.6.0-rules"
    feedback = fake.calls[1]["messages"][-1]["content"]
    assert f"{list(range(1, n))} are not tested" in feedback

    # A reply that covers every criterion keeps the rule-to-scenario trace in the output.
    light = [
        {"keyword": "Given", "text": "an order weighing 20 kg"},
        {"keyword": "When", "text": "the warehouse manager reviews the order"},
        {"keyword": "Then", "text": "the order is not flagged for a two-person lift"},
    ]
    sc2 = {"name": "Order at the limit", "criteria": [], "steps": light, "examples": {"columns": [], "rows": []}}
    full = {**reply, "scenarios": [{**sc, "criteria": list(range(n))}, {**sc2, "criteria": list(range(n))}]}
    rec = run_case(case, FakeAdapter([full]), retries=0, arm=arms.ARMS["C"], rules=rules)
    assert rec["response"]["status"] == "resolved", rec.get("problems")
    covered = rec["response"]["output"]["covered_criteria"]
    assert [c["criterion"] for c in covered] == list(range(n))


def test_unfrozen_or_edited_rules_are_refused(tmp_path):
    arms = _arms()
    rules = tmp_path / "rules.yaml"
    rules.write_text(rf.RULES.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    shutil.copy(rf.RULES.parent / "FROZEN.sha256", tmp_path / "FROZEN.sha256")
    with pytest.raises(ValueError, match="changed"):
        arms.load_rules(rules)
