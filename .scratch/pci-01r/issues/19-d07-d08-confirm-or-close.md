# 19 — D-07 and D-08: confirm or close

Status: ready-for-agent
Phase: PCI-02A. Size: S. Blocked by: [01](01-provenance-governance.md).
Approval: A-03. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Two suspicions from reading the code are settled ([D-07, D-08](../../../docs/pci/PCI-01/PCI-01-CURRENT-ARCHITECTURE.md#data-integrity)).

## Scope

- D-07: effect of the default partition with `--local`.
- D-08: explicit UTF-8 for rules, templates and results, if a fault can be shown.

## Tests

- A saved report of a provider without partition; text outside of ASCII on Windows and Linux.

## Acceptance

- Each has a failing test and a repair, or a note why it is closed.

## Rollback

Revert the commit; nothing else depends on it.
