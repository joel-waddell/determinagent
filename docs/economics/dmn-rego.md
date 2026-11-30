# DMN decision tables and policy as code (Rego): monetization economics (E.5)

These are domains 4 and 5 on the [domain list](domains.md), analysed together as its proposed order asked. Both are generation tasks where an engine, not a person, decides most of pass or fail:

- **DMN decision tables.** A rule set goes in (RuleSpeak statements, as T1 writes them). A DMN decision table comes out that parses, executes in a DMN engine, and passes tests derived from the rules. The inputs are in [`config/economics/dmn.yaml`](../../config/economics/dmn.yaml).
- **Rego policies.** A typed control and its data shapes go in. An Open Policy Agent (OPA) policy and its unit tests come out, and pass `opa check`, the Regal linter and hidden tests. The inputs are in [`config/economics/rego.yaml`](../../config/economics/rego.yaml).

Status: first pass, 2026-11-30, written while Joel was away. **Nothing about quality is measured.** Neither domain has a profile, an engine check or a golden set. T3's 60% rubric pass stands in for quality. Every input is tagged measured, quoted or assumed.

## Verdict

**DMN: bundle only, as the next step of the rules-and-tests plan. Rego: keep it off the build list as a product of its own.** Revisit Rego only as part of a compliance licence for regulated buyers.

1. **DMN adds the most to a plan that already exists.** A business analyst who has approved rules in the [rules-and-tests plan](rulespeak.md) can get an executable decision table from the same rules. The engine catches hit-policy, overlap and gap errors that direct prompting leaves in. That makes it a stronger plan for decision-governance teams, which is where a $20 to $30 team tier would come from, rather than a new product.
2. **Neither carries fixed cost alone at a per-unit price.** At $0.25 a unit, the lean stage needs **17 DMN teams** (50 tables a month each) or **22 Rego teams** (40 policies each). The staffed stage needs **about 335 and 420**. Per-unit billing also undersells the value. A right DMN table saves about 19 minutes (about $24), and a right Rego policy about 27 minutes (about $45), on assumed times.
3. **The engines are free, and the paid tools are enterprise suites.** Camunda's self-managed edition is free to build with, and production needs an Enterprise licence bought through sales. Trisotech is priced on contact. GoRules (not DMN, but the same job) is free for 2 users, then $200 or $600 a month flat. None of these lists a feature that generates DMN from rules. Camunda names a Copilot only in its Enterprise plan.
4. **Rego's commercial market is shrinking, and its buyers already have a coding assistant.** OPA, its control plane and Regal are free and open source. OPA's creators and many Styra staff joined Apple in August 2025, and one review found no current Styra price list. Permit.io has a free tier and quote-only Enterprise. The people who write Rego are platform engineers, who can already have a coding assistant write a policy and run `opa test`. The lift over do-it-yourself is lower than the domain list assumed.
5. **Cost to serve is negligible for both.** On Workers AI a table costs $0.0007 and a policy $0.0004. On Sonnet 5.5 they cost $0.021 and $0.013. Workers AI's free allocation carries about 500 free DMN accounts or about 830 free Rego accounts at 10 units each.

**Proposed bars (not adopted, need Joel):**

- **DMN, inside the plan:** 100% of tables parse and execute after retry, at least 85% pass the rule-derived tests and an expert's review on held-out cases, and at least the do-it-yourself arm + 10 points.
- **Rego, if it is ever built:** at least 85% of policies pass hidden tests and at least the do-it-yourself arm + 10 points, with a sandbox violation rate of 0, as in the domain list.

## The services and the units

| | DMN decision tables | Rego policies |
| --- | --- | --- |
| In | A rule set of about 3 to 8 statements, with the input and output data types | A typed control (what is allowed, for whom, on what), with sample input documents |
| Out | DMN XML: one decision table with a hit policy, input and output columns, and rules | A Rego module and its `_test.rego` file |
| Deterministic part | DMN schema; the engine executes the table; hit-policy, overlap and gap checks; tests derived from the rules | `opa check`, Regal, and the hidden tests, run in a sandbox as for J2 |
| Person in the loop | The analyst reviews the table before it is deployed | The engineer reviews the policy before it is merged |
| Unit billed | An executable table | A tested policy |

## Cost to serve

