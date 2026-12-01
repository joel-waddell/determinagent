"""Rubric labels for T1 and T3 model outputs: draft them, build a workbook, import it.

    python tools/golden/rubric.py draft  LABELS.yaml GOLDEN.yaml RUN.jsonl [RUN.jsonl ...]
    python tools/golden/rubric.py build  LABELS.yaml GOLDEN.yaml out.xlsx [--blind]
    python tools/golden/rubric.py import LABELS.yaml GOLDEN.yaml labelled.xlsx

"draft" adds an entry for every output that passes the deterministic checks
on a T1 or T3 draft case, unless an entry for the same case and output digest
is already there. Claude then fills each entry's "proposed" answers. "build"
writes one sheet per task: grey columns are the case, the model output and
Claude's proposal; yellow columns are the expert's. "import" reads them back:
Agree takes the proposal, Correct takes the expert's answers (a blank answer
keeps the proposal), and either way the entry becomes "labelled". The checks
are defined in determinagent.eval.rubric and docs/evaluation.md.

"--blind" is for comparing arms of one model (R1, docs/rules-first-pipeline.md):
it drops the model column and puts each case's outputs in a fixed shuffled
order, so neither a column nor a row's position tells the labeller the arm.
An output that two arms produced word for word is one entry, labelled once.
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import yaml
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from determinagent.eval import rubric  # noqa: E402

GREY = PatternFill("solid", fgColor="EEEEEE")
YELLOW = PatternFill("solid", fgColor="FFF4C2")
BLANK = PatternFill("solid", fgColor="BBBBBB")
WRAP = Alignment(wrap_text=True, vertical="top")
VERDICTS = ["Agree", "Correct"]

SHEETS = {"rulespeak_generation": "T1 Rubric", "gherkin_requirements": "T3 Rubric"}
SHORT = {
    "T1-R1": "R1 kind and force",
    "T1-R2": "R2 subject and scope",
    "T1-R3": "R3 facts kept",
    "T1-R4": "R4 nothing added",
    "T1-R5": "R5 complete",
    "T1-R6": "R6 right terms",
    "T3-G1": "G1 nothing added",
    "T3-G2": "G2 boundaries",
    "T3-G3": "G3 scenario shape",
}


class _Lit(str):
    pass


yaml.add_representer(
    _Lit, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", s, style="|" if "\n" in s else None)
)


def _cases(path: Path) -> dict[str, dict]:
    return {c["id"]: c for c in yaml.safe_load(path.read_text(encoding="utf-8"))["cases"]}


def _load(path: Path) -> dict:
    if path.exists():
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {}


def _save(path: Path, data: dict) -> None:
    for e in data["labels"]:
        if e.get("output") and "\n" in e["output"]:
            e["output"] = _Lit(e["output"])
    header = "".join(line + "\n" for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("#"))
    path.write_text(header + yaml.dump(data, sort_keys=False, allow_unicode=True, width=120), encoding="utf-8")


def draft(labels_path: Path, golden_path: Path, runs: list[Path]) -> int:
    cases = list(_cases(golden_path).values())
    data = _load(labels_path)
    data.setdefault("rubric_version", rubric.VERSION)
    data.setdefault("golden", golden_path.as_posix())
    data.setdefault("labels", [])
    seen = {(e["case_id"], e["output_sha256"]) for e in data["labels"]}
    added = 0
    for run in runs:
        records = [json.loads(line) for line in run.read_text(encoding="utf-8").splitlines() if line.strip()]
        for e in rubric.draft_entries(cases, records):
            if (e["case_id"], e["output_sha256"]) not in seen:
                seen.add((e["case_id"], e["output_sha256"]))
                data["labels"].append(e)
                added += 1
    if not labels_path.exists():
        labels_path.write_text("", encoding="utf-8")
    _save(labels_path, data)
    return added


def _context(case: dict) -> str:
    if case["task"] == "rulespeak_generation":
        return f"{case['input']['intent']}\n\nVocabulary: {', '.join(case['input']['vocabulary'])}"
    r = case["input"]["requirement"]
    lines = [f"Role: {r['role']}"] if r.get("role") else []
    lines.append(f"Capability: {r['capability']}")
    if r.get("benefit"):
        lines.append(f"Benefit: {r['benefit']}")
    return "\n".join(lines + [f"- {a}" for a in r.get("acceptance_criteria", [])])


def _reference(case: dict) -> str:
    e = case["expected"]
    if case["task"] == "rulespeak_generation":
        lines = list(e["reference_statements"])
        lines += [f"Proposed: {p['term']}: {p['definition']}" for p in e.get("vocabulary_proposals", [])]
        return "\n".join(lines) + f"\n\nRS ids: {', '.join(e['rs_refs'])}"
    return e.get("reference_feature") or ""


def _acs(case: dict) -> str:
    return "\n".join(f"AC-{i}: {t}" for i, t in enumerate(case["expected"].get("acceptance_checks", []), 1))


def _proposal(entry: dict, ids: list[str]) -> str:
    p = entry.get("proposed") or {}
    lines = [f"{SHORT.get(i, i)}: {p.get(i, '?')}" for i in ids]
    if entry.get("proposal_note"):
        lines += ["", entry["proposal_note"]]
    return "\n".join(lines)


def _columns(task: str, n_acs: int) -> list[tuple[str, str]]:
    """(check id, header) for the yellow answer columns."""
    if task == "rulespeak_generation":
        return [(c.id, SHORT[c.id]) for c in rubric.T1_CHECKS]
    return [(f"AC-{i}", f"AC-{i}") for i in range(1, n_acs + 1)] + [(c.id, SHORT[c.id]) for c in rubric.T3_CHECKS]


README = [
    "DeterminAgent rubric labelling: does the model output mean what the case asks for?",
    "",
    "Every row is one model output that already passes the deterministic checks (RuleSpeak or Gherkin profile,",
    "guidance type, criteria coverage). The checkers settle form. These checks settle meaning, which they can't.",
    "Answer each check for the model output only, not for the reference. The reference is one acceptable answer,",
    "shown to remind you what the case means. A different wording that means the same thing passes.",
    "",
    "How to label a row:",
    "  verdict: Agree if Claude's proposal (grey) is right on every check. Correct if any answer is wrong:",
    "  then put your answer in that check's yellow column (yes, no or n/a). Blank check cells keep the proposal.",
    "  notes: say why, in a few words, whenever you answer no or correct a proposal.",
    "  Leave verdict blank for rows you have not looked at. They stay unjudged and count as not passing.",
    "",
    "An output passes the rubric when every check is yes. Only the boundary check (T3 G2) may be n/a,",
    "when the criteria have no limit. Any no fails the case, even if every checker passed.",
    "",
    "T1 RuleSpeak generation (six checks, the same for every case):",
]
for _c in rubric.T1_CHECKS:
    README.append(f"  {SHORT[_c.id]}: {_c.question} ({', '.join(_c.rs_refs)})")
README += [
    "",
    "T3 Gherkin (one check per acceptance check you labelled, then three general checks):",
    "  AC-n: a scenario tests this acceptance check, and its Then asserts it. Dark grey: the case has fewer.",
]
for _c in rubric.T3_CHECKS:
    README.append(f"  {SHORT[_c.id]}: {_c.question}" + (" (n/a if the criteria have no limit)" if _c.na_ok else ""))
README += [
    "",
    "Rough time: 1 to 2 minutes a row. Each label is tied to the exact output text (output id), so it is reused",
    "whenever a later run produces the same output, and a changed output is judged again.",
]


def blind_order(entries: list[dict], seed: str = "r1") -> list[dict]:
    """Group by case, then shuffle each case's outputs with a seed fixed by the case id."""
    out: list[dict] = []
    for cid in sorted({e["case_id"] for e in entries}):
        group = sorted((e for e in entries if e["case_id"] == cid), key=lambda e: e["output_sha256"])
        random.Random(f"{seed}:{cid}").shuffle(group)
        out += group
    return out


