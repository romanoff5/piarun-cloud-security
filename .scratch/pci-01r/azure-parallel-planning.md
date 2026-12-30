# PCI-09A — Azure independent workstream planning

Status: ready-for-agent (planning only)
Date: 2026-12-30
Charter: [PCI programme charter](../pci-programme/spec.md).
Parent tickets: [50](issues/50-azure-foundation.md), [51](issues/51-azure-collectors-1.md), [52](issues/52-azure-collectors-2.md), [53](issues/53-azure-rules.md).
Gate: [49](issues/49-aws-gate.md).

## Assignment for Codex

Review current main, AGENTS.md, tracker conventions, programme decisions, provenance ledger, existing Azure tests, dependencies and tickets 50–53. This is a documentation and planning assignment; it does not override the existing implementation dependency on ticket 49 or authorize a production switch. Prepare a proposed isolated parallel development exception for owner approval, analogous to E-64. Do not edit AWS or Kubernetes workstreams.

## Deliverables

1. Inventory Azure components by provenance: retain independently authored code and tests, identify inherited and mixed components, record uncertainty and evidence. Separate reviewer access to historical implementation from independent writers. Preserve notices.
2. Establish modern Azure CSPM coverage requirements from official Microsoft documentation, Microsoft Cloud Security Benchmark and applicable Azure security baselines. Inventory existing controls and service coverage, distinguish equivalent, changed, retired and missing controls. Preserve historical reports and exception identities; require verified equivalence for migration. Do not impose an arbitrary control count.
3. Define supported SDK and API version strategy, Azure Identity, Microsoft Graph v1.0, ARM, tenant/subscription/management-group boundaries, sovereign cloud support where verified, explicit credential selection, least-privilege read-only permissions and safe failure. No implicit credentials, secret-value retrieval or resource writes. Review dependencies, advisories and licensing; isolate Azure packages from AWS-only artifacts.
4. Decompose tickets 50–53 into small dependency-ordered Markdown child tickets under .scratch/pci-09a/issues/ with a spec, execution plan, coverage/permission/compatibility matrices and explicit acceptance criteria. Preserve existing parent IDs and dependencies until owner approves changes. Suggested slices: provenance and architecture; coverage; SDK/authentication; discovery and collection contracts; Entra/RBAC; networking; compute; storage/Key Vault metadata; databases; Defender for Cloud and monitoring; App Service; independent rules; engine/evidence; reporting/CLI/package; independent review and controlled switch. Evaluate modern service gaps separately rather than silently expanding scope.
5. Reuse Piarun inventory, Assessment Engine, run context and schema contracts. Specify paging, denial, throttling, missing evidence, stable identity, bounded concurrency and cancellation. Require synthetic offline tests, cross-provider preservation, JSON/SQLite and HTML evidence, exception round trips, architecture ratchet and installed-wheel checks. Keep actionable diagnostic metadata while excluding secrets.
6. Classify each slice as independently preparable, technically dependent, or formally gated by ticket 49. Propose exact amendments to AGENTS.md, gate and parent tickets for parallel implementation in a separate ticket-50 worktree; no AWS-only distribution contamination. Do not apply those amendments or begin implementation until owner approval.

## Completion

Commit planning documents locally only, following repository conventions. No push, merge, CI, live assessments, credentials or deployment. Report existing work retained, proposed child tickets and dependencies, coverage gaps, blockers, decisions requiring approval, and estimated remaining effort. Stop after planning.
