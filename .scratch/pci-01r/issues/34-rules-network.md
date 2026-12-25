# 34 — AWS rules: network services

Status: needs-triage
Phase: PCI-06. Size: L. Blocked by: [32](32-rule-list-and-texts.md), [26](26-aws-collectors-network.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

47 inherited rule files get independent conditions and texts.

## Scope

- 38 are enabled by default, 9 are not.
- Batches of about ten rules, one commit each. IDs stay.

Not in scope: new coverage.

## Tests

- The rule cases of PCI-02, extended to rules that are not enabled by default.
- Canonical comparison with the inherited rule.

## Acceptance

- No inherited condition or text is left.
- Every changed judgement is listed and approved.

## Rollback

Select the former ruleset version.