| Option | DMN table | Rego policy |
| --- | --- | --- |
| Claude Haiku 5.5 (API) | $0.0010 | $0.00065 |
| Claude Sonnet 5.5 (API) | $0.021 | $0.013 |
| Qwen3 30B-A3B, Workers AI (not screened) | $0.00066 | $0.00040 |
| Qwen3 8B on a serverless L4 | $0.0089 | $0.0056 |

- **Tokens per request (assumed):** DMN about 3,000 in and 1,500 out with 1.3 attempts, because DMN XML is verbose and the engine's tests fail more often than a pattern check. Rego about 2,500 in and 800 out with 1.4 attempts, as for J2.
- **Workers AI is the cheapest, and dedicated GPUs never beat it or Haiku.** Two always-on L4s beat Sonnet above about 56,000 tables or 90,000 policies a month.

## Market and alternatives

| Alternative | Price (Nov 2026 listings) | What it gives |
| --- | --- | --- |
| Prompt a frontier model directly | About $0.001 to $0.02 a unit | Plausible DMN or Rego. No engine run, unless the user runs it |
| Coding assistants in the IDE | Already paid for by most engineering teams (not re-priced here) | Rego written and tested in the editor. The main alternative for Rego |
| Camunda (DMN engine and modeller) | Self-managed development free. Production needs an Enterprise licence, quote only. SaaS by trial and sales | Decision tables inside process automation. Copilot named in Enterprise |
| Trisotech Digital Enterprise Suite | Quote only, free trial | DMN modelling for business analysts, on premises or SaaS |
| GoRules | Free for 2 users, then $200 or $600 a month flat | Decision tables in its own format (not DMN), with an engine |
| Open Policy Agent, OPA control plane, Regal | Free, open source | The Rego engine, management and linter |
| Styra DAS | No current price list found. OPA's creators joined Apple in August 2025 | Was the commercial OPA management layer |
| Permit.io | Free Community tier (1,000 monthly active users). Enterprise quote only | Authorization as a service, with a policy editor |
| By hand | About $38 a DMN table (30 minutes at $75 an hour) and $75 a Rego policy (45 minutes at $100), assumed | The usual practice |

**Reading.** In both domains, the engine is free and the money is in enterprise platforms sold by quote. Nobody lists a generator. For DMN that leaves room for a step that turns approved rules into a table, sold to the same analysts as the rules plan. For Rego, the space between a free engine and a coding assistant the engineer already has is thin.

**Not sized:** how many teams model decisions in DMN, as opposed to code or a vendor's own format, and how many write Rego by hand each month.

## Human-review model

All times are assumed. DMN: 30 minutes to build a table by hand in a modeller, 5 to review a right one, 15 more to fix a wrong one, at $75 an hour. Rego: 45 minutes to write a policy and its tests, 10 to review, 20 more to fix, at $100 an hour.

| Quality | DMN: minutes saved | DMN: value | Rego: minutes saved | Rego: value |
| --- | --- | --- | --- | --- |
| 60% (proxy) | 19.0 | $23.75 | 27.0 | $45.00 |
| 85% | 22.8 | $28.44 | 32.0 | $53.33 |
| 95% | 24.2 | $30.31 | 34.0 | $56.67 |

One point is worth about $0.19 a table and $0.33 a policy. The value is high at any quality, because writing by hand is slow. What it can't show is the share of that value a buyer will pay to a new vendor when a free engine and a coding assistant are already in place. That share is what the do-it-yourself arm and a beta would measure.

## Pricing and break-even

Per-unit API, served on Workers AI. Paying teams in brackets.

| Price per unit | DMN, lean ($200) | DMN, staffed ($3,950) | Rego, lean ($200) | Rego, staffed ($3,950) |
| --- | --- | --- | --- | --- |
| $0.10 | 45 | 874 | 57 | 1,108 |
| $0.25 (planning) | 17 | 335 | 22 | 421 |
| $0.50 | 9 | 165 | 11 | 207 |
| $1.00 | 5 | 82 | 6 | 103 |

The usage per team (50 tables or 40 policies a month) moves break-even most, then the price. At 50 tables a month, a team pays $12.50 at the planning price. That is too little to sell on its own, which is why DMN goes into the plan.

