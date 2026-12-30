# 109 — AWS: patterns of actions mean the actions that AWS has

Status: needs-triage
Phase: PCI-06. Size: M. Blocked by: nothing. Waits for the owner's word; the approval of X-98 asked for this ticket only.
Approval: none for the work. Asked for by the owner on 2026-12-30 (E-78).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## What is wrong today

[X-99](../../../docs/pci/PCI-02/DISAGREEMENTS.md), found with X-98 and shown with synthetic policies. When a rule asks for a pattern such as `s3:Get*`, the engine asks whether some text could fit both patterns, and not whether AWS has such an action (`overlap` in `piarun/rules/policies.py`). It concerns every pattern with a wildcard before the part that tells the kind.

| Statement for everyone | Actions of AWS that it means | Reported today | Correct |
|---|---|---|---|
| `s3:*Replication` | `InitiateReplication`, `PauseReplication` | `Get`, `List`, `Put`, `Delete` | `s3-bucket-world-policy-other` |
| `s3:*MultipartUpload` | `AbortMultipartUpload` | the same four | `s3-bucket-world-policy-other` |
| `s3:*ToBucketOwner` | `ObjectOwnerOverrideToBucketOwner` | the same four | `s3-bucket-world-policy-other` |
| `s3:*Restore*`, `s3:??????eObject`, `*:RestoreObject` | `RestoreObject` and others | the same four | by the actions that they mean |
| `s3:*Object` | `GetObject`, `PutObject`, `DeleteObject` and others | the same four | without `List` |
| `s3:*Nothing`, `s3:GetNothing`, `s3:RestoreNothing` | none | the four, `Get`, and nothing | a finding that says that AWS has no such action today |

**An action that AWS does not have is no harmless one.** S3 Block Public Access calls a bucket public if an open statement names such an action, because AWS may add it later, and AWS advises to [remove it](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html). So "no finding" is not the goal.

No open statement with an action that exists was found that is missed for this reason. The finding has the wrong name, or there is one too many. An exception for one kind can hide it.

**Since [ticket 111](111-s3-statements-of-several-kinds.md) (E-79):** `s3-bucket-world-policy-other` reports the first five rows as well, because it is not silent any more beside the four kinds. It compares names of actions and not patterns, so this part is right. **What is left for S3 is to take the wrong findings of the four kinds away**, and the last row. "Reported today" shows the state before.

## Agreed with ticket 111

- One way to read patterns for all rules, in the shared operators of `piarun/rules/policies.py`. No rule file gets patterns of its own to leave a statement to another rule.
- Wrong classifications are not kept for the sake of old results (E-79). Which findings change is still listed for the owner, because exceptions depend on rule IDs.
- A statement for every action stays one finding. Several patterns that cover every action only together, such as `s3:A*` to `s3:Z*`, do not count as every action today, and neither does `s3:?*`: they get the findings of the kinds and of the other actions. To be decided here, with the table of actions.
- `tests/test_s3_open_actions.py` compares the other actions with an answer that does not come from the operators. The four kinds get the same once the table is there.

## Rules concerned

- Patterns in `containAction`: `s3-bucket-world-policy-arg`, `ses-identity-world-policy`, `sns-topic-world-policy`, `sqs-queue-world-policy`, `iam-inline-policy-for-role`, `iam-managed-policy-for-role`. To be read one by one: a full name instead of a pattern has no such problem.
- Patterns in `containAtLeastOneAction` and `containEveryAction`: the three S3 rules for open policies.

## Goal

One way to read patterns for all AWS rules, written from the documentation of AWS, that tells apart:

1. the pattern fits an action that AWS has;
2. it fits none that applies;
3. the action exists, but not for the resource of the statement, such as `s3:RestoreObject` with the ARN of the bucket only;
4. the action matters for what the rule checks.

## Scope

- A table of the actions of the services that the rules ask about, with their resource types, as data of our own from the [service reference of AWS](https://docs.aws.amazon.com/service-authorization/latest/reference/service-reference.html): a date, a way to renew it, and a test for its age or a documented review. No request during a scan.
- What an action means that is newer than the table: it may not become a silent pass. The same for the list of 18 actions in `s3-bucket-world-policy-other`, which is written by hand; it is looked at again on 2027-06-30 at the latest.
- `Resource` and `NotResource` of a statement, for point 3.
- The order: metadata, then the operators with tests, then the rules one by one, with the comparison of [ticket 107](107-rule-reference.md).

Not in scope: Azure and GCP, a simulation of whole policies, new rules.

## Tests

- The table above, for S3, and the like for SES, SNS and SQS.
- Capitals, `?`, `NotAction` with patterns, unknown names, names newer than the table, the wrong kind of resource.
- The findings that exist stay where they are right.

## Acceptance

- Every changed finding is listed and approved by the owner, since exceptions depend on rule IDs.
- No dependency on Scout Suite, and none on its rule files.

## Rollback

Revert the commit of the operator; the rule files name operators only.
