"""Chat-format training data for the T2 fine-tune, rendered with the runner's own prompt.

    python tools/finetune/build_sft.py OUT.jsonl --synthetic data/finetune/t2-synth-v1.jsonl [--with-dev]

Each line is ``{"id", "source", "form", "messages": [system, user, assistant]}``. The system and
user turns come from ``determinagent.eval.runner.prepare``, so a training example sees exactly
the prompt (T2 prompt v1/1.0.0) and checker evidence that the runner sends at evaluation time.
The assistant turn is the reply JSON in the schema's key order.

``--with-dev`` adds the golden T2 cases whose split is ``dev`` (pilot and batch 2). Their target
is the case's expected form, RS ids and reason; an ``undetermined`` case gets its reason as the
question. Held-out cases are never read for training: the split filter is the only place they
are touched, and the script refuses to write a held-out case id.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

from determinagent.eval.runner import prepare

TASK = "rulespeak_validation"


def _example(case: dict[str, Any], reply: dict[str, Any], source: str) -> dict[str, Any]:
    _, _, prompt = prepare(case)
    return {
        "id": case["id"],
        "source": source,
        "form": reply["form"],
        "prompt_version": prompt.version,
        "messages": [
            {"role": "system", "content": prompt.system},
            {"role": "user", "content": prompt.user},
            {"role": "assistant", "content": json.dumps(reply, ensure_ascii=False)},
        ],
    }


def synthetic(path: str) -> list[dict[str, Any]]:
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        ex = json.loads(line)
        case = {"id": ex["id"], "task": TASK, "split": "dev", "input": {"statement": ex["statement"]}}
        out.append(_example(case, ex["reply"], "synthetic"))
    return out


def dev_cases(golden: list[str]) -> list[dict[str, Any]]:
    out = []
    for p in golden:
        doc = yaml.safe_load(Path(p).read_text(encoding="utf-8"))
        for c in doc["cases"] if isinstance(doc, dict) else doc:
            if c["task"] != TASK or c.get("split") != "dev":
                continue
            exp = c["expected"]
            reply = {
                "form": exp["form"],
                "rationale": exp.get("reason") or "",
                "rs_refs": list(exp.get("rs_refs") or []),
                "questions": [{"text": exp.get("reason") or "", "alternatives": []}]
                if exp["form"] == "undetermined"
                else [],
            }
            status = (c.get("label") or {}).get("status") or "draft"
            out.append(_example(c, reply, f"golden-dev-{status}"))
    return out


def heldout_ids(golden: list[str]) -> set[str]:
    ids = set()
    for p in golden:
        doc = yaml.safe_load(Path(p).read_text(encoding="utf-8"))
        ids |= {c["id"] for c in (doc["cases"] if isinstance(doc, dict) else doc) if c.get("split") == "heldout"}
    return ids


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out")
    ap.add_argument("--synthetic", default="data/finetune/t2-synth-v1.jsonl")
    ap.add_argument("--with-dev", action="store_true")
    ap.add_argument("--golden", action="append", default=None)
    a = ap.parse_args(argv)
    golden = a.golden or ["golden/v1/pilot.yaml", "golden/v1/batch2.yaml"]
    rows = synthetic(a.synthetic) if a.synthetic else []
    if a.with_dev:
        rows += dev_cases(golden)
    leaked = {r["id"] for r in rows} & heldout_ids(golden)
    if leaked:
        print(f"refusing to write held-out cases: {sorted(leaked)}", file=sys.stderr)
        return 1
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    forms: dict[str, int] = {}
    for r in rows:
        forms[r["form"]] = forms.get(r["form"], 0) + 1
    print(f"{len(rows)} training examples written to {a.out} ({forms})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
