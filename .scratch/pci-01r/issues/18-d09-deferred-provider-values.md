# 18 — D-09: diagnostic values of a deferred provider

Status: ready-for-agent
Phase: PCI-02A. Size: S. Blocked by: [01](01-provenance-governance.md).
Approval: A-03, A-06. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A deferred provider keeps only the evidence that today's rules allow. Details are with the owner and are not written here.

## Scope

- Bring one collector in line with the evidence rules of `AGENTS.md` and with the treatment that AWS already has.
- Update the preservation record for exactly this change.

Not in scope: sDK or other changes of this provider.

## Tests

- Synthetic planted values do not appear in results, report, errors or exports.
- The finding still names the affected object and reason.

## Acceptance

- The rule still flags the same objects.

## Rollback

Revert the commit; nothing else depends on it.
