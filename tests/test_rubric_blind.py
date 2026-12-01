"""The blind rubric workbook (R1): no model column, and a row's position does not give away the arm."""

import importlib.util
from pathlib import Path

import yaml
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("rubric_tool", ROOT / "tools" / "golden" / "rubric.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

PILOT = ROOT / "golden" / "v1" / "pilot.yaml"


def _entry(case_id: str, n: int, arm: str) -> dict:
    return {
        "case_id": case_id,
        "system": "ollama:qwen3:8b",
        "prompt_version": f"v1/{arm}",
        "output_sha256": f"{n:016x}",
        "output": f"Feature: output {n}",
        "status": "draft",
        "proposed": {},
    }


def test_blind_order_groups_by_case_and_is_fixed():
    entries = [
        _entry(cid, i * 10 + k, arm) for i, cid in enumerate(["T3-P002", "T3-P001"]) for k, arm in enumerate("ABCD")
    ]
    a = tool.blind_order(entries)
    assert [e["case_id"] for e in a] == ["T3-P001"] * 4 + ["T3-P002"] * 4
    assert a == tool.blind_order(list(reversed(entries)))  # input order (the arm order) does not matter


def test_blind_build_has_no_model_column(tmp_path):
    cid = next(c["id"] for c in yaml.safe_load(PILOT.read_text())["cases"] if c["task"] == "gherkin_requirements")
    labels = tmp_path / "labels.yaml"
    labels.write_text(yaml.dump({"labels": [_entry(cid, k, arm) for k, arm in enumerate("ABCD")]}))
    out = tmp_path / "blind.xlsx"
    tool.build(labels, PILOT, out, blind=True)
    sh = load_workbook(out)["T3 Rubric"]
    header = [c.value for c in sh[1]]
    assert "model" not in header
    text = " ".join(str(c.value) for row in sh.iter_rows() for c in row if c.value)
    assert "qwen3" not in text and "v1/A" not in text
    tool.build(labels, PILOT, tmp_path / "open.xlsx")
    assert "model" in [c.value for c in load_workbook(tmp_path / "open.xlsx")["T3 Rubric"][1]]
