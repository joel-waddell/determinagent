"""Rubric checks for T1 and T3: definitions, label files, the workbook round trip and scoring."""

import copy
import importlib.util
import json
from pathlib import Path

import pytest
import yaml
from openpyxl import load_workbook

from determinagent.eval import baselines, rubric, score_run
from determinagent.eval.__main__ import main as eval_main

ROOT = Path(__file__).parent.parent
PILOT = ROOT / "golden" / "v1" / "pilot.yaml"
CASES = yaml.safe_load(PILOT.read_text(encoding="utf-8"))["cases"]
BY_ID = {c["id"]: c for c in CASES}
LABELS = ROOT / "golden" / "v1" / "rubric" / "pilot-screens.yaml"

_spec = importlib.util.spec_from_file_location("rubric_tool", ROOT / "tools" / "golden" / "rubric.py")
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)


@pytest.fixture(scope="module")
def oracle():
    return baselines.oracle(CASES)


def test_t1_has_six_fixed_checks_and_t3_one_per_acceptance_check():
    assert [c.id for c in rubric.checks_for(BY_ID["T1-P001"])] == [f"T1-R{i}" for i in range(1, 7)]
    t3 = BY_ID["T3-P001"]
    ids = [c.id for c in rubric.checks_for(t3)]
    assert ids == ["AC-1", "AC-2", "AC-3", "T3-G1", "T3-G2", "T3-G3"]
    assert t3["expected"]["acceptance_checks"][1] in rubric.checks_for(t3)[1].question


def test_rubric_applies_only_to_t1_and_t3_draft_cases():
    assert rubric.applies(BY_ID["T1-P001"]) and rubric.applies(BY_ID["T3-P001"])
    assert not rubric.applies(BY_ID["T1-P015"])  # ask
    assert not any(rubric.applies(c) for c in CASES if c["task"] == "rulespeak_validation")


def test_pass_needs_every_check_and_na_only_where_allowed():
    c = BY_ID["T3-P002"]  # one acceptance check
    good = {"AC-1": "yes", "T3-G1": "yes", "T3-G2": "n/a", "T3-G3": "yes"}
    assert rubric.passes(c, good) is True
    assert rubric.passes(c, {**good, "T3-G1": "no"}) is False
    assert rubric.passes(c, {**good, "AC-1": "n/a"}) is False
    assert rubric.passes(c, {k: v for k, v in good.items() if k != "T3-G3"}) is None


def test_digest_ignores_trace_and_tracks_wording():
    out = {"statements": [{"text": "Each order must have at least one line item.", "trace": [1]}]}
    other = copy.deepcopy(out)
    other["statements"][0]["trace"] = [2]
    assert rubric.digest("rulespeak_generation", out) == rubric.digest("rulespeak_generation", other)
    other["statements"][0]["text"] = "An order must have at least one line item."
    assert rubric.digest("rulespeak_generation", out) != rubric.digest("rulespeak_generation", other)


def test_committed_labels_cover_their_checks():
    data = yaml.safe_load(LABELS.read_text(encoding="utf-8"))
    assert data["rubric_version"] == rubric.VERSION
    for e in data["labels"]:
        own = [c.id for c in rubric.checks_for(BY_ID[e["case_id"]])]
        assert list(e["proposed"]) == own, e["case_id"]
        assert set(e["proposed"].values()) <= set(rubric.ANSWERS)
        if e["status"] == "labelled":
            assert set(e["checks"]) == set(own), e["case_id"]


def _agree_all(xlsx: Path, overrides: dict[str, dict[str, str]] | None = None) -> None:
    wb = load_workbook(xlsx)
    for title in tool.SHEETS.values():
        if title not in wb.sheetnames:
            continue
        sh = wb[title]
        header = [c.value for c in sh[1]]
        v = header.index("verdict") + 1
        for r in range(2, sh.max_row + 1):
            cid = sh.cell(r, 1).value
            if overrides and cid in overrides:
                sh.cell(r, v, "Correct")
                for check, answer in overrides[cid].items():
                    sh.cell(r, header.index(tool.SHORT.get(check, check)) + 1, answer)
            else:
                sh.cell(r, v, "Agree")
    wb.save(xlsx)


