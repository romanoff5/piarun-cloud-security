# 06 — Independent rule cases: network services

Status: ready-for-agent
Phase: PCI-02. Size: M. Blocked by: [02](02-contract-test-harness.md), [04](04-canonical-comparison.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The 38 inherited rule files for these services that the default AWS ruleset enables have cases with independent expected results.

## Scope

- Services: EC2, VPC, ELB, ELBv2, Route 53, CloudFront.
- For each rule: insecure, secure, unknown, and not applicable where it exists.
- Expected results come from public AWS documentation and the written requirement of the rule, not from the output of the product. The ledger names the page.

Not in scope: changes of rules.

## Tests

- Each case fails when the condition of the rule is inverted.

## Acceptance

- 38 of 38 rule files are covered, or the ticket lists the missing ones with a reason.
- A disagreement with the product is a finding. It is not adjusted to the product.

## Rollback

Revert the commit; nothing else depends on it.
