"""Offline scripted replies exercise the file protocol. No model measurements."""

import json
from pathlib import Path

import pytest
import yaml

from determinagent.eval import comparison
from determinagent.models import FakeAdapter, ModelError

# Scripted engineering evidence; these fixtures do not measure a live model.
ASK = {
    "code": "",
    "questions": [
        {"text": "How should length be counted?", "alternatives": ["Unicode code points", "grapheme clusters"]}
    ],
    "assumptions": [],
    "decision": {
        "mode": "clarify",
        "settled": [],
        "open": [
            {
                "topic": "character counting",
                "source": {"path": "/payload/spec/behavior", "quote": "Shorten text to at most max characters."},
                "question_index": 0,
                "witness": {"args": ["a\u0301bc", 2], "outcomes": [{"returns": "a…"}, {"returns": "a\u0301…"}]},
            }
        ],
    },
}
IMPLEMENT = {
    "mode": "implement",
    "settled": [
        {"topic": "slug format", "source": {"path": "/payload/spec/behavior", "quote": "Turn a title into a URL slug."}}
    ],
    "open": [],
}


def pilot():
    return yaml.safe_load(Path("golden/v1/j2-pilot.yaml").read_text(encoding="utf-8"))["cases"][:2]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def answer(path, *replies):
    for key, reply in zip(read(path / "pending.json"), replies, strict=True):
        packet = read(path / f"{key}.request.json")
        assert "PRIVATE_EDGE" not in json.dumps(packet)
        (path / f"{key}.reply.txt").write_text(json.dumps(reply), encoding="utf-8")


def test_three_way(tmp_path):
    cases = pilot()
    cases[0]["expected"]["hidden_tests"].append({"name": "PRIVATE_EDGE", "args": ["ok"], "returns": "ok"})
    module = {**ASK, "code": cases[0]["expected"]["reference_solution"], "questions": [], "decision": IMPLEMENT}
    bad = {
        **module,
        "code": module["code"].replace("return title", "if (title === 'ok') return 'oops'\n  return title"),
    }
    backend = FakeAdapter([{}, module, bad, ASK, {}, {}])
    opts = {"settings": {"mode": "fixture"}, "commit": "abc"}

    def run():
        return comparison.compare(cases, tmp_path, backend, **opts)

    assert run() == {"pending": 3}
    assert [r["escalate"] for r in read(tmp_path / "routes.json")] == [False, True]
    assert not (tmp_path / "summary.json").exists()
    answer(tmp_path, {}, ASK, ASK)
    assert run() == {"pending": 1}
    answer(tmp_path, module)
    summary = run()
    assert summary == run() == read(tmp_path / "summary.json")
    assert len(backend.calls) == 6
    assert all("PRIVATE_EDGE" not in json.dumps(call) for call in backend.calls)
    assert summary["direct_attempts"] == summary["hybrid_small_attempts"] == summary["small_attempts"] == 3
    assert summary["escalations"] == 1
    assert summary["hybrid_vs_direct"] == {"wins": [], "losses": ["J2-P001"]}
    assert summary["arms"]["direct"]["first"] == 1
    assert summary["arms"]["direct"]["final"] == summary["arms"]["small"]["final"] == 2
    assert summary["arms"]["hybrid"]["first"] == 0
    assert summary["arms"]["hybrid"]["groups"]["ask"] == {"n": 1, "passed": 1}
    assert summary["grid"][4]["ratio"] == pytest.approx((1 + 0.05 * 3 + 0.02 * 2) / 3)
    first, second = read(tmp_path / "ledger.json")
    assert first["small"]["final"] and not first["small"]["first"]
    assert second["calls"]["hybrid_small"] == 2 and second["calls"]["escalations"] == 1
    assert read(tmp_path / "pending.json") == []
    assert read(tmp_path / "direct" / "records.json")[0]["latency_ms"] is None
    cases.reverse()
    with pytest.raises(ValueError, match="changed"):
        run()
    cases.reverse()
    opts["commit"] = "def"
    with pytest.raises(ValueError, match="changed"):
        run()
    opts["commit"] = "abc"
    reply = next((tmp_path / "small").glob("*.reply.json"))
    reply.write_text("{}")
    with pytest.raises(ValueError, match="changed"):
        run()


