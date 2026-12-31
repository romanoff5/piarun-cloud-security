# 06 — Tenant and subscription selection

Status: needs-triage
Isolated status: implemented and passed selection contract tests
Phase: PCI-09A
Parent: [50](../../pci-01r/issues/50-azure-foundation.md)
Blocked by: [05](05-explicit-authentication.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Resolve explicit subscription IDs or approved all-visible selection inside a named tenant. Add explicit management-group ancestry support for RBAC where the manifest permits.

## Evidence and tests

Verify membership/state, duplicates, disabled or denied accounts, partial pages, zero visible, inaccessible group and selection conflicts. Map tenant Entra data and subscription Places without a shared mutable client cache.

## Acceptance

Selection identifies tenant, cloud and subscription deterministically and records denied or partial scope. No guessing a subscription from list order, tenant crossover or dropping requested account IDs.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.

## Comments

Reviewed explicit IDs, verified tenant/account scope, deterministic ordering, case-only duplicates, disabled state, partial
continuations and 13,000 observed synthetic subscriptions. Tenant-wide selection requires a tenant-bound credential. The
[operation receipt](../foundation-operations.md) records the named-only VM managed identity scope and unavailable capabilities.
