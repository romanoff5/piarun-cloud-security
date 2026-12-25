# 70 — D-17: a large report does not open

Status: done
Phase: PCI-02A. Size: S. Blocked by: [01](01-provenance-governance.md).
Approval: A-03, A-05. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The viewer looked up its lists in a way that hands every element of the page to one function call. Chrome refuses that above about 123,000 elements. A report has
about 36 elements for each resource, so from roughly 3,400 resources on, the page stayed at "Please wait" for good. The results were complete, but nobody could read them.
Inherited; found on 2026-12-25 with the first browser measurement of a large report in [10](10-budgets-large-reports.md).

## Scope

- One helper replaces six copies of the lookup. Same elements, same order.
- Not in scope: a viewer that shows large lists in pages, which is part of PCI-07.

## Tests

- `tools/verify_report_budgets.py` opens a report of 6,000 resources, filters the findings and lists 1,000 items, in every Linux job of the CI.

## Acceptance

- The report opens. The browser checks of the smaller reports still pass.

## Rollback

Revert the commit; nothing else depends on it.
