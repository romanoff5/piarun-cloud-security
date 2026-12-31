# 110 — AWS: seven S3 actions whose use in a bucket policy is not confirmed

Status: needs-info
Phase: PCI-06. Size: S. Blocked by: evidence from AWS, or a test that the owner approves.
Approval: none for the work. Asked for by the owner on 2026-12-30 (E-78).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## What is open

`s3-bucket-world-policy-other` reports 18 actions. For seven of them no page of AWS that was read says or shows that a bucket policy can allow them, and none says clearly that it cannot: `AllowVendedLogDeliveryForResource`, `InitiateReplication`, `PauseReplication`, `ReplicateObjectAnnotation`, `TagResource`, `UntagResource`, `UpdateBucketMetadataAnnotationTableConfiguration`. The [table](../../../docs/pci/PCI-06/S3-OTHER-ACTIONS.md) names the pages.

Until this is settled, the rule reports them, and its text says that it is not confirmed that others get through. **A finding with only such an action can be a false positive.** To leave them out would be a silent pass, although the statement is open. S3 Block Public Access judges in the same direction: it calls a bucket public even for an open action that AWS does not have yet.

## Goal

A status for each of the seven: possible, not possible, or still unknown, with the source.

## Ways, in this order

1. The words of AWS: for `InitiateReplication` and `PauseReplication`, the reference says that they can only be used in statements of IAM policies. Does this include bucket policies? The pages of AWS FIS were read on 2026-12-30 and show an identity policy only.
2. A question to AWS, by the owner.
3. A test in a named, disposable account that is not for production. **It needs its own approval**, with the operations, Region, costs and cleanup ([AGENTS.md](../../../AGENTS.md)). Saving a bucket policy with one action at a time shows whether Amazon S3 accepts the name. **That does not prove that somebody else gets through;** for that a second account has to call the operation.

## Then

- Possible: the row in the table and the text of the rule change.
- Not possible: the action leaves the list, with a row in the disagreements. Accounts can lose findings.
- Unknown: the owner decides whether these actions get a level of their own.

## Tests

`tests/test_s3_open_actions.py` holds both groups, and compares them with the table and the rule file.

## Rollback

Revert the commit.
