# 02 — Contract test harness

Status: ready-for-agent
Phase: PCI-02. Size: M. Blocked by: [01](01-provenance-governance.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Tests describe behaviour and do not know module names of the scanner.

## Scope

- One adapter with few operations: collect from synthetic responses, evaluate, write results, read results, compare.
- The adapter for today's product. A second adapter for `piarun` comes later without a change in tests.
- Runs under the present offline guard.

Not in scope: changes in production code.

## Tests

- One existing case for each of AWS, Azure and Google Cloud is repeated through the harness.

## Acceptance

- No contract test imports `ScoutSuite`; only the adapter does, and a check enforces it.
- CI runs the tests in all four jobs.

## Rollback

Revert the commit; nothing else depends on it.
