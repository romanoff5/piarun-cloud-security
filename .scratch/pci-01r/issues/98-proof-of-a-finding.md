# 98 — Proof of a finding

Status: wontfix
Phase: PCI-04. Size: M. Blocked by: [93](93-engine.md). Session: **new, without inherited code**.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Decision of 2026-12-26

**Not done.** The owner decided (E-47): own code is not written a second time, only inherited code is replaced. `finding_cards.py` is own code of 2026-11-15 without a line from upstream. Its cards already work with
both engines, and nothing in tickets 99 to 101 needs another version. The file moves to `piarun` later with the other evidence, by moving and not by rewriting. The text below is the former plan.

## Goal

The checks behind a finding are confirmed, contradicted or unknown, and belong to the rule.

## Scope

- Replaces `finding_cards.py`, which the [review](../../../docs/pci/PCI-03/LOCAL-MODULES.md) wants written anew. Requirement: behaviour of the cards in reports, and the glossary.
- No table in the engine knows fields of a service.

## Tests

- Cards of all 21 evidence policies, for confirmed, contradicted and unknown.
- Hostile text stays text in the report.

## Acceptance

- Same cards in the report as today, or an approved difference.

## Inherited lines

None: own code that is replaced for its structure.

## Rollback

Revert the commit; the old cards are still there until ticket 100.
