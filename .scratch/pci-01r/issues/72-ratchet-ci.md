# 72 — Architecture ratchet: CI gate

Status: ready-for-agent
Phase: PCI-03. Size: S. Blocked by: [71](71-ratchet-checker.md).
Approval: the owner, 2026-12-25 (E-28). See the [proposal](../../../docs/pci/PCI-02/ARCHITECTURE-RATCHET.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A violation cannot reach `main` unnoticed.

## Scope

- A step in the lint gate of the offline CI, in all four jobs. No new job and no paid service.
- CI compares the baseline with the one of the previous commit on `main`. Higher or additional values fail, unless an exception names them.
- Exceptions as a data file: path, symbol, metric, reason, alternatives, approval, ticket, expiry date.

## Tests

- A deliberate violation, a loosened baseline, an exception without a field and an expired exception each fail with a message that names file, symbol and metric.
- A shallow checkout without the earlier commit fails; it does not pass silently.

## Acceptance

- Every gate that exists today still runs. The CI gets less than 15 seconds slower.
- AGENTS.md and the documentation say from which commit on the gate exists.

## Rollback

Revert the commit; nothing else depends on it.
