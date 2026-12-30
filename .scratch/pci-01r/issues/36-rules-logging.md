# 36 — AWS rules: logging and configuration

Status: done
Phase: PCI-06. Size: M. Blocked by: nothing; [37](37-rules-messaging-compute.md) is done. Started by the owner on 2026-12-30, and done on the same day, with X-86, X-101 and X-102 (E-80, E-81). X-85 is [ticket 113](113-alarms-for-metric-filters.md).
Approval: owner, 2026-12-29 (E-68), with the [plan](../../pci-06/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-29](../../pci-06/spec.md) (E-47, E-68):** All 26 are written. The 14 rules `logs-no-alarm-*` look at metric filters only and know one spelling of each; the requirement says so, and the title may not promise an alarm. Where this ticket says otherwise, the plan applies.

**Found by [ticket 107](107-rule-reference.md) on 2026-12-29:** [X-85](../../../docs/pci/PCI-02/DISAGREEMENTS.md), and X-86 by the writer of the samples: the patterns of the AWS page are not recognised. The answers of today are no reference there; the owner decides about the repair before the new files are written.

**Decided on 2026-12-29 (E-71):** of the [ten accepted samples](../../pci-06/samples.md), `cloudtrail-no-log-file-validation` and `logs-no-alarm-root-usage` go in here unchanged, the second only after X-86 is repaired. The levels of [L1 (CloudTrail), L4 (CloudFormation) and L5](../../../docs/pci/PCI-06/RULE-LIST.md#questions-for-the-owner-approved) change here, in an own commit.

## Goal

26 inherited rule files lose what is inherited; what we added or changed in them stays.

## Scope

- 12 are enabled by default, 14 are not.
- Batches of about ten rules, one commit each. IDs stay.

Not in scope: new coverage.

## Tests

- The rule cases of PCI-02, extended to rules that are not enabled by default.
- The comparison of [ticket 107](107-rule-reference.md) with the rules at `c1112d05d`.

## Acceptance

- No inherited condition or text is left.
- Every changed judgement is listed and approved.
- The exception for six lines of `s3-bucket-world-policy-other` (E-78, in `rollbacks` of `tools/ratchet/inherited_lines.json`) is looked at again: are the lines still needed? **Answer, 2026-12-30:** yes. They are the place of the statements and the entry in two rulesets, and the format prescribes them. The recorded number is 332 lines below that of before the exception.

## Rollback

Revert the commit of a batch. A ruleset only names rule files, so an older ruleset does not bring an old rule back.
