# 31 — AWS service catalogue and switch

Status: needs-triage
Phase: PCI-05. Size: M. Blocked by: [30](30-aws-preprocessing.md), [28](28-aws-collectors-logging.md), [29](29-aws-collectors-messaging-compute.md), [24](24-move-local-aws-modules.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-26](../../pci-05/spec.md) (E-47):** 757 of 1,251 lines of the service list and `metadata.json` are inherited. Where this ticket says otherwise, the plan applies, also for the way back.

## Goal

The new adapter becomes the default.

## Scope

- Service list, metadata, preflight and the read-only policy from one declaration.
- Both adapters side by side over all synthetic accounts.

Not in scope: a scan of a real account. It needs separate approval.

## Tests

- Complete comparison; policy actions before and after.

## Acceptance

- The policy did not grow.
- Adding a service needs clearly fewer than the 47 files of today; the number is recorded.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.
