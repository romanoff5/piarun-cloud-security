# PCI-01 Executive summary

Revision 3, 2026-12-25, after the [reconciliation PCI-01R](PCI-01R-RECONCILIATION.md).

Audit of Piarun Cloud Security at `f8b62485e` against Scout Suite `7909f2fc6` (5.14.0), its direct ancestor. The analysis is complete
([criteria](PCI-01-ACCEPTANCE-REPORT.md)). No scanner code was changed. The [programme charter](../../../.scratch/pci-programme/spec.md) sets the direction: complete
implementation independence and licensing autonomy.

**Independence is achievable, but only by writing new code beside the old, not by editing it.** 62% of the production lines still come from Scout Suite. More than half of
these belong to providers other than AWS.

## Answers

**How much inherited implementation remains?** 58,107 of 94,406 production lines (62%), without third-party data. In Python functions, 12,034 lines are unchanged, 3,949
modified, 1,054 rewritten and 19,050 new. Tests: 5%. Every main step of a scan except the run context and the evidence policies passes through inherited code.
[Details](PCI-01-PROVENANCE-ANALYSIS.md#result)

**Which parts are significant?**

| Inherited | Local |
|---|---|
| Azure and Google Cloud (17,786 lines), four smaller providers (15,380) | Evidence policies, evidence cards, comparison, replay |
| Rule conditions, traversal, ruleset loading | Attack paths, coverage matrix, run context |
| Provider base, AWS preprocessing | 183 of the 294 AWS rules enabled by default, newer AWS services |
| Main viewer script, 72% of the template lines | Almost all tests, tools and CI |

**What constrains development?** One dictionary without a schema is model, input, result and viewer data at once. Shared code knows single providers. Adding one AWS service
touched 47 files. 89 of 139 local modules import inherited ones, mostly the same five. [Details](PCI-01-CURRENT-ARCHITECTURE.md#coupling)

**What should not be rewritten?** The local modules named above: review and move them. The hardened report server, authentication and tested AWS collectors are sound; replace
them last within their phase. [Details](PCI-01-COMPONENT-ASSESSMENT.md#what-must-not-be-rewritten)

**What is wrong today?** Confirmed with synthetic data: failures and gaps can get lost, missing values count as clean, a failed write destroys earlier results, and an exception can
hide another object after a reorder. These are repaired first, in PCI-02A, and do not wait for replacements.
[Details](PCI-01-CURRENT-ARCHITECTURE.md#data-integrity)

**What stays stable for users?** Results schema 1, rule IDs, exception files, exports, flags, exit codes and the `scout` commands. [Contracts](PCI-01-TARGET-ARCHITECTURE.md#contracts)

**Which licence questions are open?** Eleven, in two groups. *Distribution today*: four have cheap precautions that only need approval (L-02, L-03, L-05, L-09). *Licensing autonomy
later*: decided in PCI-12. They do not stop engineering work. [Details](PCI-01-LICENCE-ASSESSMENT.md#open-questions)

## Direction

A new `piarun` package grows beside the old one, never imports it, and takes over part by part. Releases stay `GPL-2.0-only` with all notices.
[Architecture](PCI-01-TARGET-ARCHITECTURE.md)

| Phase | Result |
|---|---|
| PCI-02, PCI-02A | Governance, safety net; repaired defects |
| PCI-03 to PCI-08 | Contracts, engine, AWS adapter, AWS rules, reporting, application |
| **AWS Independence Gate** | Wheel, source distribution, image, report, assets, dependencies and notices examined. 44.5% of the inherited lines are replaced by then |
| PCI-09A, PCI-09B | Azure and Google Cloud, strategic providers, 29.7% |
| PCI-10A to PCI-10D | Kubernetes, Alibaba Cloud, Oracle Cloud, DigitalOcean: evaluated one by one, 25.7% |
| PCI-11, PCI-12 | Retirement; final gate with two separate answers: technical independence and licensing autonomy |

The table reflects the original audit and approved roadmap at that date. Subsequent owner decisions E-62 and E-64 replace the PCI-10A evaluation with an independent Kubernetes KSPM implementation; isolated development may run in parallel with AWS, but integration and switching remain gated by the AWS Independence Gate. See the current [PCI-10A specification](../../../.scratch/pci-10a/spec.md).

[Roadmap](PCI-01-ROADMAP.md), [risks](PCI-01-RISK-REGISTER.md), [decisions and open questions](PCI-01R-DECISION-LOG.md).

## Approval

The owner approved the roadmap, PCI-02 and PCI-02A on 2026-12-25 with [conditions](PCI-01R-DECISION-LOG.md#approvals-needed). PCI-03 starts after the review of their results.
