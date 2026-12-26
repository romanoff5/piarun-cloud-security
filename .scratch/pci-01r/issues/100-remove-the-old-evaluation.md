# 100 — Remove the old evaluation

Status: done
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

## Result (2026-12-26)

Done together with ticket 101 in one commit, because the bridge got its ruleset from the classes that ticket 101 removes, and the tests used both. Decision C (first the owner uses the new default) was replaced by the owner (E-49).

| Acceptance | State |
|---|---|
| Nothing imports the deleted files | `conditions.py`, `condition_values.py`, `processingengine.py`, `undetermined.py`, `utils.py`, `evidence/walk.py`; also `network_ranges.py`, which only `conditions.py` used. The option `--engine`, the parameter `engine` and the gate of ticket 95 are gone |
| Test strength | No fault is noticed by an inherited test alone: [TEST-STRENGTH.md](../../../docs/pci/PCI-04/TEST-STRENGTH.md) |
| Reports equal before and after | 19 synthetic scans (AWS, Azure, Google Cloud; JSON, SQLite, saved, updated) and the evidence of 353 AWS rules and 1,035 findings are the same as at `4103175ce`. **One difference**, see below |
| Inherited lines | PCI-04: 1,151 to 0 with ticket 101 |

**Difference in reports.** API Gateway, DocumentDB and Step Functions had two rows in the coverage matrix if they were not scanned, one with the name for readers, and the summary said "not in use" for a service that nobody had looked at.
Now there is one row with the ID of the service, and it is "not assessed". `tests/test_scans_with_rules.py` has the case.

**Two faults of the new engine** came up when our own tests of the inherited engine asked the new one, and are [repaired](../../../docs/pci/PCI-04/ENGINE-DIFFERENCES.md#faults-of-the-new-side): `0.0.0.0/0` with its halves gave three items instead of one, and a gap without a reason in an old report ended the scan with 106.
The comparison of ticket 95 had seen neither.
