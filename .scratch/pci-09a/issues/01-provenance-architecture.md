# 01 — Provenance and architecture

Status: needs-triage
Isolated status: provenance inventory and independent authorship verified
Phase: PCI-09A
Parent: [50](../../pci-01r/issues/50-azure-foundation.md)
Blocked by: none within PCI-09A
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Independently preparable. Implementation or new tests before ticket 49 require the proposed exception and explicit assignment.

## Scope

Trace Azure code, views, metadata, rules, tests and dependency changes to the pinned upstream and Piarun revisions. Identify independently authored symbols and bridge boundaries.

## Evidence and tests

Review the nine changed paths and audit mixed SQL symbols, UI changes and test ownership. Prepare a reviewer-only source inventory and a separate writer input set.

## Acceptance

Every scoped file and package has a classification, source, disposition and limits. Mixed symbols stay unresolved until supported. New writer inputs contain no inherited expression. Existing ledger and notices are traceable.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.

## Comments

2026-12-30. Started in `ticket-50`. The [initial provenance record and limits](../foundation-start.md#01--provenance-and-contract-handoff)
and [requirements-only handoff](../foundation-requirements.md) are available for review. Mixed-symbol review remains open.

Isolated review reconciled all 228 tracked Azure/provider template paths and the nine mixed paths. Mixed symbols stay attributed
to the compatibility route pending per-collector disposition. The independently authored foundation and tests have separate
ledger entries and passed the import boundaries. See [foundation review](../foundation-review.md).
