# 69 — D-16: known network ranges are read again for every grant

Status: done
Phase: PCI-02A. Size: S. Blocked by: [01](01-provenance-governance.md).
Approval: A-03, A-05. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Two rules compare every grant of a security group with about 5,700 published ranges, and read each range again every time. The repair of
[16](16-d02-missing-values.md) evaluates a condition a second time and so made this almost twice as slow. Found on 2026-12-25 with the measurement of
[10](10-budgets-large-reports.md): 300 resources took 4.5 s before PCI-02A, 7.9 s with it, and 1.0 s with this repair.

## Scope

- Each range is read once, and the answer for a network is remembered. Same results, same errors.
- Not in scope: copies made while the engine walks through the data, which are now the largest part.

## Tests

- Networks inside and outside, IPv4 and IPv6, unusable values, and the number of ranges that are read.

## Acceptance

- The number of reads grows with the ranges plus the networks, not with their product. The rule cases show no difference.

## Rollback

Revert the commit; nothing else depends on it.
