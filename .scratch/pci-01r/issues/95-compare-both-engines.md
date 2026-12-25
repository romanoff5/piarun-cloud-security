# 95 — Compare both engines

Status: needs-triage
Phase: PCI-04. Size: M. Blocked by: [94](94-bridge-and-package.md). Session: any.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Every difference between the engines is known, and repaired or approved.

## Scope

- A tool that lets both engines judge the same collected data and compares the results in the [canonical form](04-canonical-comparison.md).
- All 769 rule files of the seven providers, with synthetic data: careful, everything wrong, without access, missing values, turned order.
- For rules without a rule case, data generated from the paths of the rule, so that each condition is met and not met at least once.
- A list of differences: rule, item, both outcomes, reason, source, decision.

## Tests

- A deliberate difference in each outcome is found.
- The number of rules that were really decided is reported; a rule without data is not a match.

## Acceptance

- No open difference. Fewer insecure items only with the approval of the owner.
- The comparison is a gate in CI until ticket 100.

## Inherited lines

None.

## Rollback

Revert the commit; the gate goes with it.