def test_timeout_and_failed_escalation(tmp_path):
    backend = FakeAdapter([ModelError("private"), ModelError("private")])
    args = (pilot()[1:], tmp_path, backend)
    opts = {"settings": {"mode": "fixture"}, "commit": "abc"}
    assert comparison.compare(*args, **opts) == {"pending": 2}
    answer(tmp_path, ASK, {})
    result = comparison.compare(*args, **opts)
    assert result["n"] == result["escalations"] == 1
    assert result["arms"]["hybrid"]["final"] == result["arms"]["small"]["final"] == 0
    assert result["arms"]["hybrid"]["small_p95_ms"] is None
    assert "private" not in (tmp_path / "small" / "records.json").read_text()
    assert read(tmp_path / "hybrid" / "records.json")[0]["attempts"] == 1


def test_grid_and_order():
    grid = comparison.scenarios(100, 15, 100, 100)
    assert len(grid) == 9
    assert grid[4] == {"r": 0.05, "h": 0.02, "ratio": 0.22, "max_escalations": 23}
    assert all(row["ratio"] is None for row in comparison.scenarios(0, 0, 1, 1))
    cases = pilot()
    records = [{"case_id": c["id"]} for c in cases]
    with pytest.raises(ValueError, match="Mismatched"):
        comparison.evaluate(cases, {"direct": records, "small": records[::-1], "hybrid": records}, [], "run")
    with pytest.raises(ValueError, match="development"):
        comparison.manifest([{**cases[0], "split": "heldout"}], Path("run"), "abc", {}, None)


def test_t2_cli_and_offline_replay(tmp_path, monkeypatch, capsys):
    import sys

    pilot = yaml.safe_load(Path("golden/v1/pilot.yaml").read_text(encoding="utf-8"))
    cases = [c for c in pilot["cases"] if c["task"] == "rulespeak_validation" and c["split"] == "dev"]
    reply = {"form": "conforms", "rationale": "per RS-04", "rs_refs": ["RS-04"], "questions": []}
    fake = FakeAdapter([reply] * (len(cases) * 2))
    monkeypatch.setattr(comparison, "ROOT", tmp_path)
    monkeypatch.setattr(comparison, "local_model", lambda *args: (fake, {"mode": "fixture"}))
    monkeypatch.setattr(comparison.subprocess, "check_output", lambda args, **kw: "" if "status" in args else "abc")
    command = ["comparison", "rulespeak_validation", "trial"]
    monkeypatch.setattr(sys, "argv", command + ["--ollama", "fixture"])
    comparison.main()
    assert json.loads(capsys.readouterr().out)["result"] == {"pending": len(cases)}
    path = tmp_path / "trial"
    answer(path, *([reply] * len(cases)))
    comparison.main()
    result = json.loads(capsys.readouterr().out)["result"]
    assert result["n"] == 20 and result["arms"]["hybrid"]["recall"] == 0
    assert result["escalations"] == 0
    monkeypatch.setattr(sys, "argv", command + ["--replay"])
    comparison.main()
    assert json.loads(capsys.readouterr().out) == {"replay": True, "result": result}
    assert len(fake.calls) == 2 * len(cases)


def test_expired_worker_and_lost_receipt(tmp_path):
    args = (pilot()[1:], tmp_path, FakeAdapter([ASK, ASK]))
    opts = {"settings": {"mode": "fixture"}, "commit": "abc"}
    assert comparison.compare(*args, **opts) == {"pending": 1}
    (key,) = read(tmp_path / "pending.json")
    (tmp_path / f"{key}.timeout.json").write_text(json.dumps({"request": Path(key).name, "status": "timeout"}))
    result = comparison.compare(*args, **opts)
    assert result["direct_attempts"] == 1
    assert result["arms"]["direct"]["final"] == 0 and result["hybrid_vs_direct"]["wins"] == ["J2-P002"]
    next((tmp_path / "small").glob("*.reply.json")).unlink()
    with pytest.raises(ValueError, match="Interrupted"):
        comparison.compare(*args, **opts)
