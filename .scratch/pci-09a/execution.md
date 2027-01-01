# Azure execution plan

[Spec](spec.md) · [Programme charter](../pci-programme/spec.md) · [Owner authorization proposal](authorization.md)

Parent acceptance and activation dependencies remain 49 → 50 → 51 and 52 → 53 (both collector parents required for 53). Under the 2027-01-02 owner decision, inactive source integration into `main` is separated from production activation and may proceed before ticket 49 once all applicable source-integration, security, architecture, provenance, dependency, licence and AWS-only exclusion gates pass. Ticket 49 remains mandatory for AWS-only artifact acceptance, production activation and supported-distribution inclusion. The owner has approved
isolated foundation work (01–07 as prerequisites allow) on `ticket-50` under PCI-09A-01. The worktree starts from the reviewed
`origin/main` commit `e8628361d` and the planning commit `4ab6f8e46`. Keep reversible Azure-only commits and consult child
ticket statuses for actual progress. Collector and rules work has its own assignment.

## Order and classification

**P** can be prepared independently of the AWS or Kubernetes workstreams. It still needs its listed Azure inputs, and any actual
implementation prior to 49 needs the approved exception. **T** needs Azure contracts or an implementation output, and can proceed
in the isolated worktree with the exception after its prerequisites pass. **G** is formally gated by ticket 49 for production activation, supported-distribution inclusion and default switch (inactive source integration follows the 2027-01-02 owner decision gates). An isolated preview may prepare for 30/31 without integrating or changing the default.

| Ticket | Parent | Class | Child prerequisites |
| --- | --- | --- | --- |
| [01 — Provenance and architecture](issues/01-provenance-architecture.md) | 50 | P | — |
| [02 — Coverage requirements and rule crosswalk](issues/02-coverage-requirements.md) | 50 | P | 01 |
| [03 — Legacy interfaces and characterization](issues/03-legacy-characterization.md) | 50 | P | 01 |
| [04 — SDK, API and dependency decision](issues/04-sdk-api-foundation.md) | 50 | P | 01 |
| [05 — Explicit Azure authentication](issues/05-explicit-authentication.md) | 50 | T | 03, 04 |
| [06 — Tenant and subscription selection](issues/06-subscription-discovery.md) | 50 | T | 05 |
| [07 — Collection operation contract](issues/07-collection-runtime.md) | 50 | T | 04, 05 |
| [08 — Microsoft Entra ID collector](issues/08-entra-collector.md) | 51 | T | 02, 06, 07 |
| [09 — Azure RBAC collector](issues/09-rbac-collector.md) | 51 | T | 02, 06, 07 |
| [10 — Networking collector](issues/10-network-collector.md) | 51 | T | 02, 06, 07 |
| [11 — Compute collector](issues/11-compute-collector.md) | 51 | T | 02, 06, 07 |
| [12 — Storage collector](issues/12-storage-collector.md) | 51 | T | 02, 06, 07 |
| [13 — Key Vault collector](issues/13-keyvault-collector.md) | 51 | T | 02, 06, 07 |
| [14 — Azure SQL Database collector](issues/14-sql-collector.md) | 52 | T | 02, 06, 07 |
| [15 — PostgreSQL Flexible Server collector](issues/15-postgresql-collector.md) | 52 | T | 02, 06, 07 |
| [16 — MySQL Flexible Server collector](issues/16-mysql-collector.md) | 52 | T | 02, 06, 07 |
| [17 — Defender for Cloud collector](issues/17-defender-collector.md) | 52 | T | 02, 06, 07 |
| [18 — Azure Monitor collector](issues/18-monitor-collector.md) | 52 | T | 02, 06, 07 |
| [19 — App Service collector](issues/19-appservice-collector.md) | 52 | T | 02, 06, 07 |
| [20 — Entra, RBAC and network rules](issues/20-identity-network-rules.md) | 53 | T | 02, 08, 09, 10 |
| [21 — Compute, Storage and Key Vault rules](issues/21-compute-storage-vault-rules.md) | 53 | T | 02, 11, 12, 13 |
| [22 — Azure SQL Database rules](issues/22-sql-rules.md) | 53 | T | 02, 14 |
| [23 — Flexible Server database rules](issues/23-flexible-database-rules.md) | 53 | T | 02, 15, 16 |
| [24 — Defender and monitoring rules](issues/24-monitor-defender-rules.md) | 53 | T | 02, 17, 18 |
| [25 — App Service rules](issues/25-appservice-rules.md) | 53 | T | 02, 19 |
| [26 — Engine, inventory mapping and evidence](issues/26-engine-evidence.md) | 53 | T | 03, 07, 20, 21, 22, 23, 24, 25 |
| [27 — Azure CLI, reports and historical exceptions](issues/27-cli-report-compatibility.md) | 53 | T | 03, 26 |
| [28 — Installed Azure artifact and package boundaries](issues/28-package-boundaries.md) | 53 | T | 04, 27 |
| [29 — Independent Azure review](issues/29-independent-review.md) | 53 | T | 26, 27, 28 |
| [30 — Integrate the Azure opt-in adapter](issues/30-integrate-opt-in.md) | 53 | G | 29 |
| [31 — Controlled default switch and retirement decision](issues/31-controlled-switch.md) | 53 | G | 30 |
| [32 — Evaluate uncovered service and cloud scope](issues/32-follow-up-scope.md) | 50 | P | 02 |

