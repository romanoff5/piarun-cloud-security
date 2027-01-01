# 58 — Kubernetes: independent KSPM implementation

Status: blocked
Phase: PCI-10A. Size: XL (split before implementation). Blocked by: none for isolated planning and implementation; inactive source integration follows the 2027-01-02 owner decision below (with unresolved GPL-2.0-only / Apache-2.0 SDK licence check blocking acceptance); production activation, supported-distribution inclusion and the default switch remain blocked by [49](49-aws-gate.md).
Approval: requirements approved (E-62); the owner permits a parallel, isolated workstream (E-64). Implementation starts only on the owner's separate explicit instruction; this documentation update does not start it.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).
Specification: [PCI-10A](../../pci-10a/spec.md).

## Goal

Replace the inherited Kubernetes adapter with a new independent Kubernetes Security Posture Management capability, for managed and self-managed clusters, using modern security requirements.
Kubernetes is not a cloud provider; cloud configuration checks remain with the corresponding cloud adapters.

## Scope

- Implement from independent requirements and current official Kubernetes documentation and Python SDK, not by transforming ScoutSuite implementation, rule text or fixtures.
- Use API Discovery and an explicit compatibility matrix; enforce least-privilege read-only RBAC, TLS, explicit cluster selection, and no secret values or mutating operations.
- Reuse the Piarun model, Assessment Engine, existing report pipeline, and independently authored code. Introduce a versioned security coverage and permission matrix.
- Treat historical rule and line counts as legacy inventory, not mandatory feature parity. Preserve existing external contracts, historical reports and exception semantics; require separate owner
  approval and a documented migration for incompatible changes. Document every legacy rule disposition.
- Follow the specification's planned slices, independent provenance, offline tests, regression gates, and retirement conditions; split into implementation tickets before starting.

## Parallel work boundary (E-64)

- Decompose into reviewable tickets first. Start from the latest `origin/main` when assigned; record the base commit and verify the existing provider, inventory, engine and rule contracts before implementation. Use a separate clone or worktree and `ticket-58` (or its approved split-ticket branches), never the AWS agent's working tree.
- Implement using the existing Piarun contracts in provider-specific modules, rules and tests; no dependency on AWS adapters or reuse of inherited Kubernetes expression. Keep changes to shared runtime, model, engine, reporting, registration, CLI, packaging, lockfiles and central provenance/acceptance records out of the parallel lane unless coordinated and indispensable. Record integration proposals and provenance evidence on the isolated branch; do not land competing shared changes.
- Isolated synthetic tests and integration prototypes may run on the branch. Earlier wording prohibited merging into `main` before the AWS gate; under the 2027-01-02 owner decision below, inactive source may integrate into `main` once source-integration gates (including licence compatibility and AWS-only artifact exclusion) pass. Do not change defaults, include it in AWS-only artefacts, activate the provider or retire the legacy adapter before the AWS gate passes. Reconcile the branch with current `main`, shared contracts and provenance records; run all acceptance gates and obtain owner approval before switching.

## Tests and acceptance

- Independent synthetic coverage for all four outcomes and managed/self-managed API variants; collection gaps, access denial, paging and unsupported versions never appear secure.
- Document and verify applicable modern security requirements, observed evidence, rule disposition, minimum RBAC and supported API/SDK versions.
- Pass existing offline, cross-provider, architecture, provenance, inherited-lines, dependency, packaging, compatibility, report and performance gates before a switch.
- No inherited Kubernetes implementation dependency in the new adapter; no weakening of tests, permissions, license or notices; no changes to unrelated provider scope.
- Owner approves the new implementation and switch; no legacy removal until replacement acceptance and retirement conditions are met.

## Rollback

Retain necessary repository-only migration material until approved retirement; preserve historical reports through independent readers and roll back to the prior validated release. No inherited adapter is shipped in the independent distribution. This requirements-only update changes no runtime behavior.


## PCI-10A split-ticket execution plan (2026-12-29)

