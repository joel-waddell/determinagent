# Service economics (Workstream E, Amendment 2)

Can each DeterminAgent service be charged for, at what price and quality, and when is it worth scaling up? See the workstream in [program-of-work.md](../program-of-work.md#workstream-e-service-economics-amendment-2).

| Doc | What it is |
| --- | --- |
| [gherkin.md](gherkin.md) | E.1: the Gherkin service, with a freemium developer API as the base case |
| [template.md](template.md) | E.2: the reusable method, inputs and feasibility score |
| [rulespeak.md](rulespeak.md) | E.5: RuleSpeak validation alone, and the rules-and-tests bundle (the rules-first pipeline sold as one plan) |
| [requirements-quality.md](requirements-quality.md) | E.5: requirements quality checking (EARS and INCOSE-style rules), with a self-hosted licence as the base case |
| [dmn-rego.md](dmn-rego.md) | E.5: DMN decision tables (inside the rules-and-tests plan) and Rego policies (not built on their own) |
| [domains.md](domains.md) | E.3: domains ranked for the same process, with first performance targets |

The numbers come from `config/economics/<service>.yaml` through `python tools/economics/model.py config/economics/<service>.yaml`.
