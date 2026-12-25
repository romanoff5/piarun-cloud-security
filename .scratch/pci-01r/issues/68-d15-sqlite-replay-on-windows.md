# 68 — D-15: an SQLite report cannot be evaluated again on Windows

Status: done
Phase: PCI-02A. Size: S. Blocked by: [01](01-provenance-governance.md).
Approval: A-03, A-05. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The reader of SQLite reports kept the file open. Windows then refuses to replace it, so `--local --result-format sqlite` ended with exit code 109 since the atomic
writing of [14](14-d03-atomic-results.md). The earlier report stayed intact. Found on 2026-12-25 with the history cases of
[09](09-failure-order-history-cases.md). It is a defect of the repair itself.

## Scope

- The reader closes the file. The restricted decoder for report values is unchanged.

## Tests

- Two evaluations of an SQLite report in a row, and moving a file after reading it.

## Acceptance

- Exit code 0 on Windows and Linux.

## Rollback

Revert the commit; nothing else depends on it.