The owner-approved planning decomposition is recorded in the [16-ticket execution plan](../../pci-10a/execution-plan.md). Ticket 58 is the parent; the split fulfils the pre-implementation decomposition requirement. Tickets 01 to 13 and 17 to 32 are done on `ticket-58`; 14 to 16 are blocked, see the [follow-up review](../../pci-10a/followup-review.md#what-still-blocks-the-integration) (historical 2026-12-29 planning note preserved: that update did not start implementation). E-64 isolation, ticket 49 activation/supported-distribution gate and separate owner switch approval remain unchanged; inactive source integration is separated by the 2027-01-02 owner decision below.


## Single distribution decision (2027-01-01)

Activate and include in the single independent distribution only after ticket 49 and provider-specific acceptance (inactive source integration follows the 2027-01-02 owner decision below). No legacy runtime availability requirement for deferred providers. Preserve accepted work, historical data compatibility and rollback to prior validated versions.

## Shared runtime and finalisation alignment (2027-01-01)

- Preserve the approved PCI-10A split plan and accepted isolated work; reconcile ticket-58 and its evidence against current main before integration. This update neither restarts completed slices nor authorises implementation, merge or default switch. Keep shared changes coordinated and AWS/Azure workstreams isolated.
- Align with [46](46-large-reports.md): verify large cluster inventories, global counts/search, lossless evidence, historical report compatibility and existing performance/browser budgets. Use synthetic managed/self-managed cluster fixtures and preserve explicit collection gaps.
- Align with [47](47-scan-application.md): integrate through independent provider/capability boundaries, explicit cluster/context selection, CLI validation, error/exit-code contracts, cancellation and client cleanup. Preserve read-only RBAC, TLS verification, API discovery and no secret values or mutations. Reject unavailable capability before authentication or network access.
- Align with [48](48-two-distributions.md) and [49](49-aws-gate.md): no Kubernetes SDK, registration, plugins, assets or runtime in AWS-only artifacts. Under the 2027-01-02 owner decision below, inactive source integration is separated from activation. After AWS gate and provider-specific acceptance plus applicable owner switch approval, activate and include in the single independent distribution; no inherited bridge or compatibility distribution. Repeat clean-install, artifact manifests, SBOM, dependency, provenance and relevant regression checks after activation and for the combined distribution.
- Record direct, transitive and dynamic import independence and provenance of all new implementation, rules and fixtures. Preserve existing PCI-10A coverage, permission matrix, split-ticket acceptance and architecture/security gates; no weakened tests or artificial parity targets.
- Hand off migration-only paths and retirement dependencies to PCI-11, and artifact inventories, provenance and positive-control evidence to PCI-12. Preserve historical report readers and mandatory notices; rollback to prior validated release without shipping a legacy adapter in the independent distribution. No history rewrite or licensing change is authorised.


## Owner decision — source integration versus activation (2027-01-02)

This decision supersedes earlier wording that prohibits merging independent Azure or Kubernetes source into main before ticket 49. It does not waive any quality, security, provenance, dependency or licence gate.

- Source integration: reconcile existing ticket-50 and ticket-58 work with current origin/main, preserving completed work and review evidence. Integrate separately in reversible commits only after applicable targeted and full offline/cross-provider gates, shared-contract review, provenance and licence compatibility checks pass. Resolve actual conflicts and reconcile central records; do not restart completed work. No force push, live testing or deployment.
- Before each merge, prove that inactive provider source, SDKs (including transitive dependencies), assets, plugins, entry points and registration are excluded from AWS-only wheel, sdist and image. Use explicit package boundaries and negative tests; unsupported provider requests must fail before authentication, SDK construction or network access. No default change, advertised support or production activation. If isolation or licensing cannot be demonstrated, keep that provider on its branch.
- Ticket 49 remains mandatory for AWS-only artifact acceptance and before either new provider is activated or included in the supported distribution. It may run on a clean main commit containing inactive source, provided the same strict artifact exclusion, independent installation and provenance evidence is demonstrated. Tickets 46–48 remain prerequisites. Source integration is not provider acceptance; preserve provider-specific acceptance and separate owner switch approval. Repeat artifact, dependency, SBOM, provenance and regression checks after each activation and for the combined distribution.
- PCI-11 retirement and PCI-12 combined independence, Zero Upstream References, mandatory notices, archival evidence and separately approved history publication requirements remain unchanged. Do not remove required attribution or rewrite history. Record source integration and activation as distinct statuses with exact SHAs and evidence. Delete redundant branches/worktrees only after verified integration and preservation of evidence; never discard unmerged work.
- This owner decision authorises preparation and source integration of the existing two workstreams under these conditions, not an unconditional merge or activation. Reconcile branch-local PCI-09A and PCI-10A plans and child tickets with this decision before implementation integration.
