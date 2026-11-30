# RuleSpeak and the rules-and-tests bundle: monetization economics (E.5)

This is the second service through the [template](template.md), and the first from the [domain list](domains.md). It covers two offers:

- **RuleSpeak validation (T2) on its own.** Rule statements go in, and a conformance verdict and defects come out. The inputs are in [`config/economics/rulespeak-validation.yaml`](../../config/economics/rulespeak-validation.yaml).
- **The rules-and-tests bundle.** Business intent goes in. T1 drafts the rules, T2 validates them, a person approves them, and T3 derives a Gherkin feature traced to them. This is the rules-first pipeline proposed in PR 38 (Amendment 3), sold as one unit, a *requirement*. The inputs are in [`config/economics/rules-bundle.yaml`](../../config/economics/rules-bundle.yaml).

T1 generation is not sold on its own. A business analyst wants rules they can use, and that means validated rules, so T1 is priced inside the bundle.

Status: first pass, 2026-11-30, written while Joel was away and three inputs are still open: the Cloudflare token, the Claude API key and the user-test timings. Every input is tagged measured, quoted or assumed, and the results will be refreshed when those inputs arrive. The bundle's quality is **not measured**: the chain has never run end to end, and PR 38's experiment R1 is what measures it.

## Verdict

**Sell the bundle to business analysts. Give the RuleSpeak checker away. Charge once R1 and the held-out cases clear the bar.** In the template's terms, that is *free beta, charge at the bar* for the bundle, and *bundle only* for validation alone.

1. **The bundle is worth more, and it needs fewer customers.** A requirement taken from intent to approved rules and a traced feature saves about 35 minutes of a reviewer's time at today's quality, worth about $44. A feature alone saves 17 minutes. That supports a higher price: $9 a month for the BA plan instead of $5, or $0.25 per requirement instead of $0.05 per feature. At these assumed prices, the lean stage breaks even at **26 subscribers**, against 47 for Gherkin alone, and the staffed stage at **about 500**, against about 920.
2. **The market anchor is higher too.** AI requirements tools list at $20 to $30 a user a month (Copilot4DevOps). Requirements-quality and rule-authoring tools (QVscribe, RuleXpress) quote per customer, which marks an enterprise sale. Jira test-generation apps, Gherkin's anchor, list at about $1. Rules sit in a category where buyers already pay.
3. **The free tier can be the deterministic checker, with no model cost and no cap.** The RuleSpeak checker alone scores 57.5% on batch 2 and runs in under a millisecond. Free users get unlimited checker verdicts, and the model's judgement is the paid part. On batch 2 that judgement adds about 15 points (72.5% against 57.5%). Under the review model, that lift is worth about $0.94 a statement.
4. **Validation alone is not a business.** At $0.02 a statement and 300 statements a month per account, it needs about 37 paying accounts for the lean stage and about 720 for the staffed one. That is no better than Gherkin, and the buyers who check rules in volume are the regulated teams who will want a licence, not a card payment.
5. **Quality has a hard gate the averages hide: `undetermined`.** Both models miss all 7 `undetermined` T2 cases on batch 2, so they never say "can't tell". In the bundle, that sends an ambiguous rule into a confident feature. No paid tier should launch until T2 returns `undetermined` on at least some of those cases.
6. **Cost and serving change nothing, but latency does.** The chain costs $0.0007 a requirement on Workers AI and $0.024 on Sonnet 5.5, still a rounding error. A chain takes about a minute, though, so the product is "submit and get notified", not type-ahead.

**Proposed bars to start charging (not adopted, need Joel):**

- **Bundle:** R1 supports the hypothesis, and end to end with a person approving the rules, the rubric is at least 85% on held-out cases and at least the do-it-yourself arm + 10 points.
- **T2 inside the bundle:** task success of at least 85% on held-out cases, and `undetermined` recall above zero, with a target of at least 50% before a paid launch.
- **T1 inside the bundle:** rubric of at least 85%, and an ask on at least 80% of ask cases. Today it is 5 of 8 on batch 2.

## The offers and the unit

