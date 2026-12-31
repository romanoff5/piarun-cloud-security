# 14 — Azure SQL Database collector

Status: needs-triage
Isolated status: validated offline for safe Azure SQL reads; sensitive legacy policies remain unavailable
Phase: PCI-09A
Parent: [52](../../pci-01r/issues/52-azure-collectors-2.md)
Blocked by: [02](02-coverage-requirements.md), [06](06-subscription-discovery.md), [07](07-collection-runtime.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Preserve tested SDK4 behavior and map supported server/database, firewall, Entra, TDE, audit and Defender settings to inventory.

## Evidence and tests

Name safe operations for auditing, express/classic VA and Defender settings, accepted destinations, effective inheritance and configuration flap. Sanitize nested manager properties at the API boundary.

## Acceptance

M11 synthetic SQL cases retained. Fixtures cover 0.0.0.0 special meaning, database and server policy, unknown destinations, CMK and no secret-bearing configuration or database queries.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
