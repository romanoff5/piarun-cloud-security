# 08 — Independent rule cases: logging, configuration, messaging and certificates

Status: ready-for-agent
Phase: PCI-02. Size: M. Blocked by: [02](02-contract-test-harness.md), [04](04-canonical-comparison.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The 20 inherited rule files for these services that the default AWS ruleset enables have cases with independent expected results.

## Scope

- Services: CloudTrail, CloudWatch, Config, CloudFormation, SNS, SQS, SES, ACM.
- For each rule: insecure, secure, unknown, and not applicable where it exists.
- Expected results come from public AWS documentation and the written requirement of the rule, not from the output of the product. The ledger names the page.

Not in scope: changes of rules.

## Tests

- Each case fails when the condition of the rule is inverted.

## Acceptance

- 20 of 20 rule files are covered, or the ticket lists the missing ones with a reason.
- A disagreement with the product is a finding. It is not adjusted to the product.

## Rollback

Revert the commit; nothing else depends on it.
