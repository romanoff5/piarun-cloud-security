# 32 — Reasoned rule list and guide for texts

Status: done
Phase: PCI-06. Size: M. Blocked by: nothing; [107](107-rule-reference.md) is done. Started by the owner on 2026-12-29.
Approval: owner, 2026-12-29 (E-68), with the [plan](../../pci-06/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-29](../../pci-06/spec.md) (E-47, E-68):** Own rules are only listed with source and level, and not rewritten. The terms of the sources were read for the [plan](../../pci-06/spec.md#terms-of-the-sources); this ticket records version and date. The ten sample rules go to the owner before any other rule is written. Where this ticket says otherwise, the plan applies.

## Goal

The rule set follows from requirements, not from the inherited collection (L-11).

## Scope

- For each AWS rule: requirement, public source, level with reason, or a proposal to retire it.
- Terms of use of each source.
- A guide for descriptions, rationales and remediation; writing in sessions without access to inherited texts.

## Tests

- A sample of ten rules is written with the guide and reviewed.

## Acceptance

- Every rule ID of today is in the list. None disappears without approval.
- The owner decided on the [36 inherited rules](../../pci-06/spec.md#the-36-rules-that-are-not-enabled) that are not enabled by default: 29 are kept and 7 retired.

## State on 2026-12-29

- Done: the [list](../../../docs/pci/PCI-06/RULE-LIST.md) of 392 rule IDs in 340 files, each with requirement, source, level and reason; the [guide](../../../docs/pci/PCI-06/WRITING-GUIDE.md); the [requirements of ten sample rules](../../pci-06/samples-requirement.md).
- Approved by the owner (E-71): the [level proposals L1 to L8](../../../docs/pci/PCI-06/RULE-LIST.md#questions-for-the-owner-approved). The product changes with tickets 33 to 36.
- Done: the [ten samples](../../pci-06/samples.md), written in a separate session and a folder without the product (E-70), and checked. **Accepted by the owner (E-71).** They go into the product unchanged with tickets 33 to 37.
- Found by the writer: [X-86](../../../docs/pci/PCI-02/DISAGREEMENTS.md), open for the owner.
- Found: 22 of our own rules name no source, or only the start page of the AWS documentation. The list has a page for each; the rule files are unchanged.

## Rollback

Revert the commit; nothing else depends on it.
