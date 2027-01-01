# 22 — Azure SQL Database rules

Status: needs-triage
Isolated status: implemented and verified offline (12 rules, 10 enabled by the opt-in baseline and 2 policy-dependent). Historical dispositions are in the [crosswalk](../legacy-rules.md#current-dispositions). See the [rule review](../rule-review.md).
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [02](02-coverage-requirements.md), [14](14-sql-collector.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Create independent SQL network, TDE, Entra, audit, Defender and VA requirements and rules. Use M11 regression outcomes for compatibility review.

## Evidence and tests

Check policy inheritance, Azure-services firewall rule, encryption and classic/express endpoint differences. Classify unsupported historic notification and retention rules.

## Acceptance

Every ID in its crosswalk group has final reasoned disposition and four cases where active; include missing/nested shapes and secure inheritance. Validate affected IDs, severity/level, counts and evidence addresses.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
