# 102 — D-26: other forms of a policy

Status: done
Phase: PCI-02A. Size: S. Blocked by: -.
Approval: the owner, 2026-12-26 (E-42).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

X-31 and X-32 in the [disagreements](../../../docs/pci/PCI-02/DISAGREEMENTS.md): a policy is judged by what it allows, not by whether its statement and its resource are written as a list.

## Result

- A managed policy gets a list of statements when it is collected, like the trust policy of a role and the policy of a bucket (`normalize_policy_statements`). Before, a later step did this, and it was skipped if
  the user, group or role that has the policy was not in the results, or after an error with an earlier policy.
- `containAtLeastOneMatching` treats a text as a list with one element. Rules of users profit too.
- **Correction:** ticket 89 said that the rule for inline policies was affected as well. That came from data that were given to the engine directly. In a scan the collector always makes lists of inline policies.
- No change of rule files, rule IDs, item paths, permissions or of other providers. The report shows `Statement` of a managed policy always as a list.

## Tests

- The synthetic account has managed policies in both forms, attached to a role that is not in the results: `tests/contract/accounts/iam.py`. Both were missed with the former code. An inline policy now has its
  resource as a text.
- The case for `containAtLeastOneMatching` in `tests/contract/operator_cases.py` no longer names a disagreement.

## Rollback

Revert the commit.
