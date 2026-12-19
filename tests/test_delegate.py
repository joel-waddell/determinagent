import json
from pathlib import Path

import pytest
import yaml

from determinagent.eval.delegate import exchange

GOLDEN = Path(__file__).resolve().parents[1] / "golden" / "v1"


def case(filename="pilot", task="rulespeak_validation"):
    data = yaml.safe_load((GOLDEN / f"{filename}.yaml").read_text(encoding="utf-8"))
    return next(c for c in data["cases"] if c["task"] == task)


def pending(path):
    (key,) = json.loads((path / "pending.json").read_text())
    return json.loads((path / f"{key}.request.json").read_text()), path / f"{key}.reply.txt"


def test_repair_replay_and_isolation(tmp_path):
    c = case()
    assert exchange([c], tmp_path) == {"pending": 1, "complete": 0}
    packet, first = pending(tmp_path)
    assert set(packet) == {"task", "system", "schema", "messages"}
    assert len(packet["messages"]) == 1
    first.write_text("not json")
    assert exchange([c], tmp_path)["pending"] == 1
    repair, second = pending(tmp_path)
    assert first != second and repair["messages"][1]["content"] == "not json"
    assert not (tmp_path / "summary.json").exists()
    second.write_text(
        json.dumps({"form": c["expected"]["form"], "rationale": "per RS-04", "rs_refs": ["RS-04"], "questions": []})
    )
    result = exchange([c], tmp_path)
    assert result == exchange([c], tmp_path)
    assert result["calls"] == 2 and result["metrics"]["task_success"] == 1
    for metric in ("cost_per_request", "latency_p95_ms", "routing_accuracy"):
        assert result["metrics"][metric] is None
    with pytest.raises(ValueError, match="changed"):
        exchange([c], tmp_path, escalation=True)
    second.write_text("changed")
    with pytest.raises(ValueError, match="changed"):
        exchange([c], tmp_path)
    first.unlink()
    with pytest.raises(ValueError, match="Missing recorded"):
        exchange([c], tmp_path)


def test_escalation_has_no_retry(tmp_path):
    c = case()
    exchange([c], tmp_path, escalation=True)
    _, reply = pending(tmp_path)
    reply.write_text("invalid")
    result = exchange([c], tmp_path, escalation=True)
    assert result["calls"] == 1
    assert result["metrics"]["task_success"] == 0


def test_j2_never_exports_hidden_tests(tmp_path):
    c = case("j2-pilot", "js_generation")
    c["expected"] = {"hidden_tests": ["PRIVATE_SENTINEL"]}
    exchange([c], tmp_path)
    packet, _ = pending(tmp_path)
    assert "PRIVATE_SENTINEL" not in json.dumps(packet)
    assert "js_generation" == packet["task"]
    with pytest.raises(ValueError, match="changed"):
        exchange([{**c, "expected": {}}], tmp_path)
    with pytest.raises(ValueError, match="development"):
        exchange([{**c, "split": "heldout"}], tmp_path)
    with pytest.raises(ValueError, match="unique"):
        exchange([c, c], tmp_path)
