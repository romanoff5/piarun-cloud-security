# 12 — D-01: a failing child collector is lost

Status: ready-for-agent
Phase: PCI-02A. Size: S. Blocked by: [01](01-provenance-governance.md).
Approval: A-03. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A child collector that fails while it is created leaves an error and a collection gap ([D-01](../../../docs/pci/PCI-01/PCI-01-CURRENT-ARCHITECTURE.md#data-integrity)).

## Scope

- Read the result of every task that `providers/base/resources/base.py` starts.
- Record error and gap with the service, and keep the results of the other children.

Not in scope: restructuring of the resource classes.

## Tests

- Failure on creation, while running, on update of the parent, and on cancellation.
- All providers still import and their present tests pass.

## Acceptance

- The probe that gave `success` now gives `partial` and names the service.
- With `--strict-completeness` the exit code is 201.

## Rollback

Revert the commit; nothing else depends on it.
