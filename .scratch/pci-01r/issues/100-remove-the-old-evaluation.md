# 100 — Remove the old evaluation

Status: needs-triage
Phase: PCI-04. Size: M. Blocked by: [99](99-new-engine-is-the-default.md), confirmation of the owner (decision C). Session: any.
Approval: open; the owner reviews the [plan](../../pci-04/spec.md) first.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The inherited evaluation is gone.

## Scope

- Delete `conditions.py`, `condition_values.py`, `processingengine.py`, `undetermined.py`, the option and the comparison gate.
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
