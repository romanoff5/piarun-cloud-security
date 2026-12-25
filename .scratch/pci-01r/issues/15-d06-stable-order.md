# 15 — D-06: order of collected lists depends on timing

Status: ready-for-agent
Phase: PCI-02A. Size: S. Blocked by: [01](01-provenance-governance.md).
Approval: A-03. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The same account gives the same order ([D-06](../../../docs/pci/PCI-01/PCI-01-CURRENT-ARCHITECTURE.md#data-integrity)).

## Scope

- `map_concurrently` returns results in the order of its input, without the failed ones.

## Tests

- Workers that finish in another order; failures in between; empty input; cancellation.

## Acceptance

- Two runs with different timing give equal results files, except for times.

## Rollback

Revert the commit; nothing else depends on it.
