# 22 — Provider runtime

Status: needs-triage
Phase: PCI-05. Size: L. Blocked by: phase PCI-03.
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

An independent base for collectors replaces the five modules that most local AWS code needs.

## Scope

- Bounded concurrent work, throttling, paging, regions and partitions, stable identifiers.
- Every failure becomes a gap with service, region, operation and reason.
- Replaces what local modules use from `providers/utils.py`, `aws/facade/utils.py`, `aws/facade/basefacade.py`, `aws/resources/base.py` and `aws/resources/regions.py`.

## Tests

- Denial, throttling, partial pages, cancellation, empty regions, order.

## Acceptance

- No import of inherited code.
- Identifiers are equal to today's for the same input.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.
