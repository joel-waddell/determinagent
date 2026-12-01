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


def test_crossover_is_none_when_dedicated_floor_is_above_token_cost():
    dedicated = {"kind": "dedicated_gpu", "gpu_price_per_hour": 0.8, "replicas": 2, "requests_per_hour": 2000}
    cheap = {"kind": "token_api", "price_in": 0.051, "price_out": 0.335}
    dear = {"kind": "token_api", "price_in": 2.0, "price_out": 10.0}
    assert model.crossover(cheap, dedicated, USAGE) is None
    x = model.crossover(dear, dedicated, USAGE)
    assert x == pytest.approx(1168 / 0.009)
    assert model.cost_per_request(dedicated, USAGE, x * 1.01) < model.cost_per_request(dear, USAGE)


def test_stage_customers_cover_free_overage():
    # margin 5, conversion 10%, 100 free accounts inside the allowance, 0.1 per extra free account
    n = model.stage_customers(100, 5.0, 0.10, 100, 0.1)
    over = max(0, n / 0.10 - 100) * 0.1
    assert n * 5.0 == pytest.approx(100 + over)
    assert model.stage_customers(10, 5.0, 0.10, 100, 0.1) == pytest.approx(2)
    assert model.stage_customers(100, 0.5, 0.10, 0, 0.1) is None
    assert model.stage_customers(0, 5.0, 0.10, 0, 0.1) == 0


def test_ads_lower_stage_break_even_and_switch_off_cleanly():
    without = model.stage_customers(100, 5.0, 0.10, 100, 0.1)
    with_ads = model.stage_customers(100, 5.0, 0.10, 100, 0.1, ad_per_free=0.2)
    assert with_ads < without
    n = with_ads
    revenue = n * 5.0 + (n / 0.10) * 0.2
    assert revenue == pytest.approx(100 + max(0, n / 0.10 - 100) * 0.1)
    cfg = {"freemium": {"free_cap_per_account": 50}, "ads": {"enabled": False}}
    assert model.ad_revenue_per_free_account(cfg) == 0
    cfg["ads"] = {"enabled": True, "cpm": 2.0, "rendered_share": 0.5, "impressions_per_feature": 1}
    assert model.ad_revenue_per_free_account(cfg) == pytest.approx(0.05)


def test_subscription_net_counts_fees_annual_plans_and_serving():
    cfg = {
        "usage": {"input_tokens": 0, "output_tokens": 1_000_000},
        "payments": {"percent": 0.0, "per_invoice": 0.30},
        "subscription": {
            "annual_share": 0.0,
            "annual_discount": 0.2,
            "billing_percent": 0.0,
            "features_per_subscriber": 10,
        },
    }
    opt = {"kind": "token_api", "price_in": 0.0, "price_out": 0.01}  # $0.01 a feature
    assert model.subscription_net(cfg, 5.0, opt) == pytest.approx(5.0 - 0.30 - 0.10)
    cfg["subscription"]["annual_share"] = 1.0
    assert model.subscription_net(cfg, 5.0, opt) == pytest.approx(4.0 - 0.025 - 0.10)


def test_unit_word_uses_irregular_plural():
    assert model.unit_word({}, plural=True) == "features"
    assert model.unit_word({"unit_short": "policy", "unit_plural": "policies"}, plural=True) == "policies"
    assert model.unit_word({"unit_short": "policy"}) == "policy"
