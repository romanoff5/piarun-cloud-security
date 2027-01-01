# Requirements for a rule about inline policies that allow everything

X-113 in the [disagreements](../../docs/pci/PCI-02/DISAGREEMENTS.md), [ticket 114](../pci-01r/issues/114-inline-policy-allows-everything.md), 2026-12-31. For the writer, with the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md) and [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md). The original project has no such rule. The specifier has read inherited rules; nothing here quotes or describes an inherited text.

## `iam-inline-policy-allows-full-privileges`

**Write** `description`, `rationale`, `remediation`, `references`, `dashboard_name` and `conditions`. The other fields are given.

| | |
|---|---|
| Argument 0 | `user`, `group` or `role`: the kind of identity that holds the policy. Every text has to read well with each of them |
| Item | One statement of an inline policy, `iam._ARG_0_s.id.inline_policies.id.PolicyDocument.Statement.id` |
| Insecure | All of these: `Effect` is `Allow`; the statement has an entry `Action`, and one of its elements is `*` or `*:*`; one element of `Resource` is `*`; and the statement `allowsEveryRequest` |
| Secure | One of these is not met. So a statement with `NotAction` instead of `Action` is secure here; it has a rule of its own |
| Unknown | One cannot be answered, and none makes it secure. Above all: `Resource` is absent, for example because the statement has `NotResource` |
| Level | danger, `D-TAKE` |
| What the text has to say | Who has the rights: the user; every member of the group; or whoever can assume the role, also a program or an AWS service. They control the account. The policy belongs to this one identity and is in no list of managed policies, so a review of that list does not show it |
| Limit | A few administrators need so much, and the rule does not know who they are. It sees no other policy that takes rights away: a `Deny`, a permissions boundary, a policy of the organization |
| Remediation | To be written. What has to be there before the policy goes, so that no work stops and somebody can still administer the account? How do administrators get their rights instead? **A role whose name begins with `AWSReservedSSO_` is made by IAM Identity Center:** it is changed in the permission set and not at the role |
| Source | https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html, https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_managed-vs-inline.html, https://docs.aws.amazon.com/singlesignon/latest/userguide/permissionsetsconcept.html |

`GUIDE` + `access_policies_job-functions.html` and `access_policies_manage-attach-detach.html`, with `GUIDE` for `https://docs.aws.amazon.com/IAM/latest/UserGuide/`, can help with the change.

## Changes after the check (2026-12-31)

1. **A fourth source**, because no other page names the prefix `AWSReservedSSO_`: https://docs.aws.amazon.com/singlesignon/latest/userguide/using-service-linked-roles.html. With the two pages that help, there are six references.
2. **The remediation has to say that the whole policy goes**, with its other statements, which can hold rights that are still needed.
3. The questions of the writer: a statement without `Condition` allows every request, a condition on MFA is no limit, and the collection makes a list of a single statement. The tests of the ticket show all three. `**`, `arn:aws:*` and rights that only several statements give together stay out, as in the rule for managed policies.
