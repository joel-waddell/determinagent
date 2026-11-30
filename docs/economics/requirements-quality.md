# Requirements quality checking (EARS and INCOSE): monetization economics (E.5)

This is the third service through the [template](template.md), and the top-ranked domain on the [domain list](domains.md) (score 4.40). Requirements go in, one sentence each. Each comes back with its EARS pattern (or none), findings against a set of INCOSE-style writing rules, and a verdict. The inputs are in [`config/economics/requirements-quality.yaml`](../../config/economics/requirements-quality.yaml).

Status: first pass, 2026-11-30, written while Joel was away. **Nothing about quality is measured.** DeterminAgent has no EARS profile, checker or golden set yet, so this analysis decides whether to build them, not whether to charge. T2 RuleSpeak validation, which has the same shape, stands in for quality. Every input is tagged measured, quoted or assumed.

## Verdict

**Worth building, and sold as a self-hosted team licence, with a free EARS checker as the way in. In the template's terms: free beta, charge at the bar, once the domain exists.** It is the strongest business case of the three analysed so far, and the most expensive to start.

1. **The buyers already pay for this, but only inside enterprise suites.** Jama Connect Advisor scores requirements "against INCOSE and EARS standards", IBM's requirements tool scores them "against industry standards", and QVscribe sells the same check on its own. All three are quote only. Requirements tools that list prices (ReqView, €440 to €600 a user a year) don't check quality at all. There is no low, listed price for this check. That gap is the opening.
2. **Self-hosted is the base case, not an option.** Aerospace, defence, automotive and medical-device requirements are often export-controlled or contractually confidential. A hosted API or an individual on a card is the wrong shape for those buyers. An 8B open-weight model that runs on one GPU inside their network is the shape, and it is the program's design. Serving then costs DeterminAgent nothing.
3. **A few licences cover the staffed case.** With $4,450 a month of fixed cost (the staffed case plus $500 for signed offline builds and security questionnaires), break-even is **9 team licences at $6,000 a year, 5 at $12,000, or 3 at $24,000**. Gherkin needs about 920 paying developers for the same stage, and the rules-and-tests plan about 500 subscribers.
4. **The value to a team is large next to that price.** At 1,000 requirements a month and the T2 proxy quality (72.5%), the check saves a systems engineer about 2.3 minutes a requirement, worth about **$47,000 a year** at $100 an hour (assumed). A $12,000 licence is about a quarter of that.
5. **Cost to serve is again negligible.** On Workers AI a checked requirement costs $0.0002, and on Sonnet 5.5 $0.007. For the hosted trial, Workers AI's free allocation carries about 170 free accounts at 100 model-checked requirements each.
6. **The catch is the start-up cost and the sales cycle.** It needs a new domain profile, an EARS checker, a rule set, a golden set labelled by a systems engineer, and a screen: about 10 to 16 sessions (estimate below), plus expert labelling time. Regulated buyers take months to buy, and a lean, unstaffed stage can't run enterprise sales. The first customers should be paid pilots.

**Proposed bars to start charging (not adopted, need Joel):**

