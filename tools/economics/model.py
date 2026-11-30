"""Unit economics for one DeterminAgent service (Workstream E, Amendment 2).

Reads a service's inputs (config/economics/<service>.yaml) and prints the tables used
in docs/economics/<service>.md: cost to serve per option, break-even volume per price,
and the value of a draft to a customer who reviews it.

    python tools/economics/model.py config/economics/gherkin.yaml
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import yaml


def load(path: str | Path) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def cost_per_request(option: dict, usage: dict, monthly_requests: float | None = None) -> float:
    """Serving cost of one validated feature. Token counts already include retries."""
    kind = option["kind"]
    if kind == "token_api":
        return (usage["input_tokens"] * option["price_in"] + usage["output_tokens"] * option["price_out"]) / 1e6
    if kind == "serverless_gpu":
        return option["gpu_seconds_per_request"] * option["gpu_price_per_second"]
    if kind == "dedicated_gpu":
        fixed = dedicated_monthly(option)
        capacity = option["requests_per_hour"] * option["replicas"] * 730
        if monthly_requests is None or monthly_requests <= 0:
            raise ValueError("a dedicated option needs a monthly volume")
        if monthly_requests > capacity:
            extra = math.ceil((monthly_requests - capacity) / (option["requests_per_hour"] * 730))
            fixed += extra * option["gpu_price_per_hour"] * 730
        return fixed / monthly_requests
    raise ValueError(f"unknown serving kind {kind!r}")


def dedicated_monthly(option: dict) -> float:
    return option["gpu_price_per_hour"] * 730 * option["replicas"]


def break_even(price: float, option: dict, cfg: dict, fixed: float) -> dict:
    """Paid features and customers a month at which revenue covers all costs."""
    usage, pay = cfg["usage"], cfg["payments"]
    per_customer = usage["requests_per_customer"]
    invoice_per_request = pay["per_invoice"] / per_customer
    net = price * (1 - pay["percent"]) - invoice_per_request
    if option["kind"] == "dedicated_gpu":
        fixed = fixed + dedicated_monthly(option)
        variable = 0.0
    else:
        variable = cost_per_request(option, usage)
    margin = net - variable
    if margin <= 0:
        return {"requests": None, "customers": None, "margin": margin}
    requests = fixed / margin
    return {"requests": requests, "customers": requests / per_customer, "margin": margin}


def draft_value(pass_rate: float, review: dict) -> dict:
    """Minutes and money a reviewed draft saves against writing the feature by hand."""
    minutes = review["write_by_hand"] - review["review_good_draft"] - (1 - pass_rate) * review["fix_bad_draft"]
    return {"minutes": minutes, "usd": minutes * review["hourly_rate"] / 60}


def value_per_point(review: dict) -> float:
    """What one rubric point is worth to the customer, per feature."""
    return review["fix_bad_draft"] * review["hourly_rate"] / 60 / 100


def crossover(token_option: dict, dedicated: dict, usage: dict) -> float | None:
    """Monthly volume above which the dedicated option is cheaper than a token API.

    None when it never is: a fully used replica costs gpu_price_per_hour / requests_per_hour
    per feature, and adding replicas past capacity never lowers that floor.
    """
    token = cost_per_request(token_option, usage)
    if dedicated["gpu_price_per_hour"] / dedicated["requests_per_hour"] >= token:
        return None
    # Below the floor, the configured replicas break even before they run out of capacity.
    return dedicated_monthly(dedicated) / token


def stage_customers(
    fixed: float,
    margin: float,
    conversion: float,
    free_accounts: float,
    cost_per_free: float,
    ad_per_free: float = 0.0,
):
    """Paying customers that cover a stage's fixed cost and the free usage past the allowance it implies.

    Each paying customer brings 1 / conversion free accounts. Those past the free allowance cost
    cost_per_free a month each, and every free account earns ad_per_free a month from ads.
    None when free usage grows faster than margin and ads together.
    """
    if fixed <= 0:
        return 0.0
    inside = margin + ad_per_free / conversion
    if inside > 0 and (fixed / inside) / conversion <= free_accounts:
        return fixed / inside
    net = margin + (ad_per_free - cost_per_free) / conversion
    if net <= 0:
        return None
    return (fixed - free_accounts * cost_per_free) / net


def ad_revenue_per_free_account(cfg: dict) -> float:
    """Monthly ad revenue from one free account using its whole cap (0 when ads are off)."""
    ads = cfg.get("ads")
    if not ads or not ads.get("enabled", False):
        return 0.0
    cap = cfg["freemium"]["free_cap_per_account"]
    return cap * ads["rendered_share"] * ads["impressions_per_feature"] * ads["cpm"] / 1000


def ad_impressions(cfg: dict, free_accounts: float) -> float:
    ads = cfg["ads"]
    return (
        free_accounts * cfg["freemium"]["free_cap_per_account"] * ads["rendered_share"] * ads["impressions_per_feature"]
    )


def option_by_id(cfg: dict, option_id: str) -> dict:
    for o in cfg["serving"]:
        if o["id"] == option_id:
            return o
    raise KeyError(option_id)


def customer_margin(cfg: dict, option: dict) -> float:
    """Monthly contribution of one paying customer served on a per-request option."""
    usage, pay, price = cfg["usage"], cfg["payments"], cfg["freemium"]["price"]
    per_request = price * (1 - pay["percent"]) - cost_per_request(option, usage)
    return usage["requests_per_customer"] * per_request - pay["per_invoice"]


def free_host(cfg: dict, host: dict) -> dict:
    """What one free hosting allowance supports under the free cap."""
    fm = cfg["freemium"]
    option = option_by_id(cfg, host["option"])
    unit = cost_per_request(option, cfg["usage"])
    features = host["allowance_usd"] / unit
    accounts = features / fm["free_cap_per_account"]
    return {
        "features": features,
        "accounts": accounts,
        "cost_per_account": fm["free_cap_per_account"] * unit,
        "margin": customer_margin(cfg, option),
        "option": option,
    }


def freemium_report(cfg: dict) -> list[str]:
    fm = cfg["freemium"]
    lo, hi = fm["conversion_range"]
    conv = fm["conversion"]
    cap = fm["free_cap_per_account"]
    out = [
        f"## Freemium: free cap {cap} features per account a month, paid at {fmt_usd(fm['price'])}",
        "",
        "| Free host | Free features a month | Free accounts at the cap | Paying customers "
        f"at {lo:.0%} / {conv:.0%} / {hi:.0%} | Margin per paying customer a month |",
        "| --- | --- | --- | --- | --- |",
    ]
    hosts = [free_host(cfg, h) for h in fm["free_hosts"]]
    for h, r in zip(fm["free_hosts"], hosts, strict=True):
        paying = " / ".join(f"{r['accounts'] * c:.1f}" for c in (lo, conv, hi))
        out.append(
            f"| {h['label']} | {fmt_n(r['features'])} | {fmt_n(r['accounts'])} | {paying} | {fmt_usd(r['margin'])} |"
        )
    out.append("")
    for h, r in zip(fm["free_hosts"], hosts, strict=True):
        out.append(
            f"- {h['label']}: a free account costs {fmt_usd(r['cost_per_account'])} a month past the "
            f"allowance. Growing the free tier pays for itself while conversion stays above "
            f"{r['cost_per_account'] / r['margin']:.2%}."
        )
    out += [
        "",
        "### Stages: when to scale up",
        "",
        f"Paying customers each stage needs, and the free accounts that takes at {conv:.0%} conversion. "
        f"Served on {hosts[0]['option']['label']}.",
        "",
        "| Stage | Fixed a month | Paying customers to break even | Free accounts needed | "
        "Free usage past the allowance a month | Enter when |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    first = hosts[0]
    ad_rows = []
    for st in fm["stages"]:
        customers = stage_customers(st["fixed"], first["margin"], conv, first["accounts"], first["cost_per_account"])
        if customers is None:
            out.append(f"| {st['name']} | {fmt_usd(st['fixed'])} | never | never | — | {st['enter']} |")
            continue
        accounts = customers / conv
        over = max(0.0, accounts - first["accounts"]) * first["cost_per_account"]
        out.append(
            f"| {st['name']} | {fmt_usd(st['fixed']) if st['fixed'] else '$0'} | {fmt_n(customers)} | "
            f"{fmt_n(accounts)} | {fmt_usd(over) if over else '$0'} | {st['enter']} |"
        )
        ad_rows.append((st, customers))
    out.append("")
    ad = ad_revenue_per_free_account(cfg)
    if ad:
        out += ads_report(cfg, first, ad, ad_rows)
    return out


def ads_report(cfg: dict, host: dict, ad: float, rows: list) -> list[str]:
    ads, fm = cfg["ads"], cfg["freemium"]
    conv = fm["conversion"]
    out = [
        f"## Ads on the free tier: {fmt_usd(ads['cpm'])} CPM to the publisher, "
        f"{ads['rendered_share']:.0%} of free features shown to a person",
        "",
        f"- One free account at the cap earns {fmt_usd(ad)} a month from ads, against "
        f"{fmt_usd(host['cost_per_account'])} to serve it past the free allowance on {host['option']['label']}.",
        f"- The free allowance alone ({fmt_n(host['accounts'])} accounts) shows "
        f"{fmt_n(ad_impressions(cfg, host['accounts']))} ads a month, worth {fmt_usd(host['accounts'] * ad)}. "
        f"An ad network needs at least {fmt_n(ads['min_monthly_impressions'])} a month.",
        "",
        "| Stage | Paying customers without ads | With ads | Ad impressions a month | Ad revenue a month |",
        "| --- | --- | --- | --- | --- |",
    ]
    for st, without in rows:
        with_ads = stage_customers(st["fixed"], host["margin"], conv, host["accounts"], host["cost_per_account"], ad)
        if with_ads is None:
            out.append(f"| {st['name']} | {fmt_n(without)} | never | — | — |")
            continue
        accounts = with_ads / conv
        imps = ad_impressions(cfg, accounts)
        if imps < ads["min_monthly_impressions"]:
            out.append(
                f"| {st['name']} | {fmt_n(without)} | {fmt_n(without)} (below the ad network minimum) | "
                f"{fmt_n(imps)} | $0 |"
            )
            continue
        out.append(
            f"| {st['name']} | {fmt_n(without)} | {fmt_n(with_ads)} | {fmt_n(imps)} | {fmt_usd(accounts * ad)} |"
        )
    out.append("")
    return out


def fmt_usd(x: float) -> str:
    if x >= 100:
        return f"${x:,.0f}"
    if x >= 1:
        return f"${x:,.2f}"
    if x >= 0.001:
        return f"${x:.4f}"
    return f"${x:.5f}"


def fmt_n(x: float | None) -> str:
    return "never" if x is None else f"{math.ceil(x):,}"


def report(cfg: dict) -> str:
    usage, review = cfg["usage"], cfg["human_review"]
    options = cfg["serving"]
    out = [f"# {cfg['service']}: unit economics (inputs v{cfg['version']})", ""]

    out += [
        "## Cost to serve one validated feature",
        "",
        "| Option | 10k / month | 100k / month | 1M / month |",
        "| --- | --- | --- | --- |",
    ]
    for o in options:
        cells = [fmt_usd(cost_per_request(o, usage, v)) for v in (1e4, 1e5, 1e6)]
        out.append(f"| {o['label']} | " + " | ".join(cells) + " |")
    out.append("")

    tokens = [o for o in options if o["kind"] == "token_api"]
    for d in (o for o in options if o["kind"] == "dedicated_gpu"):
        for t in tokens:
            x = crossover(t, d, usage)
            verdict = "is never cheaper than" if x is None else "is cheaper than"
            tail = "." if x is None else f" above {fmt_n(x)} features a month."
            out.append(f"- {d['label']} costs {fmt_usd(dedicated_monthly(d))} a month and {verdict} {t['label']}{tail}")
    out.append("")

    for case, items in cfg["fixed_costs"].items():
        fixed = sum(items.values())
        out += [
            f"## Break-even, {case} ({fmt_usd(fixed)} a month before serving)",
            "",
            f"Paid features a month (paying customers at {usage['requests_per_customer']} features each).",
            "",
            "| Option | " + " | ".join(f"{fmt_usd(p)} / feature" for p in cfg["prices"]) + " |",
            "| --- |" + " --- |" * len(cfg["prices"]),
        ]
        for o in options:
            cells = []
            for p in cfg["prices"]:
                be = break_even(p, o, cfg, fixed)
                if be["requests"] is None:
                    cells.append("never")
                else:
                    cells.append(f"{fmt_n(be['requests'])} ({fmt_n(be['customers'])})")
            out.append(f"| {o['label']} | " + " | ".join(cells) + " |")
        out.append("")

    out += [
        "## Value of a reviewed draft",
        "",
        "| Rubric pass rate | Minutes saved per feature | Value per feature |",
        "| --- | --- | --- |",
    ]
    q = cfg["quality"]
    for p in sorted({0.3, 0.6, q["current_rubric_pass"], 0.85, q["target_rubric_pass"], 0.95}):
        v = draft_value(p, review)
        out.append(f"| {p:.0%} | {v['minutes']:.1f} | {fmt_usd(v['usd'])} |")
    out += ["", f"One rubric point is worth {fmt_usd(value_per_point(review))} per feature to the customer.", ""]

    if "freemium" in cfg:
        out += freemium_report(cfg)
    return "\n".join(out)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    print(report(load(argv[1])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
