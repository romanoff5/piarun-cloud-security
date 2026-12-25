# 63 — D-10: a logged error leaves no gap

Status: done
Phase: PCI-02A. Size: S. Blocked by: [01](01-provenance-governance.md).
Approval: A-03, A-05. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Some collectors log an error and return an empty list. The report then said "partial" as a whole, but showed the service as "not in use" and its rules as
evaluated. Found on 2026-12-25 while testing [13](13-d04-update-keeps-gaps.md); added under the approval "missing data must never silently become a successful
security assessment".

## Scope

- An error that is logged while a service is collected becomes a gap of this service, unless its collector recorded one.
- Shared code only. No file of Azure or Google Cloud is edited.

## Tests

- A refused listing for Azure and for Google Cloud; an error that is already explained; errors without a service.

## Acceptance

- The service and its rules are incomplete.

## Rollback

Revert the commit; nothing else depends on it.
