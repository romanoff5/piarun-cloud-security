# 114 — AWS: an inline policy that allows everything has no finding

Status: done
Phase: PCI-06. Size: S. Blocked by: nothing; [33](33-rules-iam-kms.md) is done.
Approval: owner, 2026-12-31 (E-87), [the proposal](#proposal), and 37 lines instead of 34 in the line gate. Done on 2026-12-31.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## What is wrong today

[X-113](../../../docs/pci/PCI-02/DISAGREEMENTS.md), a possible false clean result.

- `iam-managed-policy-allows-full-privileges` looks at managed policies only.
- `iam-inline-policy-for-role` leaves out a statement whose `Action` has the element `*` or `*:*`.
- So an inline policy of a user, group or role that allows every action on every resource is seen only by the rules that report the existence of any inline policy, with level "warning".

## Proposal

| | |
|---|---|
| Rule | One new rule file, `iam-inline-policy-allows-full-privileges.json`, with one argument: `user`, `group` or `role`. Three IDs: `iam-inline-user-policy-allows-full-privileges`, and the same with `group` and `role` |
| Outcomes | Those of the rule for managed policies, see the [requirement](../../pci-06/inline-full-privileges-requirement.md) |
| Level | danger, `D-TAKE`, as for managed policies |
| Rulesets | On in `default` and `detailed`. `cis-1.2.0` and our own profiles stay as they are |
| **Effect** | **Accounts can have new findings of level "danger".** No finding goes away, no other ID changes, saved exceptions stay. No new permission |
| Line gate | Up to 34 lines that Git also finds upstream, **32 measured** with a file without texts and conditions: PCI-06 from 6,854 to 6,886, all from 47,851 to 47,883. **With the finished file it was 37** (6,891 and 47,888), which the owner allowed afterwards. In the first measurement, two were `display_path` and `path` in the rule file, the others were the three entries (`args`, `enabled`, `level`, brackets) in each of the two rulesets. None is a condition or a text. E-78 allowed the same for one rule only, so this needs a word of its own |

## Service-linked roles

The rule for managed policies leaves out the AWS managed policies of these roles, because every account has them in its list. An inline policy is found only at a role that exists in the account, so this reason does not hold here.
AWS says that a service defines the permissions of its role, and that a customer cannot change them ([page](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_create-service-linked-role.html), read on 2026-12-31). It does not say that such a role never has an inline policy, and no page that was read names one that allows everything. **No exception:** it would hide a statement that gives the whole account away.

## Tests

- `tests/contract/test_aws_iam_inline_full_privileges.py`: insecure, secure and unknown for user, group and role; they fail before the change.
- A case of the synthetic accounts, with one user, group and role that have such a policy.
- The comparison of the rules, with the new rule as an approved difference.

## Acceptance

- Each statement of an inline policy that allows every action on every resource, without a condition about the request, has one finding of level "danger".
- No other rule changes its outcome.
- X-113 is marked as repaired.

## Result

The [writer](../../pci-06/inline-full-privileges-notes.md) made the rule file, and it went in unchanged. Tests, comparison and records are in the [progress log](../../../MODERNIZATION_PROGRESS.md). An independent review was not made, and the CI on GitHub runs after the next push.

## Rollback

Revert the commit. The three IDs disappear; saved exceptions for them have no effect then.
