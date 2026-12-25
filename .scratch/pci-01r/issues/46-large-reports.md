# 46 — Large reports

Status: needs-triage
Phase: PCI-07. Size: M. Blocked by: [42](42-resource-renderer.md), [43](43-finding-pages.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Reports with 6,000 resources stay usable, and nothing is cut.

## Scope

- Paged lists, loading in parts, less repetition: evidence cards and observations are more than 80% of a results file today.

Not in scope: removal of evidence to save space.

## Tests

- The budgets of PCI-02 for 1,500 and 6,000 resources, in the browser too.

## Acceptance

- Search and counts always cover all items, not only the visible page.

## Rollback

Revert the commit; nothing else depends on it.
