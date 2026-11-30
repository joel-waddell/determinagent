import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
spec = importlib.util.spec_from_file_location("econ_model", ROOT / "tools" / "economics" / "model.py")
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)

CONFIGS = sorted((ROOT / "config" / "economics").glob("*.yaml"))
USAGE = {"input_tokens": 2000, "output_tokens": 500, "requests_per_customer": 100}


def test_token_api_cost():
    opt = {"kind": "token_api", "price_in": 2.0, "price_out": 10.0}
    assert model.cost_per_request(opt, USAGE) == pytest.approx(0.009)


def test_dedicated_cost_falls_with_volume_and_adds_replicas_past_capacity():
    opt = {"kind": "dedicated_gpu", "gpu_price_per_hour": 1.0, "replicas": 1, "requests_per_hour": 100}
    assert model.cost_per_request(opt, USAGE, 730) == pytest.approx(1.0)
    assert model.cost_per_request(opt, USAGE, 73_000) == pytest.approx(0.01)
    # one hour of capacity past the first replica needs a second replica
    assert model.cost_per_request(opt, USAGE, 73_100) == pytest.approx(2 * 730 / 73_100)


def test_break_even_is_never_when_price_does_not_cover_variable_cost():
    cfg = {"usage": USAGE, "payments": {"percent": 0.0, "per_invoice": 0.0}}
    opt = {"kind": "serverless_gpu", "gpu_price_per_second": 0.01, "gpu_seconds_per_request": 10}
    assert model.break_even(0.05, opt, cfg, 100)["requests"] is None
    be = model.break_even(0.20, opt, cfg, 100)
    assert be["requests"] == pytest.approx(1000)
    assert be["customers"] == pytest.approx(10)


def test_draft_value():
    review = {"write_by_hand": 30, "review_good_draft": 7, "fix_bad_draft": 15, "hourly_rate": 60}
    assert model.draft_value(1.0, review)["minutes"] == pytest.approx(23)
    assert model.draft_value(0.0, review)["usd"] == pytest.approx(8)
    assert model.value_per_point(review) == pytest.approx(0.15)


@pytest.mark.parametrize("path", CONFIGS, ids=lambda p: p.stem)
def test_every_service_config_renders(path):
    text = model.report(model.load(path))
    assert "## Cost to serve" in text and "## Value of a reviewed draft" in text