def build(labels_path: Path, golden_path: Path, out_path: Path, blind: bool = False) -> None:
    cases = _cases(golden_path)
    entries = [e for e in _load(labels_path)["labels"] if e["status"] != "labelled"]
    if blind:
        entries = blind_order(entries)
    wb = Workbook()
    ws = wb.active
    ws.title = "README"
    for i, line in enumerate(README, 1):
        ws.cell(i, 1, line).font = Font(bold=(i == 1), size=14 if i == 1 else 11)
    ws.column_dimensions["A"].width = 150
    for task, title in SHEETS.items():
        rows = [e for e in entries if cases[e["case_id"]]["task"] == task]
        if not rows:
            continue
        n_acs = max((len(cases[e["case_id"]]["expected"].get("acceptance_checks", [])) for e in rows), default=0)
        answers = _columns(task, n_acs)
        ids = [i for i, _ in answers]
        grey = [("id", 11), ("output id", 18)] + ([] if blind else [("model", 16)])
        grey.append(("intent" if task == "rulespeak_generation" else "requirement", 42))
        if task == "gherkin_requirements":
            grey.append(("acceptance checks", 38))
        grey += [
            ("reference (your label)", 50 if task == "rulespeak_generation" else 60),
            ("model output to judge", 55 if task == "rulespeak_generation" else 65),
            ("Claude's proposal", 34),
        ]
        yellow = [("verdict", 10)] + [(h, 11) for _, h in answers] + [("notes", 40)]
        sh = wb.create_sheet(title)
        for j, (h, w) in enumerate(grey + yellow, 1):
            cell = sh.cell(1, j, h)
            cell.font, cell.fill = Font(bold=True), GREY if j <= len(grey) else YELLOW
            cell.alignment = WRAP
            sh.column_dimensions[cell.column_letter].width = w
        for i, e in enumerate(rows, 2):
            c = cases[e["case_id"]]
            own = {chk.id for chk in rubric.checks_for(c)}
            vals = [e["case_id"], e["output_sha256"]]
            vals += [] if blind else [(e.get("system") or "").removeprefix("ollama:")]
            vals.append(_context(c))
            if task == "gherkin_requirements":
                vals.append(_acs(c))
            vals += [_reference(c), e["output"], _proposal(e, [x for x in ids if x in own])]
            for j, v in enumerate(vals, 1):
                cell = sh.cell(i, j, v)
                cell.alignment, cell.fill = WRAP, GREY
            for j in range(len(grey) + 1, len(grey) + len(yellow) + 1):
                cell = sh.cell(i, j)
                cell.alignment, cell.fill = WRAP, YELLOW
            for k, cid in enumerate(ids):
                if cid not in own:
                    cell = sh.cell(i, len(grey) + 2 + k, "—")
                    cell.fill = BLANK
        last = len(rows) + 1
        col = sh.cell(1, len(grey) + 1).column_letter
        dv = DataValidation(type="list", formula1='"' + ",".join(VERDICTS) + '"', allow_blank=True)
        dv.add(f"{col}2:{col}{last}")
        sh.add_data_validation(dv)
        dv = DataValidation(type="list", formula1='"yes,no,n/a,—"', allow_blank=True)
        first = sh.cell(1, len(grey) + 2).column_letter
        end = sh.cell(1, len(grey) + 1 + len(ids)).column_letter
        dv.add(f"{first}2:{end}{last}")
        sh.add_data_validation(dv)
        sh.freeze_panes = "B2"
    wb.save(out_path)


