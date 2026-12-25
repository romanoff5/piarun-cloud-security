# 17 — D-05: identity of items in lists

Status: ready-for-agent
Phase: PCI-02A. Size: M. Blocked by: [01](01-provenance-governance.md), [15](15-d06-stable-order.md).
Approval: A-03. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Comparison and exceptions follow the object, not its position ([D-05](../../../docs/pci/PCI-01/PCI-01-CURRENT-ARCHITECTURE.md#data-integrity)).

## Scope

- An additional content key for items whose path contains a list position.
- Comparison uses the key when both reports have it, and the path otherwise.
- New exceptions store the key as well. An old exception that points to a list position still works and is reported as uncertain.
- Exports get a second fingerprint under a new version name; the present one is unchanged.

Not in scope: change of existing paths, IDs or fingerprints.

## Tests

- Reordered list, inserted element, two equal elements, old report against new report, old exception file.

## Acceptance

- The probe gives no new and no resolved item, and the exception hides port 22 only.

## Rollback

Revert the commit; nothing else depends on it.
