# PCI-01 Executive summary

Audit of Piarun Cloud Security at `f8b62485e` against Scout Suite `7909f2fc6` (5.14.0), its direct ancestor. Status: **PASS**
([criteria](PCI-01-ACCEPTANCE-REPORT.md)). No scanner code was changed.

The [programme charter](../../../.scratch/pci-programme/spec.md) sets the direction: complete implementation independence and licensing autonomy.

**Independence is achievable, but only by writing new code beside the old, not by editing it.** 61% of the production lines still come from Scout
Suite. More than half of them belong to providers other than AWS.

## Answers

**How much inherited implementation remains?** 57,655 of 94,257 production lines (61%), without third-party data. In Python functions, 12,031 lines
are unchanged, 3,904 modified, 1,054 rewritten and 18,966 new. Tests: 5%. Every main step of a scan except the run context and the evidence
policies passes through inherited code. [Details](PCI-01-PROVENANCE-ANALYSIS.md#result)

**Which parts are significant?**

| Inherited | Local |
|---|---|
| Azure and GCP (17,786 lines), four small providers (15,380) | Evidence policies, evidence cards, comparison, replay |
| Rule conditions, traversal, ruleset loading | Attack paths, coverage matrix, run context |
| Provider base, AWS preprocessing | 183 of 294 default AWS rules, newer AWS services |
| Main viewer script, 72% of the templates | Almost all tests, tools and CI |

**What constrains development?** One dictionary without a schema is model, input, result and viewer data at once. Shared code knows single providers.
Adding one AWS service touched 47 files. 89 of 139 local modules import inherited ones, mostly the same five.
[Details](PCI-01-CURRENT-ARCHITECTURE.md#coupling)

**What should not be rewritten?** The local modules named above: review and move them. The hardened report server, authentication and tested AWS
collectors are sound; replace them last within their phase. [Details](PCI-01-COMPONENT-ASSESSMENT.md#what-must-not-be-rewritten)

**What does replacement bring besides independence?** It removes five confirmed ways to lose or misjudge results. The most important: a
failed collector can be reported as success, and rules of other providers count missing values as clean.
[Details](PCI-01-CURRENT-ARCHITECTURE.md#data-integrity)

**What must come first?** The owner's review of the roadmap. Then contract tests that do not depend on modules, a written independence standard, and a CI
check that inherited lines only decrease.

**Which phase is safest next?** PCI-02, the regression safety net. It changes no production code.

**Which licence questions are open?** Eight, L-01 to L-08. The urgent ones: what the independent product may keep from formats, IDs and names; whether
AI-assisted and local code can count as independent; the notice for container files; GPL duties for HTML reports sent to customers.
[Details](PCI-01-LICENCE-ASSESSMENT.md#open-questions)

## Direction

A new `piarun` package grows beside the old one, never imports it, and takes over part by part. Releases stay `GPL-2.0-only` with all notices.
[Architecture](PCI-01-TARGET-ARCHITECTURE.md)

| Phase | Result |
|---|---|
| PCI-02, PCI-03 | Safety net; governance and contracts |
| PCI-04 to PCI-08 | Engine, AWS, AWS rules, reporting, application. **AWS-only product without inherited code**, 44% of the lines |
| PCI-09, PCI-10 | Other providers, replaced or removed; 56% |
| PCI-11, PCI-12 | Retirement; final verification with two separate answers: technical independence and licensing autonomy |

[Roadmap](PCI-01-ROADMAP.md) and [risks](PCI-01-RISK-REGISTER.md).

## Decisions for the owner

1. Review the roadmap. PCI-02 waits for this.
2. Fix D-01, D-03 and D-04 now as small separate changes, or leave them for their phases?
3. Same repository with a separate package (recommended), or a new repository?
4. Which of the six other providers are really needed? This decides more than half of the work.
5. Which of L-01 to L-08 need legal review now? L-02 and L-03 concern today's releases.
