# 13 — D-04: `--update` drops collection gaps

Status: ready-for-agent
Phase: PCI-02A. Size: S. Blocked by: [01](01-provenance-governance.md).
Approval: A-03. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A service that is taken over from an earlier report keeps its gaps and its status ([D-04](../../../docs/pci/PCI-01/PCI-01-CURRENT-ARCHITECTURE.md#data-integrity)).

## Scope

- Take over the gaps and coverage information of the services that are not scanned again.
- Mark in the results which services come from the earlier run, as an additional field.

## Tests

- Two runs for AWS and for Azure: first with a denied service, then `--update` with another one.
- An older report without gap information counts as unknown, not as complete.

## Acceptance

- The denied service stays "incomplete" with its reason.
- Schema 1 stays readable by the present viewer.

## Rollback

Revert the commit; nothing else depends on it.
