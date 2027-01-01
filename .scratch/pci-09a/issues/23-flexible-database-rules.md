# 23 — Flexible Server database rules

Status: needs-triage
Isolated status: implemented and verified offline (18 rules, 6 enabled by the opt-in baseline and 12 policy-dependent). Historical dispositions are in the [crosswalk](../legacy-rules.md#current-dispositions). See the [rule review](../rule-review.md).
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [02](02-coverage-requirements.md), [15](15-postgresql-collector.md), [16](16-mysql-collector.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Create separate PostgreSQL and MySQL rules for transport, access, encryption, diagnostic and backup posture with independently sourced defaults.

## Evidence and tests

Provide historical-only dispositions for Single Server rules. Review supported parameter shapes by service/version. Define differences before comparing exceptions.

## Acceptance

Each modern rule has four cases and expected item identities per SKU. Old rules and exceptions remain accessible in historical reports without migrating to changed semantics.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
