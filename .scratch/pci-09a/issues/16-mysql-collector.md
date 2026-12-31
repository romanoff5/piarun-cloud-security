# 16 — MySQL Flexible Server collector

Status: needs-triage
Isolated status: validated offline for MySQL Flexible Server reads; diagnostics remain unavailable
Phase: PCI-09A
Parent: [52](../../pci-01r/issues/52-azure-collectors-2.md)
Blocked by: [02](02-coverage-requirements.md), [06](06-subscription-discovery.md), [07](07-collection-runtime.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Read Flexible Server connection security, networking, backup and encryption metadata using maintained MySQL client or ARM REST.

## Evidence and tests

Preserve server IDs, public access/firewall/private networking, TLS parameters and allowlisted backup fields. Check scope-specific ARM permissions separately from PostgreSQL.

## Acceptance

Fixtures cover transport parameter variants, no-SKU support, direct/private access and access denials. Provide positive and empty results without database connections or retired Single Server calls.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
