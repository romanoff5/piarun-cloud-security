# 09 — Failure, order and history cases

Status: ready-for-agent
Phase: PCI-02. Size: M. Blocked by: [02](02-contract-test-harness.md), [03](03-external-contracts.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Behaviour outside the normal path is covered.

## Scope

- Denied, throttled, partial page, malformed value, failing collector, failing writer, cancelled run.
- The same input in another order.
- Reports of schema 0 and 1, JavaScript and SQLite, with exceptions.
- `--update` and `--local`, which have no test today.

## Tests

- Cases for a confirmed defect are added with its repair in PCI-02A; until then the ticket lists them as missing.

## Acceptance

- No failure is reported as success, except for listed open defects.

## Rollback

Revert the commit; nothing else depends on it.