- **Draft tier (licence):** task success of at least 85% and at least the do-it-yourself arm + 10 points, on held-out cases labelled by a systems engineer. Defect precision of at least 90% and recall of at least 85%, as in the [domain list](domains.md#first-performance-targets).
- **No autonomous tier** at first. A missed defect in a safety requirement is costly, so every finding is reviewed.
- **The EARS pattern check is deterministic and ships free** once its own tests pass. It needs no quality bar beyond them.

## The service and the unit

| | |
| --- | --- |
| In | One or more requirement sentences, with an optional glossary. Plain text, CSV or ReqIF from the buyer's requirements tool |
| Out | Per requirement: the EARS pattern matched (ubiquitous, event-driven, state-driven, unwanted behaviour, optional feature, or complex) or none; findings against each writing rule, with the span; a verdict (`conforms`, `needs_revision`, `undetermined`) |
| Deterministic part | The EARS pattern parser, and the mechanical rules: vague terms, escape clauses, combinators ("and/or"), passive voice without an agent, missing units, undefined glossary terms |
| Model part | The judgement calls: is it singular, verifiable, unambiguous, necessary, feasible at the stated level |
| Unit billed | A checked requirement (hosted trial and small teams); a team or site licence (base case) |

The writing rules would be DeterminAgent's own, written to cover the same ground as the INCOSE *Guide to Writing Requirements*. The guide is copyrighted, so its rule text can't be shipped. EARS is a published notation and can be used freely.

## Cost to serve

| Option | Per checked requirement |
| --- | --- |
| Claude Haiku 5.5 (API) | $0.00035 |
| Claude Sonnet 5.5 (API) | $0.0070 |
| Qwen3 30B-A3B, Workers AI (not screened) | $0.00019 |
| Qwen3 8B on a serverless L4 | $0.0013 |
| Customer's own GPU (licence) | $0 to DeterminAgent |

- **Tokens per request (assumed):** about 2,500 in and 200 out, with 1.05 attempts. That is T2's measured shape with a longer prompt for the five EARS templates and the rule set.
- **Workers AI stays the cheapest hosted option.** Two always-on L4s beat Sonnet above about 167,000 requirements a month, and never beat Workers AI.
- **The program's cost target separates the SLM from Sonnet but not from Haiku,** as for the other services. For the licence it doesn't matter: the buyer's hardware runs it.

## Market and alternatives

| Alternative | Price (Nov 2026 listings) | What it gives |
| --- | --- | --- |
| Prompt a frontier model directly | About $0.0004 to $0.007 a requirement | Plausible comments. No pattern check, no stable rule set, and the text leaves the network |
| Jama Connect Advisor | Quote only, an add-on licensed separately from Jama Connect's seats | NLP scoring against INCOSE rules and EARS, inside Jama |
| IBM Engineering Requirements Management (DOORS Next) | Quote only | Quality scores against industry standards, inside DOORS Next |
| QVscribe | Quote only, free trial | Requirement quality analysis in Word, Excel and requirements tools |
| ReqView | €440 (Pro) to €600 (Team) a user a year, listed | Requirements management and traceability, with no quality checking |
| AI requirements assistants (Copilot4DevOps) | $20 to $30 a user a month, listed | Drafting and analysis inside Azure DevOps, not EARS or INCOSE specific |
| By hand | About $8 a requirement (5 minutes at $100 an hour, assumed) | A systems engineer's review, the usual practice before a design review |

**Reading.** The check is a paid feature, but the incumbents sell it only to customers of their own suites, by quote. A team on ReqView, Polarion, Codebeamer, a spreadsheet or Word has no listed way to buy it. A self-hosted checker that reads ReqIF or CSV and works beside any tool fills that gap. The price anchor is a requirements-tool seat: about €500 a user a year. A team licence at $6,000 to $12,000 a year is about 10 to 20 seats' worth.

**Not sized:** how many teams write requirements in EARS or to INCOSE rules, and how many of those are outside Jama and DOORS. The incumbents' actual Advisor and RQA prices are also unknown. A few calls posing as a buyer, or asking pilot customers what they pay, would settle both.

## Human-review model

All times are assumed and go into the 0.6 timing study. A systems engineer reviews a requirement against EARS and the rules by hand in 5 minutes. With right findings, accepting them takes 1 minute. With wrong ones, re-reviewing takes 6 more.

| Quality | Minutes saved per requirement | Value per requirement | Value a year at 1,000 a month |
| --- | --- | --- | --- |
| 60% | 1.6 | $2.67 | $32,000 |
| 72.5% (T2 proxy) | 2.3 | $3.92 | $47,000 |
| 85% | 3.1 | $5.17 | $62,000 |
| 95% | 3.7 | $6.17 | $74,000 |

One point of task success is worth $0.10 a requirement, or $1,200 a year to a team at 1,000 a month. Below about 33%, the check costs more time than it saves.

## Pricing and break-even

**Base case: self-hosted licence.** Paid by invoice, so no card fee. Fixed cost is $4,450 a month ($53,400 a year): the staffed case plus $500 for releases and security reviews (assumed).

| Licence | Price a year | Licences to break even | Share of a team's value at 72.5% |
| --- | --- | --- | --- |
| Team (up to 10 users) | $6,000 | 9 | 13% |
| Team (up to 25 users) | $12,000 | 5 | 26% |
| Site | $24,000 | 3 | 51% |

A paid pilot at $2,000 to $5,000 for three months is the natural first sale. It also produces the held-out cases and the do-it-yourself comparison the bar needs.

**Hosted per-unit API (trial and small teams).** At 1,000 requirements an account a month:

| Price per requirement | Paying accounts, lean ($200) | Paying accounts, staffed ($3,950) |
| --- | --- | --- |
| $0.02 | 11 | 209 |
| $0.05 (planning) | 5 | 83 |
| $0.10 | 3 | 41 |
| $0.20 | 2 | 21 |

**What moves break-even most:** the licence price, then requirements per team (which sets the value, not the cost), then the fixed cost of supporting self-hosted installs.

## Freemium and scaling stages

The free tier is the EARS checker: deterministic, unlimited, and runnable offline (a command-line tool, and later a plugin for the buyer's requirements tool). It has no model cost. The hosted trial adds 100 model-checked requirements an account a month.

- Workers AI's free allocation carries about **17,000 model-checked requirements a month, or 170 trial accounts** at the cap. Past it, a trial account costs $0.02 a month, so widening the trial pays for itself at any conversion above 0.04%.
- The trial must say plainly that requirements leave the user's network. Regulated users should be steered to the free checker and a pilot, not to the hosted trial.

| Stage | Fixed a month | Enter when |
| --- | --- | --- |
| 0: free checker and hosted trial | $0 | Launch, after the EARS checker's tests pass |
| 1: first paid pilot | $5 | A team signs a paid pilot. Turn on Workers Paid for the trial |
| 2: lean | $200 | Two pilots paid, and paid margin covers $200 a month for two months running |
| 3: licence | $4,450 | Signed commitments cover a year of the licence stage's fixed cost |

The staffed stage comes earlier here than for Gherkin, because enterprise buyers expect support, signed builds and answers to security questionnaires. That is why the trigger for stage 3 is signed commitments, not monthly margin.

## Alternatives to the base case

| Model | When it beats the licence | Notes |
| --- | --- | --- |
| Hosted per-unit API | For startups and teams without confidentiality rules | Few systems-engineering teams fit. Keep it as the trial |
| Per seat, as an add-on to a requirements tool | When one tool's marketplace has many teams without a quality checker | Competes head on with Jama Advisor and IBM inside their own tools. Polarion or Codebeamer marketplaces are the candidates |
| Bundled with RuleSpeak validation as a "requirements and rules governance" licence | When the same buyer writes both, as in banks and insurers | The checker, prompt and golden-set method are shared. The licence fixed cost is shared too |
| Individual subscription | Not recommended | Systems engineers can't usually paste controlled requirements into a personal tool |

## What it takes to build

The domain list said this would need its own amendment. A first estimate, for Joel to decide on:

| Step | Sessions | Notes |
| --- | --- | --- |
| EARS profile and deterministic checker (Python and JavaScript) | 2–3 | Five templates plus the complex form; the mechanical rules |
| Writing-rule set in DeterminAgent's own words | 1–2 | Mapped to the INCOSE guide's topics, not its text |
| Golden set: design and 60 drafted cases | 2–3 | Labelled by a systems engineer, which is expert time, not counted |
| Task contract, prompt and screen | 2–3 | Reuses T2's runner and scoring |
| Do-it-yourself arm and held-out cases | 1–2 | With E.4 |
| ReqIF and CSV intake | 1–2 | Needed for the licence, not for the screen |
| **Total** | **10–16** | |

The cheapest test of demand comes first: ship the free EARS checker (2 to 3 sessions) and see whether systems engineers use it, before building the model part.

## Proposed target changes (not adopted)

These are proposals for Joel. The baseline targets stay as they are until he decides.

1. **Add requirements quality as a candidate domain (a new amendment),** starting with the free EARS checker, then the golden set and a screen.
2. **Add a "defect recall" metric for validation-shaped tasks,** since a missed defect is the costly error. T2 would use it too, alongside `undetermined` recall.
3. **Add competition to the feasibility score.** This domain scored top without counting the incumbents' bundled checkers. A criterion for "a listed, low-price alternative exists" would have flagged it. It doesn't change the ranking here, because the incumbents sell only by quote.

## Assumptions that move the answer

| Assumption | Value used | Moves | How to measure | When |
| --- | --- | --- | --- | --- |
| Model quality on requirements | 72.5% (T2 proxy) | Value, and whether it beats do-it-yourself | Screen on a labelled golden set | After the build |
| Review minutes | 5 by hand, 1 to accept, 6 to fix | Value per requirement, and so the licence price | Time a systems engineer on 20 requirements | During labelling |
| Requirements per team | 1,000 a month | Value per licence | Ask pilot customers | First pilot |
| Licence price buyers accept | $6,000 to $24,000 a year | Licences to break even | Pilot conversations; incumbents' Advisor and RQA prices | First pilot |
| Fixed cost of self-hosted support | $500 a month on top of staffed | Break-even licences | Track for the first two installs | Stage 3 |
| Share of teams outside Jama and DOORS | Unknown | Market size | Pilot conversations, tool surveys | Before stage 3 |

## Sources

Accessed 2026-11-30. Prices are listings, not quotes.

- Model, GPU and free-tier prices, and payment fees: as in [gherkin.md](gherkin.md#sources).
- Jama Connect Advisor "evaluates and scores requirements against INCOSE and EARS standards", sold with a trial, demo or contact: [Jama Software](https://www.jamasoftware.com/platform/jama-connect/jama-connect-advisor/). Jama Connect is private offer only, with four seat types: [AWS Marketplace](https://aws.amazon.com/marketplace/pp/prodview-osvck3o74t6k6). Advisor is licensed separately and Jama pricing is quote only: [aqua cloud review](https://aqua-cloud.io/jama-connect-review-features-pricing/) (a competitor's blog).
- IBM Engineering Requirements Management quality scoring "against industry standards", sold by demo: [IBM](https://www.ibm.com/products/requirements-management).
- QVscribe, priced on contact with the vendor, with a free trial: [Capterra](https://www.capterra.com/p/227746/QVscribe/), [G2](https://www.g2.com/products/qvscribe/pricing).
- ReqView Pro at €440 and Team at €600 a user a year: [Capterra](https://www.capterra.com/p/145388/ReqView/pricing/).
- Requirements tools priced on request (Valispace, DOORS Next, Codebeamer, Polarion, Visure, Modern Requirements): [The Next Web](https://thenextweb.com/news/best-ai-requirements-management-software-2026) (a sponsored listing).
- Copilot4DevOps: as in [rulespeak.md](rulespeak.md#sources).
- T2 measurements used as the proxy: screen 6, in [slm-strategy.md](../slm-strategy.md#screen-6-results-2026-11-29-first-batch-2-run).
