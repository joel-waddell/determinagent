# Domains to put through the economics template (E.3)

A ranked list of domains for the [economics template](template.md), each with the first performance targets that make it sellable. The scores use the template's [monetization feasibility score](template.md#monetization-feasibility-score). They are Claude's first judgement, dated 2026-11-30, for Joel to review. Nothing here changes the program's targets.

## Ranking

Criteria are scored 1 to 5: willingness to pay (WTP, 25%), lift over do-it-yourself (25%), deterministic checkability (20%), private or self-hosted demand (15%) and reuse of DeterminAgent assets (15%).

| Rank | Domain | WTP | Lift | Check | Private | Reuse | Score | Next step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Requirements quality checking (EARS patterns and INCOSE rules) for systems engineering | 5 | 4 | 4 | 5 | 4 | **4.40** | Full analysis, [analysed](requirements-quality.md) |
| 2 | RuleSpeak validation (T2) | 4 | 4 | 5 | 4 | 5 | **4.35** | Full analysis, first |
| 3 | RuleSpeak generation (T1) | 4 | 3 | 4 | 4 | 5 | **3.90** | Full analysis, with T2 |
| 4 | DMN decision tables from business rules | 3 | 4 | 5 | 3 | 4 | **3.80** | Bundle with the rules plan, [analysed](dmn-rego.md) |
| 5 | Policy as code (OPA Rego) from typed controls | 4 | 3 | 5 | 4 | 3 | **3.80** | [Analysed](dmn-rego.md): rescore to 3.30 (bundle only) proposed |
| 6 | Control-to-evidence mapping (SOC 2, ISO 27001, ISO 42001) | 5 | 3 | 2 | 4 | 3 | 3.45 | Bundle with 1 or 5 |
| 7 | Gherkin requirements (T3) | 2 | 2 | 4 | 3 | 5 | 3.00 | Bundle only, [analysed](gherkin.md) |
| 8 | Text to SQL against a typed schema | 3 | 2 | 4 | 4 | 2 | 2.95 | Bundle only |
| 9 | Data contracts (JSON Schema) from typed fields | 2 | 2 | 5 | 3 | 3 | 2.90 | Bundle only |
| 10 | JavaScript generation (J2) | 2 | 1 | 5 | 2 | 5 | 2.80 | Bundle only |
| 11 | OpenAPI specs from typed endpoints | 2 | 2 | 5 | 2 | 3 | 2.75 | Bundle only |
| — | Clinical coding (ICD-10) | 5 | 2 | 2 | 5 | 1 | 3.05 | **Excluded:** liability and medical-device rules outweigh the score |

Gherkin's 3.0 agrees with its full analysis (bundle only). That is one check that the score and the template point the same way.

## Why the top five rank where they do

1. **Requirements quality (EARS and INCOSE).** Aerospace, automotive, rail and medical-device teams pay for requirements tools, and their requirements often can't leave the network. The work has the same shape as RuleSpeak validation: a sentence-pattern checker (EARS has five templates) plus a model that settles the judgement calls (ambiguity, singularity, verifiability). It reuses the T2 checker, prompt and golden-set method. A new domain profile and golden set are needed.
2. **RuleSpeak validation.** This is the closest to sellable today. Qwen3 8B met all three T2 targets on the pilot (90% success, 100% precision, 88% recall, screen 2), and the checker alone scores 75%, so the model's lift is measured. Buyers are business-rules and decision-governance teams in banks, insurers and government. It needs held-out confirmation and a do-it-yourself arm.
3. **RuleSpeak generation.** Same buyers as T2, sold together. Lift is lower, because a frontier model writes plausible rules. The value is in the template match and in asking when a decision is missing.
4. **DMN decision tables.** A DMN engine executes the table, so a hit-policy or completeness error is caught deterministically. That catches errors direct prompting leaves in. It extends RuleSpeak: a rule set in, a decision table out.
5. **Policy as code (Rego).** `opa test` and the policy's own tests decide pass or fail, much as J2's sandbox does. Security and platform teams pay, and policies are often private. Lift is moderate, because frontier models write passable Rego.

