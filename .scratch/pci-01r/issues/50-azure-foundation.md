# 50 — Azure: SDK choice, authentication, fixtures

Status: needs-triage
Isolated status: children 01 and 03 to 07 are done. Inactive source integration awaits source-integration gates (2027-01-02 owner decision); production activation and formal acceptance await ticket 49.
Phase: PCI-09A. Size: L. Blocked by: [49](49-aws-gate.md) for production activation, supported-distribution inclusion and parent acceptance; separately approved isolated work and inactive source integration follow the 2027-01-02 owner decision below.
Approval: The owner ended the deferral on 2026-12-26 (E-56).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

Under the owner-approved PCI-09A-01 exception and explicit foundation assignment, isolated foundation development and offline
testing may run on `ticket-50` before ticket 49. Ticket 49 remains mandatory for production activation, supported-distribution inclusion, parent acceptance and any default
switch (inactive source integration was separated from activation by the 2027-01-02 owner decision below). Follow the [child plan](../../pci-09a/execution.md), including the credential compatibility decisions.

## Goal

A base for an independent Azure adapter.

## Scope

- Supported SDK versions, chosen from current documentation and advisories.
- Authentication with every source that is offered today.
- Synthetic fixtures for each service, recorded in the ledger.

## Tests

- Every credential source mocked; paging, denial, throttling.

## Acceptance

- The independent foundation passes its isolated contract checks; legacy coexistence is not a target distribution requirement.
- A list of the unmaintained packages that are no longer needed.

## Rollback

Reinstall the prior validated release; no inherited bridge is shipped in the independent distribution.


## Single distribution decision (2027-01-01)

Activate and include in the single independent distribution only after ticket 49 and provider-specific acceptance. Inactive source integration follows the 2027-01-02 owner decision below. No legacy runtime availability requirement for deferred providers. Preserve accepted work, historical data compatibility and rollback to prior validated versions.

## Independent foundation and integration acceptance (2027-01-01)

- Preserve the approved isolated PCI-09A work and its dependency-ordered implementation plan. Earlier wording blocked all integration before ticket 49; under the 2027-01-02 owner decision below, ticket 49 blocks production activation, supported-distribution inclusion and parent acceptance, not separately authorised isolated work or gated inactive source integration. Use ticket-50 worktree; record base SHA, reconcile with current main before integration, and coordinate shared changes. Do not modify AWS or Kubernetes workstreams or start new implementation by this specification update.
- Select maintained official Azure SDKs and document supported versions, service/API coverage and dependency rationale. Define explicit tenant/subscription selection, least-privilege read-only permissions and supported credential sources (including service principal, managed identity, workload identity and Azure CLI where applicable); no implicit cross-tenant access or credential logging. Document unsupported authentication modes.
- Use independent synthetic fixtures and provenance records; test credential selection, token expiry, pagination, throttling, denial, partial collection, unsupported APIs and cancellation. Distinguish missing evidence from secure outcomes. Reuse Piarun contracts, assessment engine and report pipeline; no inherited runtime imports or new compatibility bridge.
- Align with [46](46-large-reports.md) report integrity and budgets, [47](47-scan-application.md) provider factory, CLI, exit codes and lifecycle, and [48](48-two-distributions.md) single-distribution packaging. Azure registration and SDKs must remain absent from AWS-only artifacts until [49](49-aws-gate.md) passes and provider-specific acceptance and applicable owner switch approval are obtained.
- Foundation acceptance does not imply full Azure provider acceptance. Preserve all PCI-09A downstream gates and coverage requirements. Reconcile isolated evidence and run applicable offline, architecture, security, provenance, report and dependency gates on the integration candidate; repeat clean-install, artifact manifests, SBOM, dependency and provenance checks after integration and for the combined distribution.
- Hand off migration-only paths, dependencies and retirement evidence to PCI-11; hand off provenance, artifact inventories and positive-control evidence to PCI-12. Preserve historical reports and mandatory notices. Rollback uses the prior validated release, not a shipped inherited bridge. No history rewrite or licensing change is authorised.


## Owner decision — source integration versus activation (2027-01-02)

This decision supersedes earlier wording that prohibits merging independent Azure or Kubernetes source into main before ticket 49. It does not waive any quality, security, provenance, dependency or licence gate.

- Source integration: reconcile existing ticket-50 and ticket-58 work with current origin/main, preserving completed work and review evidence. Integrate separately in reversible commits only after applicable targeted and full offline/cross-provider gates, shared-contract review, provenance and licence compatibility checks pass. Resolve actual conflicts and reconcile central records; do not restart completed work. No force push, live testing or deployment.
- Before each merge, prove that inactive provider source, SDKs (including transitive dependencies), assets, plugins, entry points and registration are excluded from AWS-only wheel, sdist and image. Use explicit package boundaries and negative tests; unsupported provider requests must fail before authentication, SDK construction or network access. No default change, advertised support or production activation. If isolation or licensing cannot be demonstrated, keep that provider on its branch.
- Ticket 49 remains mandatory for AWS-only artifact acceptance and before either new provider is activated or included in the supported distribution. It may run on a clean main commit containing inactive source, provided the same strict artifact exclusion, independent installation and provenance evidence is demonstrated. Tickets 46–48 remain prerequisites. Source integration is not provider acceptance; preserve provider-specific acceptance and separate owner switch approval. Repeat artifact, dependency, SBOM, provenance and regression checks after each activation and for the combined distribution.
- PCI-11 retirement and PCI-12 combined independence, Zero Upstream References, mandatory notices, archival evidence and separately approved history publication requirements remain unchanged. Do not remove required attribution or rewrite history. Record source integration and activation as distinct statuses with exact SHAs and evidence. Delete redundant branches/worktrees only after verified integration and preservation of evidence; never discard unmerged work.
- This owner decision authorises preparation and source integration of the existing two workstreams under these conditions, not an unconditional merge or activation. Reconcile branch-local PCI-09A and PCI-10A plans and child tickets with this decision before implementation integration.
