# 108 — AWS shared conditions and display filters

Status: done
Phase: PCI-06. Size: S. Blocked by: nothing; [32](32-rule-list-and-texts.md) is done. Started by the owner on 2026-12-30, with the repair of X-82 (E-72).
Approval: owner, 2026-12-29 (E-68), with the [plan](../../pci-06/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Found by [ticket 107](107-rule-reference.md) on 2026-12-29:** [X-82](../../../docs/pci/PCI-02/DISAGREEMENTS.md). The owner decided on the repair (E-72).

## Goal

The 10 shared condition files and 5 display filters, 288 inherited lines, are replaced before the rules that include them. Taken out of [ticket 38](38-rulesets-profiles-filters.md).

## Scope

- Requirement, separate writer and check as in the [plan](../../pci-06/spec.md#who-reads-and-who-writes). File names stay, because own rulesets and rules of users can include them.
- Outcomes stay the same. The repair of the older check of policy conditions (decision C) follows in tickets [37](37-rules-messaging-compute.md) and [33](33-rules-iam-kms.md), each in its own commit.

## Tests

- The comparison of [ticket 107](107-rule-reference.md) for every rule and filter that includes one of the files.

## Acceptance

- No outcome changes. A condition that equals the inherited one has a written reason.

## State on 2026-12-30

- [Requirement](../../pci-06/shared-requirement.md), [notes of the writer](../../pci-06/shared-notes.md), [ledger entry](../../../docs/pci/ledger/pci06-shared-conditions.json).
- **Files:** a further condition file, `policy-condition-operator-has-limiting-key.json`, asks for one operator what `policy-statement-poor-condition.json` asked six times. Together 49 lines instead of 153.
- **Outcomes:** 0 differences for the 58 rules and filters that use the files. The first version of `policy-statement-any-principal.json` gave another answer for a principal that no provider sends, and the writer wrote it again.
- **Copied texts:** none. Nine conditions still ask the same as the inherited ones; [the record](../../../docs/pci/PCI-06/inherited-rules.json) says why for each.
- **X-82 is repaired** in an own commit. The display filter lists the instances with a public address behind a network ACL that lets everything in; before, it listed none. `tests/test_open_network_acl_filter.py` shows it with a synthetic scan of two VPCs.
- **Found:** [X-87 and X-88](../../../docs/pci/PCI-02/DISAGREEMENTS.md), two display filters, open for the owner.
- **For decision C** (tickets 37 and 33), from the writer: `aws:ResourceTag` never matches, because the real key has a tag name behind it; the values of a condition are not looked at, so `StringLike` with `*` counts as a limit; operators with `IfExists` and keys such as `aws:SourceIp` and `aws:SourceVpce` are not known.

## Rollback

Revert the commit.
