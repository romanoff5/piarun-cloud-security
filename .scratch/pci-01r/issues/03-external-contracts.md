# 03 — Written description of the external contracts

Status: ready-for-agent
Phase: PCI-02. Size: M. Blocked by: [01](01-provenance-governance.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Users' interfaces are written down before anything behind them changes.

## Scope

- Results schema 0 and 1 in JavaScript and SQLite; exception files; identifiers and item paths; rule IDs; exports and fingerprints; flags; exit codes; file names.
- Written from generated files and command output, not from the code that produces them. The ledger names the observed files.

Not in scope: a new schema version.

## Tests

- A machine-readable check for schema 1 accepts generated reports and rejects damaged ones.

## Acceptance

- Each contract has an example and a statement about what may be added.
- Differences between description and product are reported, not hidden.

## Rollback

Revert the commit; nothing else depends on it.
