# 89 — Meaning of rule files

Status: needs-triage
Phase: PCI-04. Size: M. Blocked by: the owner's start of PCI-04. Session: any; it records what it has read.
Approval: open; the owner reviews the [plan](../../pci-04/spec.md) first.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Somebody who has never seen the inherited engine can implement it from a document and cases.

## Scope

- `docs/pci/RULE-FORMAT.md`: fields of a rule file, paths and wildcards, parameters, nested conditions, aliases, included conditions, rulesets, exceptions, and how an item is named.
- A table of every operator in the 769 rule files and every other one that users can call: what it asks, and its outcome for met, not met, missing value, wrong type and empty list.
- Sources: the rule files and rulesets as observed files, the help and documentation for users, the decisions about D-02, D-05 and D-13, public documentation for terms such as CIDR and ARN. The code of the inherited engine is no source; the ledger entry names the exposure of the author.
- Cases as data in `tests/contract/`, with expected outcomes from the table. Includes the 24 faults that no test notices today ([trial](../../../docs/pci/PCI-02/TEST-RETIREMENT.md#trial)).

## Tests

- A check fails when a rule file uses a field or operator that the document does not have.
- The cases run against the inherited engine through the adapter. Each disagreement is listed with a proposal, not adjusted.

## Acceptance

- No operator without the five outcomes.
- A reader who has not seen the inherited engine can answer ten sample questions from the document alone.

## Inherited lines

None.

## Rollback

Revert the commit; documents and cases only.
