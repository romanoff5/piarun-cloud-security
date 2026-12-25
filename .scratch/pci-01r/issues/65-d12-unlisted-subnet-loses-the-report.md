# 65 — D-12: one refused list of subnets loses the whole report

Status: done
Phase: PCI-02A. Size: S. Blocked by: [01](01-provenance-governance.md).
Approval: A-03, A-05. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

When AWS refused `DescribeSubnets`, the step that connects instances with their subnets stopped, and the scan ended with exit code 105 and without a report. All
other evidence was lost. Found on 2026-12-25 by refusing each operation once in [09](09-failure-order-history-cases.md); added under the approval "explicit
incomplete outcomes for missing assessment data".

## Scope

- `_match_instances_and_subnets` in the AWS provider skips a subnet that is not in the report. No new request, permission or rule.

## Tests

- A refused list of subnets, and the normal case.

## Acceptance

- The report exists, the instance is in it, and the rules for subnets are incomplete.

## Rollback

Revert the commit; nothing else depends on it.
