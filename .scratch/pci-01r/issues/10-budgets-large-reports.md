# 10 — Budgets for speed, memory and large reports

Status: ready-for-agent
Phase: PCI-02. Size: S. Blocked by: [02](02-contract-test-harness.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A slow engine or viewer is noticed.

## Scope

- A repeatable measurement for 300, 1,500 and 6,000 synthetic resources: evaluation, writing, size, memory.
- The same sizes in the browser: opening, search, one finding with all items. This was never measured.

Not in scope: optimisation.

## Tests

- Three runs each; the budget is well above the median, so that CI does not fail by chance.

## Acceptance

- Baseline is recorded with computer, versions and spread.
- A deliberate slowdown fails the budget.

## Rollback

Revert the commit; nothing else depends on it.
