# 73 — Architecture ratchet: JavaScript functions and dependency direction

Status: needs-triage
Phase: PCI-07, before the new viewer. Size: M. Blocked by: [72](72-ratchet-ci.md).
Approval: open. See the [proposal](../../../docs/pci/PCI-02/ARCHITECTURE-RATCHET.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The limits also hold for functions of the new viewer, and `piarun` does not import inherited code.

## Scope

- Function length, complexity and parameters for JavaScript, with a maintained parser that passes the review of license and advisories. Without such a parser the ticket ends with
  "not measured", and nothing is claimed.
- Import rules: `piarun` never imports `ScoutSuite`; SDKs only in adapters; no cycles. Together with the import checks of PCI-03.
- Not in scope: inherited scripts beyond their baseline, bundled libraries.

## Tests

- The pairs of ticket 71 for JavaScript.
- A forbidden import, also inside a function and through `importlib`, fails.

## Acceptance

- Definitions for JavaScript are documented next to those for Python.

## Rollback

Revert the commit; nothing else depends on it.
