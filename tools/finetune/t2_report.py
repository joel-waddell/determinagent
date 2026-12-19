"""Score T2 fine-tune run files side by side: success per split, per expected form, and paired tests.

    python tools/finetune/t2_report.py BASE.jsonl TUNED.jsonl [MORE.jsonl ...] [--pairs BASE:TUNED ...]
    python tools/finetune/t2_report.py docs/finetune/t2-lora-v1-records.jsonl --pairs qwen3-4b-base:qwen3-4b-lora-s

Every run file is scored with the normal scorer against the pilot and batch 2 golden cases.
Rows are split into the pilot (dev, Joel's labels), batch 2 dev and batch 2 held-out (both still
Claude's draft labels). ``--pairs`` names run files (by stem) to compare with an exact McNemar
test on held-out and on all cases.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import yaml

from determinagent.eval.gate import mcnemar_exact
from determinagent.eval.score import score_case

GOLDEN = ["golden/v1/pilot.yaml", "golden/v1/batch2.yaml"]
TASK = "rulespeak_validation"


def cases() -> dict[str, dict[str, Any]]:
    out = {}
    for p in GOLDEN:
        doc = yaml.safe_load(Path(p).read_text(encoding="utf-8"))
        for c in doc["cases"] if isinstance(doc, dict) else doc:
            if c["task"] == TASK:
                out[c["id"]] = c
    return out


def group(c: dict[str, Any]) -> str:
    if c["id"].startswith("T2-P"):
        return "pilot dev"
    return f"batch 2 {c['split']}"


def compact(rec: dict[str, Any], c: dict[str, Any]) -> dict[str, Any]:
    """A row of docs/finetune/*-records.jsonl: the verdict, not the whole runner record."""
    return {
        "ok": rec["status"] == "resolved" and rec.get("form") == c["expected"]["form"],
        "form": rec.get("form"),
        "expected": c["expected"]["form"],
        "first_pass": bool(rec.get("first_pass_wellformed")),
        "latency_ms": rec.get("latency_ms") or 0.0,
    }


def load(path: str, golden: dict[str, dict[str, Any]]) -> dict[str, dict[str, dict[str, Any]]]:
    """Runs in a file, by name. A runner run file is one run named after the file; a compact
    records file (rows with a ``run`` field) holds several runs."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    if lines and "run" in json.loads(lines[0]):
        runs: dict[str, dict[str, dict[str, Any]]] = {}
        for line in lines:
            rec = json.loads(line)
            if rec["case_id"] in golden:
                runs.setdefault(rec["run"], {})[rec["case_id"]] = compact(rec, golden[rec["case_id"]])
        return runs
    return {Path(path).stem: score(lines, golden)}


def score(lines: list[str], golden: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    out = {}
    for line in lines:
        rec = json.loads(line)
        c = golden.get(rec["case_id"])
        if c is None:
            continue
        s = score_case(c, rec)
        res = (rec.get("response", {}).get("output") or {}).get("results") or [{}]
        out[c["id"]] = {
            "ok": s.success,
            "form": res[0].get("form"),
            "expected": c["expected"]["form"],
            "first_pass": bool(rec.get("first_pass_wellformed")),
            "latency_ms": rec.get("latency_ms") or 0.0,
        }
    return out


def _pct(n: int, d: int) -> str:
    return f"{n}/{d} ({100 * n / d:.0f}%)" if d else "-"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--pairs", nargs="*", default=[])
    a = ap.parse_args(argv)
    golden = cases()
    scored = {name: s for r in a.runs for name, s in load(r, golden).items()}
    groups = ["pilot dev", "batch 2 dev", "batch 2 heldout"]
    forms = ["conforms", "needs_revision", "undetermined"]
    print("| Run | " + " | ".join(groups) + " | All | " + " | ".join(f"{f} (all)" for f in forms) + " |")
    print("| --- " * (len(groups) + len(forms) + 2) + "|")
    for name, s in scored.items():
        cells = []
        for g in [*groups, None]:
            ids = [i for i in s if g is None or group(golden[i]) == g]
            cells.append(_pct(sum(s[i]["ok"] for i in ids), len(ids)))
        for f in forms:
            ids = [i for i in s if s[i]["expected"] == f]
            cells.append(_pct(sum(s[i]["ok"] for i in ids), len(ids)))
        print(f"| {name} | " + " | ".join(cells) + " |")
    print("\n| Run | Precision | Recall | First pass well-formed | p95 latency |")
    print("| --- | --- | --- | --- | --- |")
    defective = {"needs_revision", "undetermined"}
    for name, s in scored.items():
        tp = sum(s[i]["form"] in defective and s[i]["expected"] in defective for i in s)
        fp = sum(s[i]["form"] in defective and s[i]["expected"] not in defective for i in s)
        fn = sum(s[i]["form"] not in defective and s[i]["expected"] in defective for i in s)
        lat = sorted(s[i]["latency_ms"] for i in s)
        p95 = lat[min(len(lat) - 1, math.ceil(0.95 * len(lat)) - 1)] / 1000 if lat else 0.0
        print(
            f"| {name} | {_pct(tp, tp + fp)} | {_pct(tp, tp + fn)} | "
            f"{_pct(sum(s[i]['first_pass'] for i in s), len(s))} | {p95:.1f} s |"
        )
    for pair in a.pairs:
        b, t = pair.split(":")
        for label, keep in (("held-out", lambda i: golden[i]["split"] == "heldout"), ("all", lambda i: True)):
            ids = [i for i in scored[b] if i in scored[t] and keep(i)]
            lost = [i for i in ids if scored[b][i]["ok"] and not scored[t][i]["ok"]]
            gained = [i for i in ids if not scored[b][i]["ok"] and scored[t][i]["ok"]]
            p = mcnemar_exact(len(lost), len(gained))
            print(
                f"\n{b} -> {t}, {label} ({len(ids)} cases): gained {len(gained)} {gained}, lost {len(lost)} {lost}, "
                f"exact McNemar p = {p:.3f}"
            )
    print("\nPer case (held-out):")
    for i in sorted(i for i in golden if golden[i]["split"] == "heldout"):
        row = [f"{n}={scored[n][i]['form'] if i in scored[n] else '-'}" for n in scored]
        print(f"  {i} expected {golden[i]['expected']['form']}: " + ", ".join(row))
    return 0


if __name__ == "__main__":
    sys.exit(main())
