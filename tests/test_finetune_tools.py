"""The T2 fine-tune data tools: deterministic synthetic data, no held-out leakage."""

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / "finetune" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod  # dataclasses look their module up here
    spec.loader.exec_module(mod)
    return mod


synth = _load("t2_synth")
sft = _load("build_sft")
GOLDEN = [str(ROOT / "golden/v1/pilot.yaml"), str(ROOT / "golden/v1/batch2.yaml")]


def test_committed_synthetic_data_is_reproducible(tmp_path):
    out = tmp_path / "s.jsonl"
    synth.main([str(out), "--golden", GOLDEN[0], "--golden", GOLDEN[1]])
    assert out.read_text() == (ROOT / "data/finetune/t2-synth-v1.jsonl").read_text()


def test_synthetic_covers_all_three_forms_with_questions_only_when_undetermined():
    rows = [json.loads(x) for x in (ROOT / "data/finetune/t2-synth-v1.jsonl").read_text().splitlines()]
    assert {r["reply"]["form"] for r in rows} == {"conforms", "needs_revision", "undetermined"}
    for r in rows:
        assert bool(r["reply"]["questions"]) == (r["reply"]["form"] == "undetermined")


def test_decontaminate_drops_a_near_copy_of_a_heldout_statement():
    held = synth.heldout_statements(GOLDEN)
    assert held
    exs = [{"statement": held[0]}, {"statement": "A tenant must pay a deposit within 14 days of the move-in date."}]
    kept, dropped = synth.decontaminate(exs, held)
    assert dropped == 1 and kept == exs[1:]


def test_dev_cases_never_include_heldout():
    rows = sft.dev_cases(GOLDEN)
    assert len(rows) == 47
    assert not {r["id"] for r in rows} & sft.heldout_ids(GOLDEN)
    assert rows[0]["messages"][0]["role"] == "system" and json.loads(rows[0]["messages"][2]["content"])["form"]