| | Validation alone | Rules-and-tests bundle |
| --- | --- | --- |
| In | One or more RuleSpeak statements | A typed business intent (as T1's input) |
| Out | Verdict (`conforms`, `needs_revision`, `undetermined`) and defects | Approved RuleSpeak rules, then a Gherkin feature in which every scenario cites a rule |
| Deterministic part | The RuleSpeak checker: templates, keywords, single sentence, lexicon | The checker, the Gherkin profile, scenario checks, and the rule-to-scenario trace |
| Person in the loop | Reads the findings | Approves the rules before any Gherkin is written |
| Unit billed | A checked statement | A requirement that ends Resolved |

## Cost to serve

| Option | Statement (T2) | Requirement (bundle) |
| --- | --- | --- |
| Claude Haiku 5.5 (API) | $0.00022 | $0.0012 |
| Claude Sonnet 5.5 (API) | $0.0045 | $0.024 |
| Qwen3 30B-A3B, Workers AI (not screened) | $0.00013 | $0.0007 |
| Qwen3 on a serverless L4 (8B; 14B for T1) | $0.00089 | $0.0084 |

- **Tokens per bundle (assumed):** about 6,500 in and 1,100 out, summed from screen 6 (T1 14B: 2,101 in and 360 out; T2 8B: 1,098 in and 104 out) and screen 9 (T3 8B). The rules are passed into T3.
- **Serverless GPU time (assumed):** about 38 s per requirement on an L4.
- **Workers AI is again the cheapest option, and dedicated GPUs never beat it.** Two always-on L4s beat Sonnet above about 49,000 requirements a month.

## Market and alternatives

| Alternative | Price (Nov 2026 listings) | What it gives |
| --- | --- | --- |
| Prompt a frontier model directly | About $0.001 to $0.02 a requirement | Plausible rules and features. No template check, no trace, no `undetermined` |
| AI requirements assistants in the work tracker (Copilot4DevOps) | $20 to $30 a user a month, listed (Capterra, G2) | Requirement drafting and analysis inside Azure DevOps |
| Requirements-quality checkers (QVscribe) | Quote only | Quality scoring of requirement sentences, sold to engineering organisations |
| Business-rules authoring and management (RuleXpress, with RuleSpeak support) | Quote only | Rule authoring, governance and decision logic, sold to enterprises |
| Decision engines (GoRules) | Free for 2 users, then $200 or $600 a month flat | Executable decision models. Downstream of rules, not a substitute |
| By hand | About $62 a requirement (50 minutes at $75 an hour, assumed) | An expert's rules and tests |

**Reading.** Rule authoring and requirements quality are paid categories, priced per seat or by quote. The rules-and-tests bundle sits between a $20–30 assistant and a quote-only enterprise tool. A $9-a-month individual plan is a deliberately low entry. A team plan at the assistants' price, $20 to $30 a user, is the obvious next tier. It is not modelled yet, because team buyers want governance features (receipts, approvals, an audit trail) that are Phase 2 work.

**Not sized:** how many analysts write formal business rules. RuleSpeak itself is a niche notation, so the bundle should be sold as "clear rules and traced tests", with RuleSpeak as the method, not the label.

## Human-review model

All times are assumed and go into the 0.6 timing study alongside E.1's:

- **Bundle:** writing two rules (10 minutes each) and a feature (30) by hand takes 50 minutes. Approving two good rules (2 minutes each) and reviewing a feature traced to them (5) takes 9. Fixing a bad result takes 15 more.
- **Validation:** an expert checks a statement by hand in 6 minutes, accepts a right verdict in 1, and re-checks after a wrong one in 5.

| Quality | Bundle: minutes saved | Bundle: value | Validation: minutes saved | Validation: value |
| --- | --- | --- | --- | --- |
| 60% | 35.0 | $43.75 | 3.0 | $3.75 |
| 72.5% (T2 today) | — | — | 3.6 | $4.53 |
| 85% | 38.8 | $48.44 | 4.2 | $5.31 |
| 95% | 40.2 | $50.31 | 4.8 | $5.94 |

- **The bundle's value comes mostly from the rules being written at all.** Most of the 50 minutes is gone even at 60%. Quality matters through conversion and churn (below), and through risk: a wrong rule that a reviewer approves becomes a wrong test.
- **The free checker already captures much of validation's value.** At 57.5%, the checker alone is worth about $3.60 a statement under these times. The paid model adds the last $0.94.

## Pricing and break-even

**Developer or team API, per unit, lean stage ($200 a month).** The table gives paying accounts needed on Workers AI.

| Offer | Price per unit | Units per account a month | Paying accounts, lean | Paying accounts, staffed |
| --- | --- | --- | --- | --- |
| Validation alone | $0.02 a statement | 300 | 37 | 720 |
| Validation alone | $0.05 a statement | 300 | 15 | 278 |
| Bundle | $0.25 a requirement | 100 | 9 | 166 |
| Bundle | $0.50 a requirement | 100 | 5 | 82 |

**Freemium on free hosting (bundle).** At 20 free requirements an account, Workers AI's free allocation carries about 236 free accounts, or about 4,700 requirements a month. A free account costs $0.014 a month past the allowance, so widening the free tier pays for itself at any conversion above 0.06%. For validation, the free tier is the checker. Model-judged statements are capped at 200 per account, about 130 accounts on the allocation.

**Subscription for business analysts ($9 a month, the planning price):**

| Price a month | Net per subscriber | Lifetime value at 12% / 8% / 5% monthly churn |
| --- | --- | --- |
| $5 | $4.29 | $36 / $54 / $86 |
| $9 | $7.92 | $66 / $99 / $158 |
| $15 | $13.35 | $111 / $167 / $267 |

| Stage | Fixed a month | Subscribers at $9 | New free users a month at 60% | At 85% | At 95% |
| --- | --- | --- | --- | --- | --- |
| 1: paid overage on | $5 | 1 | 4 | 2 | 1 |
| 2: lean | $200 | 26 | 152 | 51 | 22 |
| 3: warm GPU | $784 | 100 | 595 | 199 | 83 |
| 4: staffed | $3,950 | 499 | 2,994 | 998 | 416 |

At the same assumed conversion and churn as E.1, 1,000 new free users a month keep about 167 subscribers at 60% ($1,319 a month), 500 at 85% ($3,958), and 1,200 at 95% ($9,500). The free allocation carries about 940 free users at 5 requirements each.

## How this changes the Gherkin verdict

E.1 found Gherkin alone to be *bundle only*. This analysis names the bundle:

- **Sell "rules and tests" as the paid plan,** and keep Gherkin-only generation as a free or entry feature. A BA who uses only the Gherkin step is on the free tier, or on E.1's $5 plan if Joel wants two price points.
- **The two offers share every stage.** The backend, the free host, the checkers and the subscription billing are the same. Only the plan contents differ.
- **The pipeline's product case doesn't depend on R1.** Traceability (every test cites an approved rule) is worth selling even if R1 finds the rules don't raise T3's own score. In that case, the bundle's quality is T3's quality, and the bar for charging is unchanged.

## Risks

- **Unmeasured quality.** Everything above 60% is a forecast. R1 (PR 38) and the R2 chain run are the measurements, and the do-it-yourself arm (E.4) is still missing.
- **The `undetermined` gap.** It is covered in the verdict. It is a safety issue more than a revenue one, because a confident wrong rule is worse than no rule.
- **Approval friction.** The bundle depends on the BA approving rules. If approving takes longer than the 2 minutes assumed, the value falls and the chain looks slow. The 0.6 user tests should time rule approval.
- **Latency.** About a minute per requirement, so the web app must queue requests and notify, not block.
- **Employer data rules,** as for E.1's subscription. Rules are often more sensitive than test cases, because they state business policy. That raises the case for a self-hosted licence for regulated employers, which is where the open-weight models' privacy advantage pays.
- **Notation.** RuleSpeak is a niche notation. If users balk at it, the product should show plain-English rules and keep RuleSpeak as the hidden discipline.

## Assumptions that move the answer

| Assumption | Value used | Moves | How to measure | When |
| --- | --- | --- | --- | --- |
| Bundle quality end to end, with a person approving the rules | 60% (T3 alone) | Conversion, churn, and the go-or-no-go on charging | PR 38's R1, then R2 | After screen 10 |
| `undetermined` recall in T2 | 0 of 7 | Whether any paid tier is safe | The next T2 prompt round | 0.4 |
| Rule approval and authoring minutes | 2 to approve, 10 to write | Bundle value | The 0.6 user tests | 0.6 step 4 |
| Do-it-yourself quality for rules | Unknown | What the bundle can charge for | E.4 arm with Haiku 5.5 on T1 and T2 | Needs the Claude API key |
| Workers AI model quality on T1 and T2 | Unknown | Freemium on free hosting | Screen Qwen3 30B-A3B on Workers AI | Needs the Cloudflare token |
| Conversion and churn | As in E.1 | Subscribers per 1,000 new free users | Beta | After a beta |
| Requirements per subscriber | 30 a month | Serving cost (small) | Beta | After a beta |

## Sources

Accessed 2026-11-30. Prices are listings, not quotes.

- Model, GPU and free-tier prices, payment fees and churn benchmarks: as in [gherkin.md](gherkin.md#sources).
- Copilot4DevOps at $30 a user a month (Plus), with a free trial: [Capterra, updated 2026-11-27](https://www.capterra.com/p/10020440/Copilot4DevOps/). G2 lists Plus at $20 and Ultimate at $30 a month, billed annually: [G2](https://www.g2.com/products/copilot4devops-plus/pricing).
- QVscribe, priced on contact with the vendor: [Capterra, updated 2026-11-19](https://www.capterra.com/p/227746/QVscribe/).
- GoRules: free for 2 users, Pro at $200 and Business at $600 a month flat: [Capterra, updated 2026-10-21](https://www.capterra.com/p/10026457/GoRules/).
- RuleXpress, with RuleSpeak support and priced on request: [TechYorker](https://techyorker.com/products/rulexpress/).
- T1 and T2 measurements: screen 6 run files (`golden-set/screen-results/determinagent-screen-6.zip`) and [slm-strategy.md](../slm-strategy.md#screen-6-results-2026-11-29-first-batch-2-run). The rules-first design is in [rules-first-pipeline.md](../rules-first-pipeline.md) (Amendment 3).