def test_draft_build_import_and_score_round_trip(tmp_path, oracle):
    labels = tmp_path / "labels.yaml"
    run = tmp_path / "oracle.jsonl"
    run.write_text("".join(json.dumps(r) + "\n" for r in oracle), encoding="utf-8")
    n_draft = sum(rubric.applies(c) for c in CASES)
    assert tool.draft(labels, PILOT, [run]) == n_draft
    assert tool.draft(labels, PILOT, [run]) == 0  # same outputs are not added twice

    # Before labelling, every judged output is unjudged and counts as not passing.
    rep = score_run(CASES, oracle, labels=rubric.load([labels]))
    m = rep.metrics()
    assert m["task_success"] == 1.0 and m["rubric_unjudged"] == n_draft
    assert m["task_success_rubric"] == pytest.approx((60 - n_draft) / 60)

    data = yaml.safe_load(labels.read_text(encoding="utf-8"))
    for e in data["labels"]:
        e["proposed"] = {c.id: "yes" if not c.na_ok else "n/a" for c in rubric.checks_for(BY_ID[e["case_id"]])}
    tool._save(labels, data)
    xlsx = tmp_path / "rubric.xlsx"
    tool.build(labels, PILOT, xlsx)
    _agree_all(xlsx, {"T1-P001": {"T1-R4": "no"}, "T3-P001": {"AC-2": "no"}})
    counts = tool.import_labels(labels, PILOT, xlsx)
    assert counts == {"labelled": n_draft, "unjudged": 0, "pass": n_draft - 2, "fail": 2}

    rep = score_run(CASES, oracle, labels=rubric.load([labels]))
    m = rep.metrics()
    assert m["rubric_unjudged"] == 0
    assert m["task_success_rubric"] == pytest.approx(58 / 60)
    failed = {s.case_id for s in rep.scores if s.rubric == "fail"}
    assert failed == {"T1-P001", "T3-P001"}
    assert "rubric check failed" in next(s for s in rep.scores if s.case_id == "T1-P001").reasons

    # A changed output is not covered by the old label.
    recs = copy.deepcopy(oracle)
    r = next(x for x in recs if x["case_id"] == "T1-P004")
    r["response"]["output"]["statements"][0]["text"] = "A student need not pay a registration fee."
    s = next(x for x in score_run(CASES, recs, labels=rubric.load([labels])).scores if x.case_id == "T1-P004")
    assert s.rubric == "unjudged"


def test_no_labels_leaves_rubric_metrics_out(oracle):
    m = score_run(CASES, oracle).metrics()
    assert m["task_success_rubric"] is None and m["rubric_unjudged"] is None


def test_cli_score_takes_rubric_labels(tmp_path, oracle, capsys):
    run = tmp_path / "oracle.jsonl"
    run.write_text("".join(json.dumps(r) + "\n" for r in oracle), encoding="utf-8")
    assert eval_main(["score", str(PILOT), str(run), "--rubric", str(LABELS)]) == 0
    m = json.loads(capsys.readouterr().out)["metrics"]
    # The committed labels judge model outputs. A reference is judged only where a model wrote it word for word.
    labels = rubric.load([LABELS])
    judged = {
        r["case_id"]
        for r in oracle
        if rubric.applies(BY_ID[r["case_id"]])
        and (r["case_id"], rubric.digest(BY_ID[r["case_id"]]["task"], r["response"]["output"])) in labels.by_key
    }
    assert judged  # e.g. T1-P004, where Qwen3 14B wrote the reference statement
    assert m["rubric_unjudged"] == sum(rubric.applies(c) for c in CASES) - len(judged)
