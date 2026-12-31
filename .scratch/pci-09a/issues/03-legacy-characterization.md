# 03 — Legacy interfaces and characterization

Status: needs-triage
Isolated status: legacy compatibility checks passed
Phase: PCI-09A
Parent: [50](../../pci-01r/issues/50-azure-foundation.md)
Blocked by: [01](01-provenance-architecture.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Independently preparable. Implementation or new tests before ticket 49 require the proposed exception and explicit assignment.

## Scope

Record existing Azure CLI, service keys, outputs, rule/item IDs and baseline dependencies. Expand the offline legacy adapter only through reviewer-controlled characterization.

## Evidence and tests

Use owned storage/SQL tests, pinned synthetic reports and safe SDK stubs. Record explicit defaults for the six auth flags, subscription selection, --local and --update, gaps and exception matching.

## Acceptance

Reviewed Azure JSON/SQLite and legacy HTML inputs are immutable. Canonical and SDK-shape fixtures distinguish supported legacy behavior and known defects. All cloud operations are denied unless intercepted by a strict mock.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.

## Comments

2026-12-30. Started in `ticket-50`. [Initial evidence](../foundation-start.md#03--observed-legacy-behavior)
covers legacy credential and subscription selection with guarded mocks. Historical exception and HTML evidence remain pending.

The [pinned synthetic receipt](../../../tests/data/characterization/azure-foundation.json) verifies the item ID, report formats,
historical storage template and exception round trip. All six legacy credential selections, update/replay behavior and the
guarded HTML browser check passed. No archived Azure report inputs were available locally. Historical artifacts beyond the
synthetic baseline and package acceptance remain later gates.
