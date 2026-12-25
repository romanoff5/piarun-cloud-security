# 77 — Import boundaries of the new package

Status: done
Phase: PCI-03. Size: S. Blocked by: nothing.
Approval: the owner started PCI-03 on 2026-12-25 (E-28). Specification: [PCI-03](../../pci-03/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

New code cannot depend on inherited code, and its parts cannot depend on each other in circles.

## Scope

- `tools/pci_boundaries.py`: `piarun` never imports `ScoutSuite`, `tools` or `tests`; only `piarun.providers` uses cloud SDKs; the directions of [ADR 1](../../../docs/adr/0001-separate-package-with-a-bridge.md); no dynamic imports.
- Only `ScoutSuite/bridge/` may import `piarun`.
- The part of ticket [73](73-ratchet-javascript.md) about dependency direction is done here.

## Tests

- `tests/test_pci_boundaries.py`: allowed imports, a deliberate violation of each rule, relative imports, imports inside of functions, and the repository itself.

## Acceptance

- The check runs in every CI job, before the first file of `piarun` exists.

## Rollback

Revert the commit; nothing else depends on it.
