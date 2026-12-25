# 16 — D-02: missing values count as clean

Status: ready-for-agent
Phase: PCI-02A. Size: M. Blocked by: [01](01-provenance-governance.md).
Approval: A-03, A-05, A-06. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A comparison without a value gives "unknown" instead of a clean result ([D-02](../../../docs/pci/PCI-01/PCI-01-CURRENT-ARCHITECTURE.md#data-integrity)).

## Scope

- In the shared engine: when a condition compares a value that is absent or has the wrong type, mark the item as not evaluated and the finding as incomplete.
- Conditions that ask for absence (`null`, `withoutKey`, `empty` and similar) keep their meaning. The ticket lists every operator with its treatment.
- Rule files of Azure and Google Cloud are not edited.

Not in scope: evidence policies for other providers.

## Tests

- Insecure, secure, missing and malformed value for each operator.
- All rules of all providers over the present fixtures: every changed result is listed.

## Acceptance

- The four Azure probes give flagged, passed, incomplete, incomplete.
- Results of the default AWS ruleset do not change.

## Rollback

Revert the commit; nothing else depends on it.
