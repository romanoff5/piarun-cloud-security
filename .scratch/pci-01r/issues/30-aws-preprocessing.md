# 30 — AWS enrichment steps

Status: needs-triage
Phase: PCI-05. Size: L. Blocked by: [25](25-aws-collectors-iam-kms.md), [26](26-aws-collectors-network.md), [27](27-aws-collectors-storage-databases.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-26](../../pci-05/spec.md) (E-47):** 767 of 981 lines of `provider.py` are inherited. Attack paths, relationship graph and coverage matrix are own code: they move. Where this ticket says otherwise, the plan applies, also for the way back.

## Goal

Named steps replace the class that joins services in a fixed order.

## Scope

- `aws/provider.py`, 913 lines, 805 of them inherited. One step for each topic with declared inputs.
- Move attack paths, relationship graph and coverage matrix (C13).

## Tests

- Each step with complete, incomplete and missing inputs.
- The golden data of the attack paths stays equal.

## Acceptance

- A step with a missing input reports a gap and does not stop the scan.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.
