# 83 — Review of the local modules without inherited imports

Status: done
Phase: PCI-03. Size: M. Blocked by: nothing.
Approval: the owner started PCI-03 on 2026-12-25 (E-28). Specification: [PCI-03](../../pci-03/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The charter asks to keep independent components. 50 local modules import nothing inherited. It is known for each one whether it can move to `piarun` as it is.

## Scope

- List: `local_modules_without_inherited_imports_list` in [PCI-01-METRICS.json](../../../docs/pci/PCI-01/PCI-01-METRICS.json).
- For each module: points 1 to 5 of the [independence standard](../../../docs/pci/PCI-01/PCI-01-ROADMAP.md#independence-standard), the part of `piarun` it belongs to, its size against the
  ratchet, and one result: keep, keep after changes, write anew, or retire.
- Not in scope: moving anything.

## Tests

- A script checks that every module of the list has one result with a reason.

## Acceptance

- The table is in `docs/pci/PCI-03/LOCAL-MODULES.md`. PCI-04 to PCI-08 name the modules they take over from it.

- Done on 2026-12-25: 4 keep, 30 keep after changes, 3 write anew, 13 retire. `tests/test_pci_local_modules.py` checks that the table is complete.

## Rollback

Revert the commit; nothing else depends on it.
