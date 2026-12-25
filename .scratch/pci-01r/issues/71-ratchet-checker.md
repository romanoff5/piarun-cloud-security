# 71 — Architecture ratchet: checker and baseline

Status: needs-triage
Phase: PCI-03, first ticket. Size: M. Blocked by: approval of the proposal.
Approval: open. See the [proposal](../../../docs/pci/PCI-02/ARCHITECTURE-RATCHET.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

New code keeps the limits of AGENTS.md, and old code does not get worse. A command shows it locally in a few seconds.

## Scope

- `tools/architecture_ratchet.py`: file, function and class length, cyclomatic and cognitive complexity, nesting and parameters of Python; file length of JavaScript, CSS, HTML,
  PowerShell and shell. Definitions stand in one document, with an example for each.
- Commands: `check` (default, never writes), `update` (explicit; writes only lower values), `list` (violations and exclusions).
- Baseline as a sorted JSON file: file, symbol, metric, value, hash of the content.
- Not in scope: repair of existing violations.

## Tests

- One pair for each metric: exactly at the limit, and one above.
- New violation; worse violation; better violation; new symbol in a bad file; renamed file; moved function with the same and with changed content; deleted file; syntax error; file without
  a final line break; decorated, nested and asynchronous functions.
- `check` leaves the baseline untouched, byte for byte.
- Cyclomatic complexity equals `mccabe` for every function of the repository.

## Acceptance

- The checker itself keeps all limits.
- Two runs give the same baseline on Windows and Linux.
- The numbers are compared with the inventory, and differences are explained.

## Rollback

Revert the commit; nothing else depends on it.
