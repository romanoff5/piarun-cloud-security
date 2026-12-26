# 100 — Remove the old evaluation

Status: needs-triage
Phase: PCI-04. Size: M. Blocked by: [99](99-new-engine-is-the-default.md), confirmation of the owner (decision C). Session: any.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The inherited evaluation is gone.

## Scope

- Delete `conditions.py`, `condition_values.py`, `processingengine.py`, `undetermined.py`, the option and the comparison gate.
- `finding_cards.py`, `finding_confidence.py`, `rule_evidence.py` and `core/evidence/` are own code and stay (E-47). Only the walk for the inherited engine goes.
- Four other modules import from the engine: base and helpers of the AWS facades, the Kubernetes provider, `public_policy.py`. They get what they need from `piarun.rules` over the bridge.
- Retire inherited tests with a proof of equal strength for each.

## Tests

- `tools/compare_test_strength.py` ends with 0 for each retired test.
- Reports equal before and after.

## Acceptance

- Nothing imports the deleted files. The record of inherited lines is lowered in the same commit.

## Inherited lines

PCI-04: 1,156 to 789.

## Rollback

Revert the commit. The returned lines need an approved entry in `rollbacks`.
