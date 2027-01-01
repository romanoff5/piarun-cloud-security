# 09 — Azure RBAC collector

Status: needs-triage
Isolated status: validated offline for the supported RBAC reads. Stable active schedule instances remain outside the approved profile; broader ancestry is unverified.
Phase: PCI-09A
Parent: [51](../../pci-01r/issues/51-azure-collectors-1.md)
Blocked by: [02](02-coverage-requirements.md), [06](06-subscription-discovery.md), [07](07-collection-runtime.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Read role assignments and definitions at selected ARM scopes. Evaluate named parent scopes, conditions and deny assignment metadata where verified.

## Evidence and tests

Preserve principal, assignment, role definition, source and inherited scope IDs and available conditions. Provide join contract to ticket 08 for later evidence; maintain unresolved references.

## Acceptance

Fixtures cover custom roles, identical names across scopes, principal absent/denied, inherited vs direct assignment, exclusions and paginated denial. No role writes. No overclaim of effective privileges.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
