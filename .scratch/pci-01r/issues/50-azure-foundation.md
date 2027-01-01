# 50 — Azure: SDK choice, authentication, fixtures

Status: needs-triage
Phase: PCI-09A. Size: L. Blocked by: [49](49-aws-gate.md) for integration; separately approved isolated work may proceed.
Approval: The owner ended the deferral on 2026-12-26 (E-56).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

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

Integrate into the single independent distribution only after ticket 49 and provider-specific acceptance. No legacy runtime availability requirement for deferred providers. Preserve accepted work, historical data compatibility and rollback to prior validated versions.

## Independent foundation and integration acceptance (2027-01-01)

- Preserve the approved isolated PCI-09A work and its dependency-ordered implementation plan. Ticket 49 blocks integration, not separately authorised isolated work. Use ticket-50 worktree; record base SHA, reconcile with current main before integration, and coordinate shared changes. Do not modify AWS or Kubernetes workstreams or start new implementation by this specification update.
- Select maintained official Azure SDKs and document supported versions, service/API coverage and dependency rationale. Define explicit tenant/subscription selection, least-privilege read-only permissions and supported credential sources (including service principal, managed identity, workload identity and Azure CLI where applicable); no implicit cross-tenant access or credential logging. Document unsupported authentication modes.
- Use independent synthetic fixtures and provenance records; test credential selection, token expiry, pagination, throttling, denial, partial collection, unsupported APIs and cancellation. Distinguish missing evidence from secure outcomes. Reuse Piarun contracts, assessment engine and report pipeline; no inherited runtime imports or new compatibility bridge.
- Align with [46](46-large-reports.md) report integrity and budgets, [47](47-scan-application.md) provider factory, CLI, exit codes and lifecycle, and [48](48-two-distributions.md) single-distribution packaging. Azure registration and SDKs must remain absent from AWS-only artifacts until [49](49-aws-gate.md) passes and provider-specific acceptance and applicable owner switch approval are obtained.
- Foundation acceptance does not imply full Azure provider acceptance. Preserve all PCI-09A downstream gates and coverage requirements. Reconcile isolated evidence and run applicable offline, architecture, security, provenance, report and dependency gates on the integration candidate; repeat clean-install, artifact manifests, SBOM, dependency and provenance checks after integration and for the combined distribution.
- Hand off migration-only paths, dependencies and retirement evidence to PCI-11; hand off provenance, artifact inventories and positive-control evidence to PCI-12. Preserve historical reports and mandatory notices. Rollback uses the prior validated release, not a shipped inherited bridge. No history rewrite or licensing change is authorised.
