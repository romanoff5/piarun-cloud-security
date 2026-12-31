# Requirements for any other action of Amazon S3

[Ticket 109](../pci-01r/issues/109-wildcards-of-actions.md), decided by the owner on 2026-12-30 (E-84, question 2). For the writer, with the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md) and [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md). It changes `s3-bucket-world-policy-other` of [ticket 111](several-kinds-requirement.md).

**Write** `conditions`, `rationale` where it is not true any more, and `remediation` only if it has to change. `description` and `dashboard_name` stay unless they are wrong. All other fields are given.

| | Until now | From now on |
|---|---|---|
| Insecure | The statement allows one of 18 named actions for everyone, whatever else it allows | The statement allows **any** action of Amazon S3 for everyone that is none of the kinds `Get`, `List`, `Put` and `Delete`, whatever else it allows |
| Secure | A statement for every action of Amazon S3, which has a rule of its own | The same |

The list of 18 goes. RULE-FORMAT.md has an operator for "something besides". Principal, `Effect`, unknown, capitals and `NotAction` stay as they are.

## What is new among the flagged statements

The text has to be true for these too:

1. **An action that AWS names for something else than buckets and objects**, such as `CreateJob` or `CreateAccessPoint`. The [reference](https://docs.aws.amazon.com/service-authorization/latest/reference/list_amazons3.html) names the types of resources. In a bucket policy it opens nothing today.
2. **A name that AWS does not have**, for example a wrong spelling. It opens nothing today, but AWS can add an action with this name. S3 Block Public Access [calls a bucket public](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html) for such a statement, and AWS advises to remove it.
3. A pattern such as `s3:*Restore*` for several of all these.

So the reader has to learn that a finding does not prove that something is open today, and why the action should go all the same. The level stays "danger" with the reason `D-OPEN`, because the rule cannot know which of the actions the reader has, and most of those that a bucket policy can concern do open something.

**Keep the length:** the rationale has 616 characters now and may have about 700 at most, in three sentences. What the first requirement asks for stays in: the four kinds have findings of their own, an example with its precondition, and that S3 Block Public Access and a `Deny` elsewhere are not checked. The remark that AWS does not confirm some actions for outsiders can be joined with points 1 and 2.

## Outcomes to check

| Statement for everyone | Reported by this rule |
|---|---|
| `s3:RestoreObject`; `s3:GetObject` with `s3:RestoreObject`; `s3:*Object` | yes |
| `s3:CreateJob`; `s3:CreateBucket`; `s3:RestoreNothing` | yes |
| `NotAction` with `s3:Get*`, `s3:List*`, `s3:Put*`, `s3:Delete*` | yes |
| `s3:GetObject`; `s3:GetNothing`; `s3:Get*` | no |
| `s3:*`; `s3:?*`; `*`; `NotAction` with `iam:*` | no: every action |
| `NotAction` with `s3:*`; `sns:Publish` | no |
