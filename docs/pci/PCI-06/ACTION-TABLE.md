# Table of AWS actions

`piarun/rules/data/aws-actions.json`, for [ticket 109](../../../.scratch/pci-01r/issues/109-wildcards-of-actions.md) (E-83). It says which actions AWS has and for which types of resources, so that a pattern such as `s3:*Object` can be read as the actions that it means.

- **Only Amazon S3 is in it.** The rules for IAM, SES, SNS and SQS ask for full names, and the operators compare those exactly. A service comes in when a rule asks about it with a pattern.
- **Source:** the [service reference](https://docs.aws.amazon.com/service-authorization/latest/reference/service-reference.html), read on 2026-12-30: 183 actions. Facts only, no text of AWS. The scanner never asks for this page.
- **Read by the operators** `containAction`, `containAtLeastOneAction`, `containEveryAction` and `containActionBesides` of the [rule format](../RULE-FORMAT.md), if the texts of the two patterns alone do not decide. If the file is missing, such a question is unknown and the check incomplete.

| A pattern in an open statement | Finding |
|---|---|
| fits actions that AWS has, such as `s3:*Object` | That of each kind among them, and `s3-bucket-world-policy-other` for all others |
| fits no action that AWS has, such as `s3:GetNothing` or `s3:*Nothing` | `Get` if everything that it can mean begins with `Get`, else `s3-bucket-world-policy-other`. AWS may add such an action |
| fits every action, such as `s3:?*` | `s3-bucket-world-policy-star` only |

**If the table is old**, a new action is a name that AWS "does not have": its full name still gets a finding. A pattern that fits known actions and a new one gets the findings of the known ones only, until the table is renewed.

## Renewal

By 2027-06-30 at the latest, and when AWS announces new actions of Amazon S3.

1. Open the address in the field `source`, and write names and types of resources into the table, with the date of the day.
2. Calculate SHA-256 of the page itself, not of the table: one line `Name:type,type` for each action, types and lines sorted, joined by a line feed. Put it into `PUBLISHED` in `tests/contract/test_aws_action_table.py`.
3. The tests then name what is missing in the [table of the other actions](S3-OTHER-ACTIONS.md). What a new action opens is written down there. The rule itself has no list.
