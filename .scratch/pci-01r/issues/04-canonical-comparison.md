# 04 — Canonical comparison of two results

Status: needs-triage
Phase: PCI-02. Size: M. Blocked by: [02](02-contract-test-harness.md), [03](03-external-contracts.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Two implementations can be compared by meaning.

## Scope

- Records for resources, findings, items and gaps as defined in the [readiness document](../../../docs/pci/PCI-01/PCI-01-REGRESSION-READINESS.md#canonical-comparison).
- Item keys from content, never from list positions.
- Three classes of difference: approved, defect in the old product, defect in the new one.

## Tests

- Reordered input gives no difference.
- A missing resource, a lower level, and unknown becoming passed always fail.

## Acceptance

- The comparison works on saved results only and needs no provider code.

## Rollback

Revert the commit; nothing else depends on it.
