# Requirements for statements with actions of several kinds

[Ticket 111](../pci-01r/issues/111-s3-statements-of-several-kinds.md), decided by the owner on 2026-12-30 (E-79). For the writer, with the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md) and [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md). It changes `s3-bucket-world-policy-other`, which this project wrote for X-98 from [its requirement](other-actions-requirement.md). Everything there still applies, except the two rows below.

## `s3-bucket-world-policy-other`

**Write** `conditions`, and `rationale` and `remediation` where they are not true or not complete any more. `description` and `dashboard_name` stay, unless they are wrong. `references` change only if a new fact needs another page. All other fields are given.

| | Until now | From now on |
|---|---|---|
| Insecure | The statement allows an action of the list for everyone, and none of the kinds `Get`, `List`, `Put` and `Delete` | The statement allows an action of the list for everyone, **whatever else it allows** |
| Secure | Also if the statement has an action of one of the four kinds | A statement for **every** action of Amazon S3 is not reported here: it is one finding of a rule of its own. An action of the four kinds beside those of the list changes nothing |

What makes a statement one for every action is a question that the rule format has an operator for. Unknown, capitals, wildcards, `NotAction` and the list of 18 actions stay as they are.

## What the texts have to take into account

1. The same statement can now have up to four more findings, one for each of the kinds `Get`, `List`, `Put` and `Delete`. This finding speaks of the other actions only. The reader has to learn that, and that accepting one of these findings does not accept another.
2. Actions can now stand together with others that make them stronger. Say only what the pages support:
   - `BypassGovernanceRetention` has an effect together with the permission to delete a version or to change its retention, and only with Object Lock.
   - `AbortMultipartUpload` needs the key and the ID of the upload. A statement that also lets everyone list the uploads of the bucket shows both.
3. The remediation still has to be right if the statement is public on purpose for reading: then the reading can stay, and the other actions go out of the statement or into one of their own with a named principal.
4. Seven of the 18 actions are not confirmed for bucket policies. The texts go on saying so.

## Outcomes to check

| Statement for everyone | Reported by this rule |
|---|---|
| `s3:GetObject`, `s3:ReplicateObject`, `s3:BypassGovernanceRetention` | yes |
| `s3:*Object` | yes |
| `NotAction` with `s3:DeleteBucket` | yes |
| `NotAction` with all 18 actions | no |
| `s3:GetObject`, `s3:PutObject` | no |
| `s3:*`, `*`, `S3:*` with `s3:RestoreObject`, `NotAction` with `iam:*` | no |

## Changes after the review (2026-12-30)

1. The remediation asks for everyone who relies on the statement, for any of its actions, before anything is removed.
2. The rationale has about 700 characters at most. Point 2 above says what must not be claimed wrongly; it does not ask to name every combination.