def import_labels(labels_path: Path, golden_path: Path, xlsx_path: Path, labeller: str = "domain expert") -> dict:
    cases = _cases(golden_path)
    data = _load(labels_path)
    by_key = {(e["case_id"], e["output_sha256"]): e for e in data["labels"]}
    wb = load_workbook(xlsx_path, data_only=True)
    counts = {"labelled": 0, "unjudged": 0, "pass": 0, "fail": 0}
    for title in SHEETS.values():
        if title not in wb.sheetnames:
            continue
        sh = wb[title]
        header = list(next(sh.iter_rows(min_row=1, max_row=1, values_only=True)))
        pos = {h: i for i, h in enumerate(header) if h}
        start = pos["verdict"]
        long_id = {v: k for k, v in SHORT.items()}
        for row in sh.iter_rows(min_row=2, values_only=True):
            if not row or not row[0]:
                continue
            e = by_key[(row[0], row[pos["output id"]])]
            verdict = row[start]
            if not verdict:
                counts["unjudged"] += 1
                continue
            own = {chk.id for chk in rubric.checks_for(cases[e["case_id"]])}
            answers = dict(e.get("proposed") or {})
            if verdict == "Correct":
                for h, j in pos.items():
                    cid = long_id.get(h, h)
                    if j > start and cid in own and row[j] not in (None, "", "—"):
                        answers[cid] = str(row[j]).strip().lower()
            bad = {k: v for k, v in answers.items() if v not in rubric.ANSWERS}
            if bad or set(answers) != own:
                raise ValueError(f"{e['case_id']} {e['output_sha256']}: answers {answers} do not cover {sorted(own)}")
            notes = row[pos["notes"]] if pos["notes"] < len(row) else None
            e.update(checks=answers, status="labelled", verdict=verdict, labelled_by=labeller, notes=notes or None)
            counts["labelled"] += 1
            counts["pass" if rubric.passes(cases[e["case_id"]], answers) else "fail"] += 1
    _save(labels_path, data)
    return counts


def main(argv: list[str]) -> int:
    if len(argv) < 4 or argv[0] not in {"draft", "build", "import"}:
        print(__doc__)
        return 2
    cmd, labels, golden, *rest = argv
    if cmd == "draft":
        print(f"{draft(Path(labels), Path(golden), [Path(r) for r in rest])} entries added")
    elif cmd == "build":
        build(Path(labels), Path(golden), Path(rest[0]), blind="--blind" in rest[1:])
    else:
        print(import_labels(Path(labels), Path(golden), Path(rest[0])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
