from copy import deepcopy
from pathlib import Path

import pytest

from determinagent.eval import challenge, runner


def test_reserve_is_scorer_only(tmp_path):
    pilot = challenge.locked(Path("golden/v1/j2-pilot.yaml"), challenge.PILOT)["cases"][:2]
    original = deepcopy(pilot)
    edge = {"args": ["Another! Example"], "returns": "another-example"}
    reserve = {"J2-P001": edge, "J2-P002": "ask"}
    strengthened = challenge.strengthen(pilot, reserve)
    assert pilot == original
    assert strengthened[0]["expected"]["hidden_tests"][-1]["args"] == edge["args"]
    assert strengthened[1] == pilot[1]
    assert runner.prepare(strengthened[0]) == runner.prepare(pilot[0])
    with pytest.raises(ValueError, match="ordered"):
        challenge.strengthen(pilot[::-1], reserve)
    with pytest.raises(ValueError, match="control"):
        challenge.strengthen(pilot, {**reserve, "J2-P002": edge})
    with pytest.raises(ValueError, match="repeated"):
        challenge.strengthen(pilot, {**reserve, "J2-P001": pilot[0]["input"]["spec"]["examples"][0]})
    altered = tmp_path / "reserve.yaml"
    altered.write_text("changed")
    with pytest.raises(ValueError, match="SHA-256"):
        challenge.load(altered)