## First performance targets

These come from the template defaults: draft tier ≥ max(85%, do-it-yourself + 10 points), autonomous tier ≥ 95% only where checkability is 4 or more, cost ≤ 10% of the planning price, and p95 ≤ 15 s. The do-it-yourself figure has to be measured per domain. Planning prices are hypotheses for each domain's own analysis.

| Domain | Draft-tier target | Autonomous tier | Planning price (hypothesis) | Where it stands |
| --- | --- | --- | --- | --- |
| Requirements quality | Success ≥ 85% and ≥ DIY + 10; defect precision ≥ 90%, recall ≥ 85% | Not offered at first: a missed defect is costly | A team licence at $6,000–$24,000 a year; $0.05 a requirement for the hosted trial ([analysed](requirements-quality.md)) | Not built: no profile, checker or golden set. Analysis uses T2 as the proxy |
| RuleSpeak validation | Same as the program's T2 targets, plus ≥ DIY + 10, and `undetermined` recall ≥ 50% | ≥ 95% success with precision ≥ 95% | Free as the checker; model judgement inside the rules-and-tests plan ([analysed](rulespeak.md)) | 90% / 100% / 88% on 20 pilot cases (screen 2, Joel's labels); 72.5% on 40 batch 2 cases with 0 of 7 `undetermined` (screen 6, draft labels) |
| RuleSpeak generation | ≥ 85% and ≥ DIY + 10 on the rubric; asks on ≥ 80% of ask cases | Not offered: rules need an owner's sign-off | Inside the rules-and-tests plan, $9 a month ([analysed](rulespeak.md)) | 70% on the rubric (screen 5, 14B, Joel's labels); 75% proposed on batch 2, asking on 5 of 8 ask cases (screen 6) |
| DMN decision tables | ≥ 85% and ≥ DIY + 10; 100% of tables execute | ≥ 95% where the engine's tests decide | Inside the rules-and-tests plan ([analysed](dmn-rego.md)) | Not built. Analysis uses T3 as the proxy |
| Policy as code (Rego) | ≥ 85% of policies pass hidden tests and ≥ DIY + 10 | ≥ 95% of hidden tests, with a sandbox violation rate of 0 | $0.10–$0.50 a policy | Not started; reuses the J2 sandbox approach |

## What the ranking says about the program

- **The best-scoring domains sit near RuleSpeak.** They are validation-shaped (a checker plus model judgement) and sold to regulated buyers who often need to self-host. That fits the program's design principles (determinism and receipts) better than generation for developers does.
- **The base case for these should be checked again.** For Gherkin, Joel chose a developer API. For domains 1, 2 and 4, a self-hosted licence or a bundled governance API may be the better base case. Each domain's analysis should ask that.
- **Bundle-only domains still matter.** They share stages 2 to 4 of the freemium plan, which no single domain can carry alone.

## Proposed order

1. ~~**RuleSpeak validation and generation**, as one analysis~~ Done as the rules-and-tests bundle in [rulespeak.md](rulespeak.md) (first pass, 2026-11-30): sell the bundle to BAs at $9 a month and give the checker away, once R1 and the held-out cases clear the bar.
2. ~~**Requirements quality (EARS)**~~ Done in [requirements-quality.md](requirements-quality.md) (first pass, 2026-11-30): worth building as a self-hosted team licence, with a free EARS checker first. Building the domain is 10 to 16 sessions and needs its own amendment, which is Joel's call. The analysis also found that the score doesn't count competition: Jama, IBM and QVscribe already sell this check, by quote.
3. ~~**DMN and Rego** together~~ Done in [dmn-rego.md](dmn-rego.md) (first pass, 2026-11-30): add DMN to the rules-and-tests plan as an optional last step (6 to 10 sessions to build), and don't build Rego as a product of its own. Its engine is free and its buyers already have coding assistants.
