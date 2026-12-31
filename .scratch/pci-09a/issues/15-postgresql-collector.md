# 15 — PostgreSQL Flexible Server collector

Status: needs-triage
Isolated status: validated offline for PostgreSQL Flexible Server reads; diagnostics remain unavailable
Phase: PCI-09A
Parent: [52](../../pci-01r/issues/52-azure-collectors-2.md)
Blocked by: [02](02-coverage-requirements.md), [06](06-subscription-discovery.md), [07](07-collection-runtime.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Read Flexible Server control-plane config, networking/firewall, supported parameters, encryption and backup metadata.

## Evidence and tests

Represent version/SKU, network mode, firewall start/end, TLS mode and relevant diagnostic settings. Preserve historic Single Server keys via compatibility reports only.

## Acceptance

Test public/private modes, parameter absence/permission, Flexible vs legacy shape, backup values and audit metadata only. Unsupported SKU/API produces an explicit capability state.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
