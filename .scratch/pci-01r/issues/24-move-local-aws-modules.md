# 24 — Move local AWS modules to the new runtime

Status: needs-triage
Phase: PCI-05. Size: L. Blocked by: [22](22-provider-runtime.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-26](../../pci-05/spec.md) (E-47):** 156 own files with 16,652 lines; 93 import inherited modules. **They are moved, not rewritten:** imports and path change, nothing else. This replaces the numbers 89, 50 and 251 below. Where this ticket says otherwise, the plan applies, also for the way back.

## Goal

The 89 local modules with inherited imports lose them; the 50 others move as they are.

## Scope

- Batches of at most ten modules, each with its own commit and ledger entries.
- Check of the 251 upstream lines that these modules still contain.

Not in scope: new features in these modules.

## Tests

- The present tests of each module pass before and after.

## Acceptance

- No local module imports inherited code.
- Inventory and gaps are the same.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.
