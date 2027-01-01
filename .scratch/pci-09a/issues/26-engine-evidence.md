# 26 — Engine, inventory mapping and evidence

Status: needs-triage
Isolated status: implemented and verified offline. The earlier independent review accepted this slice and the latest review checked its remaining merge and provenance evidence. See [ticket 29](29-independent-review.md).
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [03](03-legacy-characterization.md), [07](07-collection-runtime.md), [20](20-identity-network-rules.md), [21](21-compute-storage-vault-rules.md), [22](22-sql-rules.md), [23](23-flexible-database-rules.md), [24](24-monitor-defender-rules.md), [25](25-appservice-rules.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Connect independent Azure inventory and rules to the existing Assessment Engine through the typed contracts, with verified evidence and cross-service relationships.

## Evidence and tests

Integrate read-only Azure-owned harness and bridge prototype. Exercise optional selected services, account/tenant references, manifest gaps and legacy identity aliases without editing shared production code in the isolation branch.

## Acceptance

Canonical parity for equivalent rules, approved differences for changed ones, new findings with actionable evidence, four outcome states and gaps retained. Engine and schema stay shared; new abstractions have independent review.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
