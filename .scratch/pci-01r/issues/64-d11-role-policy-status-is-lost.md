# 64 — D-11: four role rules never finish

Status: done
Phase: PCI-02A. Size: S. Blocked by: [01](01-provenance-governance.md).
Approval: A-03, A-05. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The collector records whether the inline policies of a role were read, but the role in the report did not contain this status. Four rules need it. They stayed
incomplete for every role without inline policies, also when all data was there. Found on 2026-12-25 by the independent cases of
[05](05-rule-cases-iam-kms.md); added under the approval "explicit incomplete outcomes for missing assessment data", which only helps if complete data is recognized.

## Scope

- `inline_policy_collection_status` in the role record: one additional field, no new request, no new permission, no changed rule.

## Tests

- A role whose list of inline policies was read and is empty, and a role whose list was refused.

## Acceptance

- The first is clean, the second is unknown.

## Rollback

Revert the commit; nothing else depends on it.