## Delivery sequence

1. **Foundation.** Close 01 first. Work through 02–04 independently where interfaces permit. Use the contracts from 03–04 for
   explicit credentials (05), then develop account selection (06) and the operation boundary (07) alongside one another. Freeze stable
   Azure-owned operation and field manifests per service before writing rules that depend on them.
2. **Collectors.** After 06 and 07, collect service-by-service in 08–19. Start with Storage and SQL to verify parity against existing
   Piarun tests, then add other services independently. Tenant Entra and ARM RBAC may collect separately; verify joins in 20/26.
   Keep the foundational and collector commits separately reviewable and reversible.
3. **Rules and reports.** Once required collectors are accepted in isolation, independent writers take 20–25 in service groups.
   Then wire engine/evidence (26), CLI/report/replay (27), and packaging (28). Package prototype work can inform 04. Final integration
   has the production package and support matrix constraints of [ticket 48](../pci-01r/issues/48-two-distributions.md).
4. **Acceptance.** Ticket 29 assembles independent review, provenance and offline coverage. Ticket 30 separates (A) inactive source integration into `main` once source-integration, provenance, licence, full-CI and AWS-only artifact-exclusion gates pass, and (B) production registration, supported-distribution inclusion and opt-in activation once [49](../pci-01r/issues/49-aws-gate.md) passes and parent deliverables are ready. Ticket 31 requires a separate owner switch decision. Ticket 32 is a non-blocking scope evaluation.

Shared contracts or reports that appear inadequate get a documented dependency and synthetic Azure-owned prototype. Coordinate any
shared production patch with the owner before inactive source integration (or after 49 for activation), use the cross-provider suite, and avoid moving the AWS or Kubernetes work. If an
operation cannot return safe sufficient evidence or sovereign/API support cannot be verified, keep the collection gap/capability limit
and record the issue. Approval gaps, ticket 48 package availability and ticket 49 acceptance are tracked separately from technical
failures. A ticket without verified SDK/permission or compatibility behavior remains open.

## Estimate

Planning estimate in person-days, assuming one contributor with separate reviewer availability, stable Piarun contracts, Azure
Public only, and the scoped Microsoft control-plane reads. Reviewer access and clean writer inputs can overlap collector batches.
Estimates exclude owner review/decision latency, CI scheduling, AWS gate work, new services and any separately authorized live testing.

| Work | Person-days |
| --- | ---: |
| 01–07 provenance, foundation, compatibility and auth | 10–15 |
| 08–19 service collectors and fixtures | 18–30 |
| 20–25 independently written rules and comparison | 12–20 |
| 26–29 engine, reports, isolation and acceptance | 12–19 |
| 30–31 opt-in integration and switch evidence | 3–6 |
| Initial proposed scope total | **55–90** |
| 32 decision research, optional follow-up | 2–4 |

Re-estimate after the operation manifests and coverage requirements narrow the scope. Identity permissions, retired rule migrations,
secret-safe App Service config sources and old report parity have the greatest estimation uncertainty.
