# 33 — AWS rules: IAM and KMS

Status: needs-triage
Phase: PCI-06. Size: L. Blocked by: [32](32-rule-list-and-texts.md), [25](25-aws-collectors-iam-kms.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

42 inherited rule files get independent conditions and texts.

## Scope

- 30 are enabled by default, 12 are not.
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