**DMN inside the rules-and-tests plan.** The plan breaks even on subscribers, not tables, and a table adds about 3,000 to 4,500 tokens to a requirement's chain. That is under $0.001 on Workers AI, so adding DMN doesn't change the plan's break-even. It can support the team tier at the assistants' price of $20 to $30 a user ([rulespeak.md](rulespeak.md#market-and-alternatives)).

## Freemium and scaling stages

Both share the stages of the other services. On Workers AI's free allocation, 10 free units an account carries about 504 DMN accounts or 835 Rego accounts. A free account past the allowance costs under a cent a month, so widening the free tier pays for itself at almost any conversion. The deterministic checks (schema, engine run, `opa check`, Regal) are free to run and need no cap.

For DMN, the stages are the rules plan's stages: no new fixed cost. For Rego, the lean stage would need 22 paying teams and about 710 free accounts at 3% conversion.

## Alternatives to the base case

| Model | When it wins | Notes |
| --- | --- | --- |
| DMN inside the rules-and-tests plan (recommended) | When the same analysts write rules and decisions | No new fixed cost; adds a reason for a team tier |
| DMN as a modeller plug-in (Camunda Modeler, Trisotech) | If a marketplace lets a third party sell into those users | Not researched; both platforms sell by quote |
| Rego in a compliance licence, with requirements quality and control-to-evidence mapping | For regulated buyers who need controls, requirements and evidence linked, self-hosted | Domain 6 on the list. A later analysis |
| Rego as a free open-source tool | To build reputation with platform engineers | Costs a little upkeep and brings no revenue |

## Proposed changes (not adopted)

These are proposals for Joel. The baseline targets stay as they are until he decides.

1. **Add DMN to the rules-first pipeline as an optional last step,** after the rules are approved, once T1 and T2 clear their bars. Estimated 6 to 10 sessions: a DMN profile, an engine check, a golden set of about 40 rule sets with expected tables, and a screen.
2. **Don't build Rego now.** Rescore it on the domain list at 3.30, which is bundle only: willingness to pay 4 to 3 (free engine, shrinking commercial market) and lift 3 to 2 (coding assistants already run `opa test`). This is a change to the list, not to a program target.
3. **Add competition to the feasibility score,** as the [requirements quality analysis](requirements-quality.md#proposed-target-changes-not-adopted) also proposed. A free engine plus an assistant the buyer already has is what pulled Rego down.

## Assumptions that move the answer

| Assumption | Value used | Moves | How to measure | When |
| --- | --- | --- | --- | --- |
| Quality | 60% (T3 proxy) | Value, and whether either beats do-it-yourself | A screen on a labelled golden set | After a build |
| Do-it-yourself quality, with the engine run by the user | Unknown | The whole case, especially for Rego | E.4's arm, given the same engine | With E.4 |
| Units per team a month | 50 tables, 40 policies | Break-even | Beta, or the rules plan's usage | After a beta |
| Build and review minutes | 30/5/15 (DMN), 45/10/20 (Rego) | Value per unit | Time an analyst and an engineer on 10 units each | During labelling |
| Share of analysts who use DMN | Unknown | Whether DMN raises the plan's conversion | Ask in the rules plan's beta | After a beta |

## Sources

Accessed 2026-11-30. Prices are listings, not quotes.

- Model, GPU and free-tier prices, and payment fees: as in [gherkin.md](gherkin.md#sources).
- Camunda: self-managed development free, production needs an Enterprise licence, SaaS by trial and sales: [Camunda pricing](https://camunda.com/pricing/). Free SaaS tier with 5 seats and Copilot in Enterprise, per an analyst's summary dated 2026-07-02: [Automation Atlas](https://automationatlas.io/answers/camunda-pricing-explained-2026/).
- Trisotech, priced on contact, with a free trial: [TrustRadius](https://www.trustradius.com/products/trisotech-digital-enterprise-suite/pricing).
- GoRules: as in [rulespeak.md](rulespeak.md#sources).
- Permit.io: free Community tier and Enterprise on contact: [Permit.io pricing](https://permit.io/pricing).
- OPA, the OPA control plane and Regal, free and open source; OPA's creators and many Styra staff joined Apple in August 2025; no current Styra price list found: [Start With Identity](https://startwithidentity.com/vendors/authorization/styra-opa/) (a community review, last reviewed 2026-10-16). Styra DAS listed as custom enterprise pricing: [Gappsy](https://gappsy.com/tools/open-policy-agent/) (may be out of date).
