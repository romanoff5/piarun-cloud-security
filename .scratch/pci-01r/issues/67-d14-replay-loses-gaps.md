# 67 — D-14: a report that is evaluated again loses its gaps

Status: done
Phase: PCI-02A. Size: S. Blocked by: [01](01-provenance-governance.md).
Approval: A-03, A-05. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

`--local` evaluates a saved report again. The gaps stayed in the list of gaps, but the rules did not look there: a rule that had been "incomplete" because AWS had
refused the list became "passed", and the service "passed" as well. A report of schema 0, which says nothing about gaps, was clean too. Found on 2026-12-25 with the
history cases of [09](09-failure-order-history-cases.md); added under the approval "missing data must never silently become a successful security assessment".

## Scope

- Rules look at the gaps of the saved report. The saved coverage matrix is kept and applied as in a new scan.
- A report without a status gets the gap `EarlierReportWithoutStatus`, as with `--update` ([13](13-d04-update-keeps-gaps.md)).
- Shared code only.

## Tests

- A refused list, missing evidence of one rule, a report of schema 0, both formats.

## Acceptance

- A complete comparison of the report before and after shows no difference for schema 1, and only the new gap for schema 0.

## Rollback

Revert the commit; nothing else depends on it.
