# 20 — Entra, RBAC and network rules

Status: needs-triage
Isolated status: implemented and verified offline (9 rules, 3 enabled by the opt-in baseline and 6 policy-dependent). Historical dispositions are in the [crosswalk](../legacy-rules.md#current-dispositions). See the [rule review](../rule-review.md).
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [02](02-coverage-requirements.md), [08](08-entra-collector.md), [09](09-rbac-collector.md), [10](10-network-collector.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Write independent requirements-based rules for privileged assignments, scoped Entra configuration, and network exposure. Keep narrow historical Network Watcher equivalence only where verified.

## Evidence and tests

Cover role context, existing TCP/UDP selectors and argument mapping, IPv6, priority, effective applicability and unresolved identities or memberships.

## Acceptance

Each rule has positive, negative, absent/unsupported and collection-error fixture cases plus specific identity and expected finding counts. Verify equivalent IDs and exceptions with independent checker.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
