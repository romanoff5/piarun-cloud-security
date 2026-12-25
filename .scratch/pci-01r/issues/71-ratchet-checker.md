# 71 — Architecture ratchet: checker and baseline

Status: ready-for-agent
Phase: PCI-03, first ticket. Size: M. Blocked by: nothing.
Approval: the owner, 2026-12-25 (E-28). See the [proposal](../../../docs/pci/PCI-02/ARCHITECTURE-RATCHET.md).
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

## Comments

2026-12-25: The baseline has no hashes. A hash of the syntax tree differs between Python 3.11 and 3.14, and a stored hash would have to change with every edit of old code. Moved code is
recognized by its text in the earlier commit instead. Renamed files are followed with Git. Numbers against the inventory: cyclomatic complexity 205 instead of 463, because `mccabe` does not
count `assert`, `and`, `or` and comprehensions; nesting 86 instead of 83, because `match` and `try` with `except*` count. All others are equal.
