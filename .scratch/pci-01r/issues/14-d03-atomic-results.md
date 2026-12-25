# 14 — D-03: a failed write destroys results

Status: ready-for-agent
Phase: PCI-02A. Size: S. Blocked by: [01](01-provenance-governance.md).
Approval: A-03, A-04. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Results are written completely or not at all ([D-03](../../../docs/pci/PCI-01/PCI-01-CURRENT-ARCHITECTURE.md#data-integrity)).

## Scope

- Write to a temporary file in the same folder, check it, then replace the old file. The same for SQLite and the exceptions file.
- Report the failure to the caller.

Not in scope: a new format.

## Tests

- Value that cannot be serialized, full disk (simulated), existing earlier file, refused overwrite.
- Windows and Linux.

## Acceptance

- An earlier file is unchanged after a failure.
- The exit code follows approval A-04.

## Rollback

Revert the commit; nothing else depends on it.
