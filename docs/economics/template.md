# Service economics template (E.2)

Use this to decide whether a DeterminAgent service can be charged for, and at what quality. It is written for any service that turns a typed request into a checked output with a small or open-weight model and is offered free today. The [Gherkin analysis](gherkin.md) is the worked example.

**Time:** two to four agent sessions per service, plus Joel's time for any interviews. **Output:** one `docs/economics/<service>.md` and one `config/economics/<service>.yaml`.

## How to run it

1. Copy [`config/economics/gherkin.yaml`](../../config/economics/gherkin.yaml) to `config/economics/<service>.yaml`.
2. Fill in every input, tagging each one `measured`, `quoted` (with a dated source) or `assumed`.
3. Run `python tools/economics/model.py config/economics/<service>.yaml` and paste the tables into the doc. `tests/test_economics.py` checks that every config in the folder still renders.
4. Write the doc with the sections below, in this order, and keep the verdict first.
5. Rerun when an input that moves the answer is measured (E.6).

## Inputs

| Block | What goes in it | Where it usually comes from |
| --- | --- | --- |
| `unit` | What one paid request is. Bill only requests that end Resolved. `unit_short` is the one-word name the report uses, such as statement or requirement (default: feature), and `unit_plural` its plural when adding an s is wrong | The task's output contract |
| Chained services | For a bundle of tasks run as one unit (such as rules then tests), sum the tokens and GPU seconds of each link, and bill the bundle as one unit | Each link's screen |
| `base_case` | Developer API, per seat, self-hosted licence or bundled | Joel |
| `usage` | Input and output tokens per request with retries, attempts per request, and requests per customer a month | Screen run files (`input_tokens`, `output_tokens`, `attempts`), plus the rendered prompt from `eval run --dry-run` for uncached input |
| `quality` | Current rubric or task success, and the program target | The task's latest screen, scored on expert labels |
| `serving` | Every way to run it, as `token_api` (price per million tokens), `serverless_gpu` (GPU seconds per request) or `dedicated_gpu` (replicas, capacity per hour). Always include the cheapest frontier small model as a do-it-yourself reference | Vendor price pages, screen latency |
| `fixed_costs` | Monthly costs before serving, at least a `lean` and a `staffed` case | Joel |
| `payments` | Card fee percent and per-invoice fee | Payment provider |
| `prices` | Three to five candidate prices per unit | Market anchors (below) |
| `freemium` | Free hosts (an allowance in dollars a month on one serving option, and whether it is a hard cap), the free cap per account, the conversion rate and range, the planning price, and the scaling stages with their fixed costs and entry triggers | Free-tier pages, Joel |
| `ads` | Whether ads run on the free tier, the publisher CPM, the share of free units a person sees (0 for a pure API), impressions per unit and the ad network's monthly minimum | Ad network publisher pages; the share is assumed until a beta measures it |
| `subscription` | An optional low-paywall plan for individuals: the segment, the free host that serves it, prices and planning price, annual plan share and discount, billing fee, units per subscriber, free cap before the paywall, the stages to test, and conversion and churn at each quality level | Joel for the segment; churn and conversion benchmarks until a beta measures them |
| `human_review` | Minutes to write one by hand, to review a good draft and to fix a bad one, and the reviewer's hourly cost | Timed in the 0.6 user tests, or assumed and flagged |

## Sections of the doc

### 1. Verdict

One line, then three to six numbered findings. The line takes one of four forms:

- **Charge now.** The quality bar is met, and break-even is reachable at stage 1 or 2.
- **Free beta, charge at the bar.** The service is useful under review but doesn't yet beat do-it-yourself by enough.
- **Bundle only.** It can't carry fixed costs alone, so it is sold as one endpoint of several.
- **Keep free or drop.** No price clears the alternatives.

Add the proposed quality bar to start charging, and say that it is a proposal.

### 2. The service and the unit

What the customer sends, what they get, what is guaranteed by a deterministic check, and what is billed.

### 3. Cost to serve

The model's table at 10k, 100k and 1M a month, and the crossover volumes for dedicated GPUs. State whether the program's cost target separates the SLM from the cheapest frontier small model.

