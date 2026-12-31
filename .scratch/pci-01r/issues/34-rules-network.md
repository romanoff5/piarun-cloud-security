# 34 — AWS rules: network services

Status: done
Phase: PCI-06. Size: L. Blocked by: nothing; [37](37-rules-messaging-compute.md) is done. Started by the owner on 2026-12-30, and done on 2026-12-31, with X-83, X-84, X-104, X-105 and X-107 (E-85).
Approval: owner, 2026-12-29 (E-68), with the [plan](../../pci-06/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-29](../../pci-06/spec.md) (E-47, E-68):** 45 files are written and 2 retired (decision A). The repaired answers of X-05, X-06, X-07, X-09, X-79 and X-81 are the reference. Where this ticket says otherwise, the plan applies.

**Found by [ticket 107](107-rule-reference.md) on 2026-12-29:** [X-83 and X-84](../../../docs/pci/PCI-02/DISAGREEMENTS.md). The answers of today are no reference there; the owner decides about the repair before the new files are written.

**Decided on 2026-12-29 (E-71):** of the [ten accepted samples](../../pci-06/samples.md), `ec2-security-group-opens-known-port-to-all` goes in here unchanged. The levels of [L1 (EBS), L4 (stack and instance types), L6 and L7 (load balancers)](../../../docs/pci/PCI-06/RULE-LIST.md#questions-for-the-owner-approved) change here, in an own commit.

**Found on 2026-12-30:** [X-104 to X-108](../../../docs/pci/PCI-02/DISAGREEMENTS.md). X-104, X-105 and X-107 concern conditions that are written here, as X-83 and X-84 do, and are repaired with them (E-85). X-106 and X-108 are open. The [requirements](../../pci-06/network-requirement.md) came in five batches, with [notes](../../pci-06/network-notes.md) of the writer.

## Goal

47 inherited rule files lose what is inherited; what we added or changed in them stays.

## Scope

- 38 are enabled by default, 9 are not.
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
