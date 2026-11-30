# Gherkin generation: monetization economics (E.1)

This is the first service run through Workstream E ([program of work, Amendment 2](../program-of-work.md#workstream-e-service-economics-amendment-2)). It asks whether the T3 Gherkin service can be sold, to whom, at what price and quality, and what volume pays for it. The method is the reusable [template](template.md), and the numbers come from [`config/economics/gherkin.yaml`](../../config/economics/gherkin.yaml) through [`tools/economics/model.py`](../../tools/economics/model.py).

Status: first pass, 2026-11-30. The base case is a **pay-per-request developer API, sold freemium** (Joel's choices). Free usage is capped so that free traffic stays inside free hosting allowances, and capacity is bought only as paid requests arrive. Every input is tagged measured, quoted or assumed, and the assumptions that move the answer are listed at the end with how to measure them.

## Verdict

**Charge for validation, not for generation, and don't charge yet.** In the template's terms, that is *free beta, charge at the bar* now, and *bundle only* for the long run.

1. **Serving cost doesn't decide anything.** A validated feature costs $0.00045 to generate on Claude Haiku 5.5, $0.003 on a self-hosted Qwen3 8B and $0.009 on Sonnet 5.5. Any price a developer would pay is 10 to 400 times that. Break-even is set by fixed costs and price, not by the model.
2. **A self-hosted SLM is not the cheapest option for an API.** A hosted open-weight model is: Qwen3 30B-A3B on Cloudflare Workers AI costs $0.00027 a feature. Haiku 5.5 is also cheaper than Qwen3 8B on a serverless GPU at every volume, and cheaper than two always-on L4s below about 2.6 million features a month. The SLM's case is privacy, self-hosting and price control, not unit cost.
3. **Quality is worth far more than cost to the buyer.** Under the [human-review model](#human-review-model), one rubric point is worth about $0.19 per feature to the customer, so a tool that is 25 points better saves them about $4.70 per feature. Compute is a rounding error next to that.
4. **At 60% on the rubric, the service has nothing to charge for yet.** A developer can prompt Haiku 5.5 directly for under a tenth of a cent. What DeterminAgent adds is the checker pipeline: the official parser, criterion coverage, the scenario checks and the retry loop. That is only worth paying for once it gives clearly better features than direct prompting. Today's 60% is a free-beta level.
5. **Freemium on free hosting works from day one.** Cloudflare Workers AI's free daily allocation covers about 12,000 features a month on Qwen3 30B-A3B. At 50 free features per account, that is about 245 free accounts, and about 7 paying customers at 3% conversion. Two paying customers cover the $5 a month that turns on paid overage. Each extra free account costs about $0.01 a month, so growing the free tier pays for itself at any conversion above 0.3%. The catch is that Qwen3 30B-A3B has not been screened yet. See [Freemium](#freemium-and-when-to-scale-up).
6. **Ads are a small top-up, not a revenue stream.** An ad earns only when a person sees it, on the playground page, in the CLI or in an IDE panel. A feature fetched by a script earns nothing. At $2.50 CPM with 30% of free features seen, a free account earns about $0.04 a month. That covers its own serving cost on Workers AI ($0.01) but not on a self-hosted 8B ($0.17). Ad networks also need at least 10,000 views a month, which the free allowance alone doesn't reach. From stage 2 on, ads cut the paying customers needed by about a quarter. See [Ads](#ads-on-the-free-tier).
7. **A $5-a-month subscription for individual business analysts is a credible second offer, and quality drives it.** At today's 60%, the assumed figures are 2% conversion and 12% monthly churn. That keeps about 167 subscribers, or $717 a month, for every 1,000 new free users a month. At 85%, the same traffic keeps about three times as many. The free allowance carries about 1,200 free users at 10 features each. See [Subscription](#subscription-for-individual-business-analysts).
8. **Alone, it's a lean side income, not a business.** With $200 a month of fixed cost, the API breaks even at about 4,400 paid features a month at $0.05 each, which is about 45 customers. If it has to carry a quarter of an engineer, that becomes about 88,000 features and 880 customers. A niche developer API is unlikely to reach that. Sharing fixed costs across several validated-generation endpoints is what makes it work, which is why the [domain list](domains.md) matters.

**Proposed quality bar to start charging (not adopted, needs Joel):** rubric pass of at least 85%, *and* at least 10 points above Haiku 5.5 prompted directly without the checkers, on the held-out split. The existing 85% target is unchanged. The new part is the comparison with the do-it-yourself alternative.

## The service and the unit

- **What the customer sends:** a typed requirement (capability, actor, acceptance criteria), as in the v1 request contract.
- **What they get:** one Gherkin feature that parses with the official parser, covers every criterion, and passes the scenario checks. Or they get a clarifying question.
- **Unit of sale:** one *validated feature*, meaning a request that ends Resolved. Rejected and Violated requests are not billed. The retry rate is a cost to us, not the customer.

## Cost to serve

Inputs: 2,000 input and 500 output tokens per request including retries (assumed: the rendered prompt is about 5,200 characters, and screen 9 needed 1.15 attempts per request on Qwen3 8B). Ollama's measured counts are lower, at 1,142 in and 318 out, because it reuses its prompt cache.

| Option | 10k / month | 100k / month | 1M / month |
| --- | --- | --- | --- |
| Claude Haiku 5.5 (API) | $0.00045 | $0.00045 | $0.00045 |
| Claude Sonnet 5.5 (API, the program's LLM baseline) | $0.0090 | $0.0090 | $0.0090 |
| Qwen3 30B-A3B, Cloudflare Workers AI (not yet screened) | $0.00027 | $0.00027 | $0.00027 |
| Qwen3 8B, serverless L4 | $0.0033 | $0.0033 | $0.0033 |
| Qwen3 14B, serverless L4 | $0.0053 | $0.0053 | $0.0053 |
| Qwen3 8B, two always-on L4s with batching | $0.1168 | $0.0117 | $0.0012 |

- Two always-on L4s cost $1,168 a month. They beat Sonnet 5.5 above about 130,000 features a month, and Haiku 5.5 above about 2.6 million. They never beat Qwen3 30B-A3B on Workers AI, because a fully used L4 still costs $0.0004 a feature.
- Serverless GPU seconds are assumed: about 12 s per request on an L4 plus 25% idle before scale-down. Screen 9 ran at 21 output tokens a second on a free T4, with p95 latency of 47 s (8B) and 76 s (14B). A paying developer won't accept 47 s, so a production deployment needs at least an L4, and the latency target needs setting in Phase 1.
- Colab is not a serving option. It is free for screening only.

**What this means for the program.** The cost target is 20% of the LLM baseline (Sonnet 5.5). Haiku 5.5 already meets it at 5%, with no self-hosting. So the program's cost metric no longer separates an SLM from a frontier small model. This is flagged for Joel, not changed: the [proposed target changes](#proposed-target-changes-not-adopted) below say how.

## Market and alternatives

What a developer can use instead, as of 2026-11-30 (sources at the end):

| Alternative | What it costs them | What it gives them |
| --- | --- | --- |
| Prompt a hosted model directly | Under $0.001 a feature on Haiku 5.5, about $0.01 on Sonnet 5.5 | Gherkin that often parses. No coverage check, no boundary checks, no receipts |
| General assistants they already pay for | GitHub Copilot Business is $19 a user a month, with usage credits. Atlassian Rovo comes bundled in Jira and Confluence plans as credits | Write Gherkin on request inside tools they already use |
| Jira test-generation apps | AI Test Case Generator for Jira is free up to 10 users, then $1.10 a user a month and less at volume. Its metered plans run from $100 for 300 test cases ($0.33 each) to $2,000 for 10,000 ($0.20 each). AssertThat lists AI scenario generation on its free tiers (its price estimator didn't load, so not confirmed) | Generation inside the test-management workflow |
| Write it by hand | About $37 a feature at 30 minutes and $75 an hour (assumed) | Full control |

**Reading.** Generation is commoditised and priced near zero. The only per-generation anchor found is $0.20 to $0.33 per test case, inside a Jira workflow. A standalone API has to sit below that, so the price range modelled is **$0.02 to $0.20 a feature**, with **$0.05** as the planning price. What a buyer would pay extra for is the guarantee: every feature parses, every criterion is covered, boundaries are tested on both sides, and each answer carries a receipt. That only has value if it measurably beats direct prompting.

**Not yet sized:** how many developer teams would call a Gherkin API. BDD is a minority practice, and no reliable public count was found. The break-even is therefore stated in customers, so it can be checked against the first 20 sign-ups instead of a market estimate.

## Human-review model

Nobody ships a generated feature unreviewed today, so the value of a draft is the reviewer time it saves. The assumed times are 30 minutes to write a feature by hand, 7 minutes to review a good draft, and 15 more to fix a bad one, at a $75 loaded hourly rate.

| Rubric pass rate | Minutes saved per feature | Value per feature |
| --- | --- | --- |
| 30% | 12.5 | $15.62 |
| 60% (today) | 17.0 | $21.25 |
| 85% (target) | 20.8 | $25.94 |
| 95% | 22.2 | $27.81 |

Two things follow:

- **Even a 60% draft saves time under review,** so a free or beta draft tier is useful today.
- **What the customer pays for is the difference from their alternative.** It is not the absolute value. Each rubric point is worth $0.19 a feature, so the gap between DeterminAgent and direct prompting is what can be priced.

Two service tiers follow from this:

| Tier | Human review | Quality bar | Price position |
| --- | --- | --- | --- |
| Draft | Always, by the customer | Rubric ≥ 85% and ≥ direct prompting + 10 points | $0.02 to $0.10 a feature |
| Autonomous, such as features written straight into CI | None, or by sampling | Rubric ≥ 95% on held-out cases, every deterministic check passing, and receipts | Premium, at the $0.20 anchor or above |

The review times are the weakest inputs. The 0.6 intake user tests can time them at no extra cost: have each tester write one feature by hand, review one good draft and fix one bad draft.

## Pricing and break-even

Payments are 2.9% plus $0.30 an invoice. Each customer is billed monthly for 100 features (assumed).

**Lean: $200 a month of tooling, and Joel's time is not costed.** The table shows paid features a month, with customers in brackets.

| Option | $0.02 | $0.05 | $0.10 | $0.20 |
| --- | --- | --- | --- | --- |
| Claude Haiku 5.5 (API) | 12,524 (126) | 4,435 (45) | 2,136 (22) | 1,049 (11) |
| Claude Sonnet 5.5 (API) | 26,955 (270) | 5,472 (55) | 2,351 (24) | 1,098 (11) |
| Qwen3 8B, serverless L4 | 15,279 (153) | 4,738 (48) | 2,204 (23) | 1,065 (11) |
| Qwen3 14B, serverless L4 | 18,032 (181) | 4,973 (50) | 2,253 (23) | 1,077 (11) |
| Qwen3 8B, two always-on L4s | 83,314 (834) | 30,033 (301) | 14,538 (146) | 7,155 (72) |

**Staffed: $3,950 a month, with a quarter of an engineer for upkeep and support.**

| Option | $0.02 | $0.05 | $0.10 | $0.20 |
| --- | --- | --- | --- | --- |
| Claude Haiku 5.5 (API) | 247,339 (2,474) | 87,584 (876) | 42,179 (422) | 20,708 (208) |
| Claude Sonnet 5.5 (API) | 532,346 (5,324) | 108,072 (1,081) | 46,416 (465) | 21,680 (217) |
| Qwen3 8B, serverless L4 | 301,758 (3,018) | 93,558 (936) | 43,517 (436) | 21,026 (211) |
| Qwen3 14B, serverless L4 | 356,113 (3,562) | 98,205 (983) | 44,497 (445) | 21,252 (213) |
| Qwen3 8B, two always-on L4s | 311,694 (3,117) | 112,361 (1,124) | 54,389 (544) | 26,768 (268) |

- **The serving choice barely moves break-even** at these prices. The exceptions are always-on GPUs at low volume and Sonnet at $0.02.
- **Price and fixed cost move it a lot.** At $0.20, the price only an autonomous tier could charge, even the staffed case needs about 210 customers.
- **Free tier:** covered next.

## Freemium and when to scale up

Joel's model: give a free allowance, size the free cap so that free traffic fits inside free hosting allowances, and buy capacity only as paid requests arrive. The tables come from the `freemium` block of the config. Free cap is 50 features per account a month, and the paid price is $0.05 a feature.

| Free host | Free features a month | Free accounts at the cap | Paying customers at 1% / 3% / 5% | Margin per paying customer a month |
| --- | --- | --- | --- | --- |
| Cloudflare Workers AI free allocation (10,000 neurons a day), Qwen3 30B-A3B | 12,245 | 245 | 2.4 / 7.3 / 12.2 | $4.53 |
| Modal Starter monthly credit ($30), Qwen3 8B on a serverless L4 | 9,010 | 181 | 1.8 / 5.4 / 9.0 | $4.22 |

- **Workers AI is the better free host.** Its allocation is a hard daily cap, so free traffic can't create a bill. Past the allocation, a free account costs $0.0135 a month, so widening the free tier pays for itself at any conversion above 0.30%. On Modal's credit, a free account costs $0.17, and widening only pays above 3.9% conversion.
- **The model is the open question.** Workers AI hosts Qwen3 30B-A3B, but not the screened Qwen3 8B. Screening 30B-A3B on T3 is the first step. Sixty cases use about 1,500 neurons, so a screen fits inside one day's free allocation. It needs Joel's Cloudflare account and an API token, and a check that Workers AI accepts the runner's JSON schema.
- **The checker pipeline can also run free.** The JavaScript core could run in Cloudflare Workers (free plan), or the Python core in Cloud Run, whose free tier covers 2 million requests and 180,000 vCPU-seconds a month. The checkers take milliseconds per request. Whether they fit inside the Workers free plan's CPU limit per request is unmeasured.
- **Conversion is assumed at 3%,** with a range of 1% to 5%. One published benchmark puts good self-serve freemium conversion at 3% to 5%, with a median of 5% for developer-focused companies.

**The levers, in the order to use them:**

1. **Free cap per account (50 a month).** If free demand outgrows the allowance, lower the cap before paying for free usage. At 25, the same allowance serves about 490 accounts.
2. **Daily limits.** The allocation resets daily, at about 400 features a day, so a per-account daily limit (such as 10) stops one account using up a day's allocation.
3. **Paid priority.** From stage 1, paid requests go through paid overage and never queue behind the free cap.
4. **Buy free capacity** only when measured conversion is above the break-even (0.30% on Workers AI).

**Stages and their triggers.** The table gives the paying customers each stage needs to break even, and the free accounts that takes at 3% conversion, served on Workers AI. Break-even covers the stage's fixed cost *and* the free usage past the allowance that those free accounts bring.

| Stage | Fixed a month | Paying customers to break even | Free accounts needed | Free usage past the allowance a month | Enter when |
| --- | --- | --- | --- | --- | --- |
| 0: free hosting | $0 | 0 | 0 | $0 | Launch: Workers AI free allocation for the model, and a free tier for the checkers |
| 1: paid overage on | $5 | 2 | 37 | $0 | First paying customer: turn on Workers Paid so paid requests bill as overage |
| 2: lean | $200 | 49 | 1,608 | $18 | Paid margin covers $200 of metering, monitoring and support tooling, two months running |
| 3: warm GPU | $784 | 192 | 6,381 | $83 | A screened model needs its own GPU for quality or latency, and paid margin covers one always-on L4 plus stage 2 |
| 4: staffed | $3,950 | 968 | 32,254 | $431 | Paid margin covers a quarter of an engineer plus tooling, three months running |

- **Stages 0 and 1 are reachable with almost no risk.** The out-of-pocket cost is $0 to $5 a month.
- **Stage 2 needs about 1,600 free accounts.** That is the first real test of demand.
- **Stage 4 needs about 32,000 free accounts for Gherkin alone,** which is unlikely. That is the case for sharing stages 2 to 4 across several services.
- Free allowances change: Cloudflare moved three models to paid plans in July 2026. If the allowance disappears, 245 free accounts cost about $3.30 a month on paid Workers AI, so the plan survives it.

## Ads on the free tier

Joel asked whether ad revenue can be modelled. It can, as a top-up on the free tier. The inputs are in the `ads` block of the config.

**Where an ad could appear, and whether it earns:**

| Surface | Can carry an ad? | Notes |
| --- | --- | --- |
| Raw API response (JSON) | No | Nobody sees it. Networks pay only for an ad a person sees, and EthicalAds counts one after a second in view. A "sponsored" field in the JSON would also be noise in the customer's pipeline |
| Playground or docs page | Yes | Standard developer display networks (EthicalAds, Carbon) |
| Command-line tool | Yes, early access | Carbon's CLI SDK shows one ad between commands or sessions. It is early access, and impression reporting isn't built yet |
| IDE extension panel | Not yet | Carbon lists IDE components as not built |
| A single sponsor ("free tier sponsored by …") | Yes, by deal | Priced per deal, not per view. A 7,000-subscriber developer newsletter sells a week for $750, which gives a sense of scale. Not modelled until there is an audience to offer |

**Rates (Q4 2026):** EthicalAds publishers earn about $2.25 to $2.75 per 1,000 views (a 70% share of advertiser prices from $3.10 to $8.00), and need 50,000 page views a month. Carbon pays publishers $1.50 to $2.30 per 1,000, accepts sites from 10,000 views a month, and runs no other network alongside it. The model uses $2.50, with 30% of free features seen by a person (assumed) and one ad per feature.

**What it adds:**

- **One free account at the cap earns $0.0375 a month,** against $0.0135 to serve it past the free allowance on Workers AI. So ads pay for widening the free tier on Workers AI. On a serverless 8B, a free account costs $0.17, which ads don't cover.
- **The free allowance alone shows about 3,700 ads a month,** worth about $9, which is below both networks' minimums. Ads start to count from stage 2.

| Stage | Paying customers without ads | With ads | Ad impressions a month | Ad revenue a month |
| --- | --- | --- | --- | --- |
| 2: lean | 49 | 37 | 18,457 | $46 |
| 3: warm GPU | 192 | 147 | 73,252 | $183 |
| 4: staffed | 968 | 741 | 370,313 | $926 |

**Risks the model doesn't price:**

- Developers distrust ads in a tool that sells correctness. An ad beside a "validated" feature may read as a lower-grade product.
- Ads compete with the paid tier for attention. They can also *help* it, since "no ads" becomes a reason to pay, so test both in the beta.
- Carbon's exclusivity rules out mixing networks.
- The share of free features a person sees is the biggest unknown. It is 0% for a pure API, and the playground and CLI are what lift it.

**Recommendation:** leave ads off at launch. Turn them on at stage 2, on the playground page only, if measured traffic passes a network's minimum. Weigh a single free-tier sponsor once there are a few thousand active free accounts.

## Subscription for individual business analysts

Joel's option: a very low paywall for business analysts who pay out of their own pocket to make their own work faster and better. It is modelled alongside the API base case, on the same backend and free host. The inputs are in the `subscription` block of the config.

**Surface.** A BA won't call an API. The product is a web app: paste a user story and its acceptance criteria, get a checked feature, and copy it into Jira. A later step is a browser helper that adds a button inside Jira or Azure DevOps. The checks are shown as the selling point, with every criterion covered, both sides of every limit tested, and a note on anything the checks couldn't confirm.

**Price.** The modelled prices are $3, $5 and $9 a month, with $5 as the planning price and an annual plan at 20% off. The anchors are general assistants a BA may already pay for: ChatGPT Go is $8 a month (with ads) and Plus is $20. Jira test-generation apps cost about $1 a user, but the employer pays for those. Card and billing fees take 2.9% + 30¢ plus 0.7%, so $5 nets about $4.30 after serving costs. Fees are 17% of a $3 plan, which is why the annual plan matters. A merchant of record, which handles sales tax and VAT for individual buyers, costs more per sale. That isn't modelled.

| Price a month | Net per subscriber a month | Lifetime value at 12% / 8% / 5% monthly churn |
| --- | --- | --- |
| $3 | $2.49 | $20.75 / $31.13 / $49.80 |
| $5 | $4.30 | $35.85 / $53.78 / $86.05 |
| $9 | $7.93 | $66.06 / $99.09 / $159 |

**Free hosting.** At 10 free features a month before the paywall, Workers AI's free allowance carries about 1,225 active free users. Subscribers use about 40 features a month (assumed) through paid overage, at about $0.01 each a month. Serving costs nothing to speak of, and the paywall sets how much free traffic the allowance takes.

**Quality sets conversion and churn.** A BA paying for themselves judges each draft against what ChatGPT already gives them. At 60%, four drafts in ten still need fixing, so the visible difference is small. These pairs are assumptions, set from low-price subscription benchmarks (good B2C SaaS churns 3–5% a month, and products under $50 a month retain worse):

| Quality | Conversion of new free users | Monthly churn | Subscribers kept per 1,000 new free users a month | Net a month |
| --- | --- | --- | --- | --- |
| Today (60% rubric) | 2% | 12% | 167 | $717 |
| Target (85% rubric) | 4% | 8% | 500 | $2,151 |
| Autonomous bar (95% rubric) | 6% | 5% | 1,200 | $5,163 |

**Break-even at $5 a month.** The table gives the subscribers each stage needs, and the new free users a month it takes to keep that many.

| Stage | Fixed a month | Subscribers | New free users a month at 60% | At 85% | At 95% |
| --- | --- | --- | --- | --- | --- |
| 1: paid overage on | $5 | 2 | 7 | 3 | 1 |
| 2: lean | $200 | 47 | 279 | 93 | 39 |
| 3: warm GPU | $784 | 183 | 1,094 | 365 | 152 |
| 4: staffed | $3,950 | 919 | 5,509 | 1,837 | 766 |

**Reading.**

- **Quality is the biggest lever.** Moving from 60% to 85% roughly triples subscription revenue for the same traffic. That is a direct case for the T3 work.
- **The subscription needs about as many paying customers as the API does,** 47 against 49 at stage 2. The difference is reach. Individual BAs are a larger group than developers calling a BDD API, and they need no integration work. They also churn faster, and reaching them costs marketing, which isn't modelled.
- **Both offers can run on one backend.** The web app and the API share the checker pipeline, the free host and stages 0 to 2.

**Risks:**

- **Employer data rules.** Many employers forbid pasting requirements into a third-party tool, and a BA paying personally is the user most likely to be doing so. The app should store nothing, say where requests are processed, and offer a team plan the employer can approve.
- **Expensing.** Many BAs will expense $5, which turns this into a small business sale and argues for invoices and a team plan.
- **Churn is a guess.** New subscribers churn far faster in the first three months than at steady state. Measure it in the beta before trusting lifetime value.

**Recommendation:**

1. Launch the web app free at stage 0, with 10 features a month and no ads.
2. Add a $5-a-month plan ($48 a year) once the rubric reaches 85%. Before then, offer it only as an early-supporter plan, so churn isn't measured on a product that isn't ready.
3. In the beta, measure conversion and month-one to month-three churn, and decide from those between the subscription and the API.

## Alternatives to the base case

| Model | When it beats the API | Notes |
| --- | --- | --- |
| Per seat, as a Jira or Azure DevOps add-on | When workflow integration is the product | The market price is about $1 a user a month, so it needs thousands of seats |
| Self-hosted licence for regulated enterprises | When requirements can't leave the network | Here the SLM's cost and privacy profile actually matter. One $20k–$50k a year licence (assumed, unvalidated) covers the staffed case on its own |
| Bundled endpoint in a multi-domain "validated generation" API | When several domains share fixed costs | Spreads the $3,950 a month. This is the reason for the [domain list](domains.md) |

## Proposed target changes (not adopted)

These are proposals for Joel. The baseline targets stay as they are until he decides.

1. **Add a do-it-yourself baseline arm.** Run Haiku 5.5 with the same prompt but *without* the checkers and retries, alongside the Sonnet 5.5 baseline. The checker pipeline's value is the gap between the two.
2. **Make quality relative for monetization.** Paid launch needs rubric ≥ 85% and ≥ the DIY arm + 10 points on held-out cases. An autonomous tier needs ≥ 95%.
3. **Re-anchor the cost target.** "≤ 20% of Sonnet 5.5" is met by Haiku 5.5. Either compare against the cheapest frontier small model, or replace it with cost per *validated* feature at a stated price margin, such as ≤ 10% of price.
4. **Set an end-to-end latency target for a paid API,** for example a p95 of 15 s or less, measured on the production GPU and not on Colab.

## Assumptions that move the answer

| Assumption | Value used | Moves | How to measure | When |
| --- | --- | --- | --- | --- |
| Qwen3 30B-A3B quality on T3 (the free host's model) | Unknown | Whether freemium runs on free hosting | Screen on Workers AI's free allocation, 60 cases | Needs Joel's Cloudflare token |
| Free-to-paid conversion | 3% | Free accounts each stage needs | Beta sign-ups and payments | After a beta |
| Subscription conversion and churn at each quality level | 2% and 12% at 60%, up to 6% and 5% at 95% | Subscription revenue (threefold between 60% and 85%) | Beta of the web app with an early-supporter plan | After a beta |
| Features a BA writes a month | 40 | Serving cost per subscriber (small) | Beta usage | After a beta |
| Share of free features a person sees (ads) | 30% | Ad revenue, from $0 for a pure API up | Count playground and CLI calls against raw API calls in the beta | After a beta |
| Quality of direct prompting (DIY arm) | Unknown | Whether there is anything to charge for | Haiku 5.5 and Sonnet 5.5 through the T3 runner, with and without checkers, 60 cases. About $1 | Needs the API key (open decision in [slm-strategy.md](../slm-strategy.md#open-decisions-for-joel)) |
| Review and authoring minutes | 30 / 7 / 15 | Value per feature and per point | Time testers in the 0.6 user tests | 0.6 step 4 |
| Features per customer a month | 100 | Customers needed | First beta sign-ups | After a beta |
| Price developers accept | $0.05 | Break-even | Five to ten developer interviews, then a priced beta | Joel |
| GPU seconds per request on an L4 | 15 (8B) | SLM serving cost | One Phase 1 run on an L4 with vLLM | Phase 1 |
| Fixed cost | $200 or $3,950 | Break-even | Joel's call on who runs it | Joel |

## Sources

Accessed 2026-11-30. Prices change, so re-check them when refreshing (E.6).

- Claude API prices for Haiku 5.5 and Sonnet 5.5: Anthropic API pricing, from the Claude API reference used by this repo (Sonnet 5.5 as in [slm-strategy.md](../slm-strategy.md#llm-baseline)).
- Modal GPU prices, with L4 at $0.000222/s and T4 at $0.000164/s: [modal.com/pricing](https://modal.com/pricing).
- Cloudflare Workers AI: 10,000 free neurons a day, $0.011 per 1,000 neurons above that, and Qwen3 30B-A3B at $0.051 input and $0.335 output per million tokens: [pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/). The July 2026 move of some models to paid plans: [changelog](https://developers.cloudflare.com/changelog/post/2026-07-28-models-require-workers-paid/).
- Cloud Run free tier, with 2 million requests, 180,000 vCPU-seconds and 360,000 GiB-seconds a month: [Cloud Run pricing](https://cloud.google.com/run/pricing).
- EthicalAds publisher earnings (about $2.50 CPM, 70% share, 50,000 views a month to join): [calculator](https://www.ethicalads.io/publishers/calculator/) and [FAQ](https://www.ethicalads.io/publishers/faq/). Advertiser prices for Q4 2026: [pricing](https://www.ethicalads.io/advertisers/pricing/).
- Carbon Ads publisher terms ($1.50–$2.30 CPM, 10,000 views a month, exclusive; reviewed 2026-10-25): [FAQ](https://carbonads.net/faq). The CLI SDK, in early access: [carbonads.net/cli](https://carbonads.net/cli).
- Developer channel prices, including the $750 a week newsletter: [Dupple, Nov 2026](https://dupple.com/learn/developer-advertising-channels-compared).
- ChatGPT Go at $8 and Plus at $20 a month (US), with ads in Go: [MacRumors, 2026-01-16](https://www.macrumors.com/2026/01/16/chatgpt-go-now-available-worldwide/).
- Card fee of 2.9% + 30¢, and Stripe Billing at 0.7% of billed volume: [Stripe pricing](https://stripe.com/pricing).
- Churn benchmarks: [Lenny's Newsletter](https://www.lennysnewsletter.com/p/monthly-churn-benchmarks) (good B2C SaaS at 3–5% a month), [Recurly, July 2026 data](https://recurly.com/research/churn-rate-benchmarks/) (churn by price band), and [ChartMogul, 2026-09-08](https://chartmogul.com/saas-metrics/customer-churn/) (products under $50 a month retain 20+ points worse).
- Freemium conversion benchmarks: [Lenny's Newsletter](https://www.lennysnewsletter.com/p/what-is-a-good-free-to-paid-conversion).
- Modal Starter plan, $30 a month of free credit: [modal.com/pricing](https://modal.com/pricing).
- Qwen3 8B on OpenRouter: no provider has served it since 2026-11-08, so no hosted token price was used: [openrouter.ai/qwen/qwen3-8b](https://openrouter.ai/qwen/qwen3-8b).
- AI Test Case Generator for Jira, per-user plans (dated 2025-09-26): [pricing overview, unlimited](https://intercom.help/aitestcasegenerator/en/articles/9945327-pricing-overview-for-ai-test-case-generator-for-jira-unlimited). Metered plans: [pricing overview, metered](https://intercom.help/aitestcasegenerator/en/articles/9945351-pricing-overview-for-ai-test-case-generator-for-jira-metered).
- AssertThat BDD for Jira, tiers listed as free and the estimator not loaded: [Atlassian Marketplace](https://marketplace.atlassian.com/apps/1219033/assertthat-bdd-cucumber-ai-test-management-for-jira?tab=pricing).
- GitHub Copilot seat prices and usage-based billing: [GitHub blog, 2026-04-27](https://github.blog/2026-05-01-github-copilot-is-moving-to-usage-based-billing/).
- Atlassian Rovo credits, from a third-party article to be confirmed with Atlassian: [Redress Compliance](https://redresscompliance.com/atlassian-rovo-ai-licensing-cost-negotiation.html).
- Screen 9 measurements: `golden-set/screen-results/determinagent-screen-9.zip` and `determinagent-screen-9-14b.zip` in the project files, and [slm-strategy.md](../slm-strategy.md#screen-9-results-2026-11-30-the-new-checks-in-the-retry-loop).
