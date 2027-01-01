# 33 — AWS rules: IAM and KMS

Status: done
Phase: PCI-06. Size: L. Blocked by: nothing; [37](37-rules-messaging-compute.md) is done. Started by the owner and done on 2026-12-31, with X-48, X-109 to X-112 and X-114 to X-116 (E-86).
Approval: owner, 2026-12-29 (E-68), with the [plan](../../pci-06/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-29](../../pci-06/spec.md) (E-47, E-68):** 38 files are written and 4 retired (decision A). `iam-assume-role-policy-allows-all` gets the operator `allowsEveryone`, and the three rules about policies without a principal get a requirement of their own; the owner sees their changed findings first (decision C). X-48 is repaired here (decision F). Where this ticket says otherwise, the plan applies.

**Decided on 2026-12-29 (E-71):** of the [ten accepted samples](../../pci-06/samples.md), `iam-user-without-mfa` and `iam-inline-policy-allows-NotActions` go in here unchanged. The levels of [L2, L3 and the four IAM rules of L4](../../../docs/pci/PCI-06/RULE-LIST.md#questions-for-the-owner-approved) change here, in an own commit.

**Found on 2026-12-31:** [X-109 to X-117](../../../docs/pci/PCI-02/DISAGREEMENTS.md). X-117 is repaired by [ticket 117](117-three-display-repairs.md), X-113 is repaired by [ticket 114](114-inline-policy-allows-everything.md), the others are repaired here (E-86). The [requirements](../../pci-06/iam-requirement.md) came in four batches, with [notes](../../pci-06/iam-notes.md) of the writer.

## Goal

42 inherited rule files lose what is inherited; what we added or changed in them stays.

## Scope

- 30 are enabled by default, 12 are not.
- Batches of about ten rules, one commit each. IDs stay.

Not in scope: new coverage.

## Tests

- The rule cases of PCI-02, extended to rules that are not enabled by default.
- The comparison of [ticket 107](107-rule-reference.md) with the rules at `c1112d05d`.

## Acceptance

- No inherited condition or text is left.
- Every changed judgement is listed and approved.

## Rollback

Revert the commit of a batch. A ruleset only names rule files, so an older ruleset does not bring an old rule back.
