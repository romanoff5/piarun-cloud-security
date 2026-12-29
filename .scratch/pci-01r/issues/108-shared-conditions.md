# 108 — AWS shared conditions and display filters

Status: needs-triage
Phase: PCI-06. Size: S. Blocked by: nothing; [32](32-rule-list-and-texts.md) is done. Waits for the owner's word and the decision about X-82.
Approval: owner, 2026-12-29 (E-68), with the [plan](../../pci-06/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Found by [ticket 107](107-rule-reference.md) on 2026-12-29:** [X-82](../../../docs/pci/PCI-02/DISAGREEMENTS.md). The answers of today are no reference there; the owner decides about the repair before the new files are written.

## Goal

The 10 shared condition files and 5 display filters, 288 inherited lines, are replaced before the rules that include them. Taken out of [ticket 38](38-rulesets-profiles-filters.md).

## Scope

- Requirement, separate writer and check as in the [plan](../../pci-06/spec.md#who-reads-and-who-writes). File names stay, because own rulesets and rules of users can include them.
- Outcomes stay the same. The repair of the older check of policy conditions (decision C) follows in tickets [37](37-rules-messaging-compute.md) and [33](33-rules-iam-kms.md), each in its own commit.

## Tests

- The comparison of [ticket 107](107-rule-reference.md) for every rule and filter that includes one of the files.

## Acceptance

- No outcome changes. A condition that equals the inherited one has a written reason.

## Rollback

Revert the commit.
