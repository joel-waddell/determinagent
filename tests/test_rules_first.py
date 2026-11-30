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
