# 24 — Defender and monitoring rules

Status: needs-triage
Isolated status: implemented and verified offline (5 rules, 1 enabled by the opt-in baseline and 4 policy-dependent). Historical dispositions are in the [crosswalk](../legacy-rules.md#current-dispositions). See the [rule review](../rule-review.md).
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [02](02-coverage-requirements.md), [17](17-defender-collector.md), [18](18-monitor-collector.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Create independent rules for monitored activity categories, scoped diagnosis, plan/feature state and contact notification evidence.

## Evidence and tests

Distinguish legacy MMA, deprecated settings, genuine plan availability, scoped policy evidence and safe alert context. Design reviewed profile for tenant-specific mandatory operations.

## Acceptance

Four-case rules, no false secure on stale or denied plan evidence, and traceable outcomes for historical IDs, dispositions and exception behavior.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