### 4. Market and alternatives

A table of what the buyer can use instead, with prices and a dated source for each. It always includes:

- **Do it yourself:** prompting a hosted model directly.
- **Bundled assistants** the buyer already pays for.
- **Specialist tools** in the buyer's workflow.
- **By hand.**

Then give the price anchor and the range to model. Say what was not sized, and state break-even in customers so it can be checked against real sign-ups.

### 5. Human-review model and quality bar

The draft-value table from the model, and the value of one rubric point per unit. Then set the tiers:

| Tier | Review | Quality bar (default) | Price position |
| --- | --- | --- | --- |
| Draft | Always, by the customer | ≥ program target **and** ≥ do-it-yourself + 10 points, on held-out cases | At or below the anchor |
| Autonomous | None or sampled | ≥ 95% on held-out cases, every deterministic check passing, with receipts | At or above the anchor |

Change the defaults only with a reason. For example, when an error is expensive (money moved, a control missed), raise the autonomous bar or drop that tier.

### 6. Pricing and break-even

The lean and staffed tables. Say which inputs move break-even most.

### 7. Freemium and scaling stages

The free-host table, the conversion break-even for growing the free tier, and the stages table. Use the levers in this order:

1. free cap per account;
2. daily limits;
3. paid priority;
4. buying free capacity only above the conversion break-even.

Each stage needs an entry trigger written as a measurable condition (paid margin covering the stage's fixed cost for N months), not as a date.

If `ads` is on, also add the ads table: ad revenue per free account against its serving cost, whether the allowance clears the network minimum, and paying customers per stage with and without ads. Say which surfaces can carry an ad. A raw API response can't, because nobody sees it.

### 7b. Subscription (if `subscription` is on)

- **The surface,** which for individuals is never an API.
- **The price table,** with net per subscriber and lifetime value at each churn level.
- **How many free users** the free host carries at the paywall's free cap.
- **Break-even subscribers per stage,** with the new free users a month each quality level needs.
- **Subscribers kept per 1,000 new free users a month,** at each quality level.
- **Risks:** data rules for individuals using a tool at work, expensing, and early churn.

### 8. Alternatives to the base case

Per seat, self-hosted licence and bundled, each with when it would win.

### 9. Proposed target changes

The changes to program metrics this analysis suggests, marked as proposals for Joel. Never edit the baseline targets from this workstream.

### 10. Assumptions that move the answer

A table of each assumption: value used, what it moves, how to measure it, and when. Order by how much it moves the verdict.

### 11. Sources

Each with an access date. Prices go stale, so E.6 re-checks them.

## Monetization feasibility score

The [domain list](domains.md) uses this score to rank services *before* a full analysis. It also sets their first performance targets. Score each criterion 1 to 5.

| Criterion | Weight | 1 | 5 |
| --- | --- | --- | --- |
| Willingness to pay | 25% | Buyers expect it free | A budgeted, regulated or expensive task |
| Lift over do-it-yourself | 25% | A frontier model prompted directly does as well | Deterministic checks catch errors that direct prompting leaves in |
| Deterministic checkability | 20% | Only a human can judge it | A parser, test or engine decides most of it |
| Private or self-hosted demand | 15% | Inputs are public | Inputs can't leave the buyer's network |
| Reuse of DeterminAgent assets | 15% | New checker, golden set and intake | Extends an existing profile and checker |

**Score** = weighted mean, from 1 to 5. A score of 3.5 or more goes to a full analysis. From 2.5 to 3.5 it is bundle-only, and below 2.5 it is dropped.

**First performance targets** for a scored domain, before its own analysis:

- **Well-formedness:** 100% after retry, because the checker guarantees it.
- **Draft tier:** rubric or task success ≥ max(85%, do-it-yourself + 10 points).
- **Autonomous tier:** ≥ 95%, only where checkability is 4 or more.
- **Cost per unit:** ≤ 10% of the planning price, with a free account inside a free host's allowance at the free cap.
- **End-to-end p95:** ≤ 15 s for an interactive API.
